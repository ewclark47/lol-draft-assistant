"""Turns a draft snapshot into ranked champion pick suggestions.

Scoring is intentionally transparent (a handful of additive point rules with
a 'reasons' trail per candidate) rather than a black-box model, so you can
see *why* a champion was suggested and judge it against your own read of the
game.
"""
import json
from pathlib import Path

from . import composition_analysis as comp
from .models import Champion, DraftState, PickSuggestion

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _load_json(name: str) -> dict:
    with open(DATA_DIR / name, "r", encoding="utf-8") as f:
        return json.load(f)


class PickAdvisor:
    def __init__(self, champions: dict):
        self.champions = champions
        self.meta_tiers = _load_json("meta_tiers.json")
        matchup_data = _load_json("matchups.json")
        self.counters = matchup_data.get("counters", [])
        self.synergies = matchup_data.get("synergies", [])

    def _meta_tier_bonus(self, champ_name: str, role: str) -> tuple:
        role_tiers = self.meta_tiers.get(role, {})
        if champ_name in role_tiers.get("S", []):
            return 3.0, f"S-tier on patch {self.meta_tiers.get('patch', '?')} for {role}"
        if champ_name in role_tiers.get("A", []):
            return 1.5, f"A-tier on patch {self.meta_tiers.get('patch', '?')} for {role}"
        if champ_name in role_tiers.get("avoid", []):
            return -1.5, f"currently weak/nerfed on patch {self.meta_tiers.get('patch', '?')}"
        return 0.0, None

    def _counter_adjustment(self, candidate: str, enemy_picks: list, role: str) -> tuple:
        score = 0.0
        reasons = []
        for entry in self.counters:
            if entry.get("role") != role:
                continue
            # Candidate counters an enemy pick in this role
            if entry["counter"] == candidate and entry["champion"] in enemy_picks:
                score += 2.5
                reasons.append(f"counters {entry['champion']}: {entry['note']}")
            # Candidate is countered by an enemy pick in this role
            if entry["champion"] == candidate and entry["counter"] in enemy_picks:
                score -= 2.5
                reasons.append(f"is countered by {entry['counter']}: {entry['note']}")
        return score, reasons

    def _synergy_bonus(self, candidate: str, ally_picks: list) -> tuple:
        score = 0.0
        reasons = []
        for entry in self.synergies:
            names = entry["champions"]
            if candidate in names:
                for ally in ally_picks:
                    if ally in names and ally != candidate:
                        score += 1.5
                        reasons.append(f"synergy with {ally}: {entry['note']}")
        return score, reasons

    def suggest(self, state: DraftState, top_n: int = 8) -> list:
        ally_profile = comp.build_profile(state.ally_picks, self.champions)
        unavailable = set(state.ally_picks) | set(state.enemy_picks) | set(state.all_bans)
        role = (state.your_assigned_role or "").lower()
        # LCU role strings: top/jungle/middle/bottom/utility -> normalize
        role = {"middle": "mid", "bottom": "adc", "utility": "support"}.get(role, role)

        dmg_need = comp.damage_type_need(ally_profile)
        need_frontline = comp.needs_frontline(ally_profile)
        need_engage = comp.needs_engage(ally_profile)

        suggestions = []
        for name, champ in self.champions.items():
            if name in unavailable:
                continue
            if role and role in ("top", "jungle", "mid", "adc", "support") and champ.roles:
                if role not in champ.roles:
                    continue

            score = 0.0
            reasons = []

            tier_score, tier_reason = self._meta_tier_bonus(name, role or self._best_role(champ))
            score += tier_score
            if tier_reason:
                reasons.append(tier_reason)

            if dmg_need != "balanced" and champ.damage_type == dmg_need:
                score += 2.0
                reasons.append(f"adds {dmg_need} damage your team currently lacks")
            elif dmg_need != "balanced" and champ.damage_type not in (dmg_need, "Hybrid"):
                score -= 0.5

            if need_frontline and ("Tank" in champ.tags or "Fighter" in champ.tags):
                score += 1.5
                reasons.append("gives your team a frontline piece it doesn't have yet")

            if need_engage and champ.engage:
                score += 1.5
                reasons.append("brings hard engage your team is missing")

            counter_score, counter_reasons = self._counter_adjustment(name, state.enemy_picks, role or self._best_role(champ))
            score += counter_score
            reasons.extend(counter_reasons)

            syn_score, syn_reasons = self._synergy_bonus(name, state.ally_picks)
            score += syn_score
            reasons.extend(syn_reasons)

            suggestions.append(PickSuggestion(champion=name, score=round(score, 2), reasons=reasons))

        suggestions.sort(key=lambda s: s.score, reverse=True)
        return suggestions[:top_n]

    @staticmethod
    def _best_role(champ: Champion) -> str:
        return champ.roles[0] if champ.roles else ""
