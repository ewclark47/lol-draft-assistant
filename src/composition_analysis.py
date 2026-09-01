"""Heuristic team-composition scoring.

This works for every champion in the game (not just curated ones) because it
only relies on Data Dragon's tags/stats plus the lightweight curated
damage_type/engage/peel fields. No hand-authored matchup data is required for
these signals, so coverage is 100% of the roster.
"""
from dataclasses import dataclass, field

from .models import Champion


@dataclass
class CompProfile:
    ad_count: int = 0
    ap_count: int = 0
    hybrid_or_true_count: int = 0
    frontline_count: int = 0   # Tank or Fighter tag
    engage_count: int = 0
    peel_count: int = 0
    avg_defense: float = 0.0
    champion_names: list = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.champion_names)


def build_profile(champion_names: list, champions: dict) -> CompProfile:
    profile = CompProfile()
    defenses = []
    for name in champion_names:
        champ = champions.get(name)
        if champ is None:
            continue
        profile.champion_names.append(name)
        if champ.damage_type == "AD":
            profile.ad_count += 1
        elif champ.damage_type == "AP":
            profile.ap_count += 1
        else:
            profile.hybrid_or_true_count += 1

        if "Tank" in champ.tags or "Fighter" in champ.tags:
            profile.frontline_count += 1
        if champ.engage:
            profile.engage_count += 1
        if champ.peel:
            profile.peel_count += 1
        defenses.append(champ.defense)

    if defenses:
        profile.avg_defense = sum(defenses) / len(defenses)
    return profile


def damage_type_need(profile: CompProfile) -> str:
    """Returns which damage type the team most needs more of: 'AD', 'AP', or 'balanced'."""
    if profile.total == 0:
        return "balanced"
    if profile.ad_count == 0 and profile.ap_count >= 1:
        return "AD"
    if profile.ap_count == 0 and profile.ad_count >= 1:
        return "AP"
    if profile.ad_count >= profile.total - 0 and profile.ap_count == 0 and profile.total >= 2:
        return "AP"
    if profile.ap_count >= profile.total - 0 and profile.ad_count == 0 and profile.total >= 2:
        return "AD"
    return "balanced"


def needs_frontline(profile: CompProfile) -> bool:
    return profile.total >= 2 and profile.frontline_count == 0


def needs_engage(profile: CompProfile) -> bool:
    return profile.total >= 3 and profile.engage_count == 0


def summarize(profile: CompProfile, label: str) -> list:
    """Human-readable bullet points describing a team's shape so far."""
    lines = []
    if profile.total == 0:
        return [f"{label}: no picks locked in yet."]
    lines.append(
        f"{label}: {profile.ad_count} AD / {profile.ap_count} AP / {profile.hybrid_or_true_count} hybrid-true "
        f"damage, {profile.frontline_count} frontline, {profile.engage_count} hard engage, {profile.peel_count} peel."
    )
    dmg_need = damage_type_need(profile)
    if dmg_need != "balanced":
        lines.append(f"  -> {label} is lopsided on damage type and could use more {dmg_need} damage.")
    if needs_frontline(profile):
        lines.append(f"  -> {label} has no frontline (Tank/Fighter) yet.")
    if needs_engage(profile):
        lines.append(f"  -> {label} has no hard engage tool yet.")
    return lines
