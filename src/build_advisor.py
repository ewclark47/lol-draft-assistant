"""Once your champion is locked, this turns the full enemy comp into a
concrete build: a curated baseline (when available) plus live situational
adjustments that apply to *any* champion regardless of curation coverage.
"""
import json
from pathlib import Path

from . import composition_analysis as comp
from .models import DraftState

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

GENERIC_TEMPLATES = {
    "Tank": {
        "core_build": ["A health/resist item (e.g. Sunfire Aegis)", "A second resist item matching the bigger enemy damage threat", "A utility/aura item (e.g. Zeke's Convergence, Locket)"],
        "runes": {"primary_tree": "Resolve", "keystone": "Aftershock or Grasp of the Undying"},
        "skill_order": "Max your primary poke/damage ability first unless your kit rewards maxing utility (check in-game tooltips).",
    },
    "Fighter": {
        "core_build": ["A damage + sustain item (e.g. Trinity Force, Stridebreaker)", "A second damage item or defensive item depending on the game state", "Situational defense (Sterak's Gage, Death's Dance)"],
        "runes": {"primary_tree": "Precision", "keystone": "Conqueror"},
        "skill_order": "Max your main damage ability first, secondary utility ability second.",
    },
    "Assassin": {
        "core_build": ["A burst/lethality item (e.g. Eclipse)", "A second lethality or on-hit item", "A defensive item if you're being focused (Edge of Night, Zhonya's Hourglass)"],
        "runes": {"primary_tree": "Domination", "keystone": "Electrocute"},
        "skill_order": "Max your main damage/mobility ability first.",
    },
    "Mage": {
        "core_build": ["A burst/AP item (e.g. Luden's Companion)", "Rabadon's Deathcap once ahead", "Void Staff if the enemy is building magic resist"],
        "runes": {"primary_tree": "Sorcery", "keystone": "Arcane Comet or Summon Aery"},
        "skill_order": "Max your main poke/damage ability first.",
    },
    "Marksman": {
        "core_build": ["An attack-speed/damage item (e.g. Kraken Slayer)", "Infinity Edge or a crit item", "Lord Dominik's Regards if the enemy is stacking armor"],
        "runes": {"primary_tree": "Precision", "keystone": "Lethal Tempo or Press the Attack"},
        "skill_order": "Max your main attack-modifying ability first.",
    },
    "Support": {
        "core_build": ["A support enchant item matching your kit (shield/heal vs. engage vs. poke)", "A utility item (Locket, Zeke's Convergence, Redemption)"],
        "runes": {"primary_tree": "Resolve or Sorcery depending on playstyle", "keystone": "Aftershock, Summon Aery, or Guardian"},
        "skill_order": "Max your main utility/damage ability first based on what wins your lane.",
    },
}


def _load_json(name: str) -> dict:
    with open(DATA_DIR / name, "r", encoding="utf-8") as f:
        return json.load(f)


class BuildAdvisor:
    def __init__(self, champions: dict):
        self.champions = champions
        self.curated_builds = _load_json("champion_builds.json")
        self.curated_builds.pop("_comment", None)

    def advise(self, state: DraftState) -> dict:
        champ_name = state.your_champion
        champ = self.champions.get(champ_name)
        enemy_profile = comp.build_profile(state.enemy_picks, self.champions)

        result = {
            "champion": champ_name,
            "curated": champ_name in self.curated_builds,
            "base_build": self.curated_builds.get(champ_name),
            "generic_template": None,
            "situational_adjustments": [],
        }

        if not result["curated"] and champ is not None:
            primary_tag = champ.tags[0] if champ.tags else None
            result["generic_template"] = GENERIC_TEMPLATES.get(primary_tag, GENERIC_TEMPLATES["Fighter"])

        result["situational_adjustments"] = self._situational_adjustments(enemy_profile, state.enemy_picks)
        return result

    def _situational_adjustments(self, enemy_profile, enemy_picks: list) -> list:
        notes = []
        total = enemy_profile.total
        if total == 0:
            notes.append("Enemy comp not fully known yet - re-run this once more of their picks are revealed.")
            return notes

        ad_ratio = enemy_profile.ad_count / total
        ap_ratio = enemy_profile.ap_count / total

        if ad_ratio >= 0.6:
            notes.append("Enemy team is heavily physical damage - prioritize armor items and consider Plated Steelcaps.")
        elif ap_ratio >= 0.6:
            notes.append("Enemy team is heavily magic damage - prioritize magic resist items and consider Mercury's Treads.")
        else:
            notes.append("Enemy damage is mixed AD/AP - build a roughly even mix of armor and magic resist rather than committing early to one.")

        healing_prone = {"Dr. Mundo", "Vladimir", "Soraka", "Yuumi", "Warwick", "Aatrox", "Sett", "Fiora", "Renekton",
                          "Nasus", "Swain", "Illaoi", "Nunu & Willump", "Volibear"}
        if len(healing_prone.intersection(enemy_picks)) >= 2:
            notes.append("Enemy has multiple healing/sustain sources - build a Grievous Wounds (anti-heal) item.")

        if enemy_profile.engage_count >= 2:
            notes.append("Enemy has multiple hard-engage tools - consider a defensive item or cleanse-style item (e.g. Quicksilver Sash component) if you're a priority kill target.")

        if enemy_profile.frontline_count >= 3:
            notes.append("Enemy comp is very tanky - prioritize armor penetration / % health damage items over flat damage.")

        return notes
