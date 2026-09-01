"""Offline tests for the composition/pick/build engine.

These use a small fixture roster (not live Data Dragon) so they run without
any network access or a running League Client, but they DO load the real
curated data files (meta_tiers.json / matchups.json / champion_builds.json)
so the scoring behavior is validated against real content.

Run with: python tests/test_engine.py
"""
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.build_advisor import BuildAdvisor
from src.models import Champion, DraftState
from src.pick_advisor import PickAdvisor
from src import composition_analysis as comp


def make_champion(name, tags, damage_type, roles, engage=False, peel=False):
    return Champion(
        id=abs(hash(name)) % 100000, key=name, name=name, tags=tags,
        attack=5, defense=5, magic=5, difficulty=5,
        roles=roles, damage_type=damage_type, engage=engage, peel=peel,
    )


CHAMPIONS = {
    "Darius": make_champion("Darius", ["Fighter", "Tank"], "AD", ["top"], engage=True),
    "Vayne": make_champion("Vayne", ["Marksman", "Assassin"], "AD", ["adc", "top"]),
    "Quinn": make_champion("Quinn", ["Marksman", "Assassin"], "AD", ["top"]),
    "Renekton": make_champion("Renekton", ["Fighter", "Tank"], "AD", ["top"], engage=True),
    "Nasus": make_champion("Nasus", ["Fighter", "Tank"], "AD", ["top"]),
    "Malphite": make_champion("Malphite", ["Tank", "Fighter"], "AP", ["top"], engage=True),
    "Yasuo": make_champion("Yasuo", ["Fighter", "Assassin"], "AD", ["mid", "top"]),
    "Zed": make_champion("Zed", ["Assassin"], "AD", ["mid"]),
    "Malzahar": make_champion("Malzahar", ["Mage"], "AP", ["mid"]),
    "Ahri": make_champion("Ahri", ["Mage", "Assassin"], "AP", ["mid"]),
    "Jinx": make_champion("Jinx", ["Marksman"], "AD", ["adc"]),
    "Leona": make_champion("Leona", ["Tank", "Support"], "AP", ["support"], engage=True),
    "Thresh": make_champion("Thresh", ["Support", "Fighter"], "AP", ["support"], engage=True, peel=True),
    "Kai'Sa": make_champion("Kai'Sa", ["Marksman", "Assassin"], "AD", ["adc"]),
}


def test_damage_type_balance_prefers_missing_type():
    advisor = PickAdvisor(CHAMPIONS)
    state = DraftState(your_assigned_role="mid", ally_picks=["Malphite"])
    scores = {s.champion: s.score for s in advisor.suggest(state, top_n=20)}
    assert scores["Zed"] > scores["Malzahar"], scores


def test_counter_pick_scores_positively():
    advisor = PickAdvisor(CHAMPIONS)
    state = DraftState(your_assigned_role="top", enemy_picks=["Darius"])
    suggestions = {s.champion: s for s in advisor.suggest(state, top_n=20)}
    assert suggestions["Vayne"].score > 0
    assert any("counters Darius" in r for r in suggestions["Vayne"].reasons)


def test_countered_pick_scores_lower_than_neutral():
    advisor = PickAdvisor(CHAMPIONS)
    state = DraftState(your_assigned_role="top", enemy_picks=["Vayne"])
    scores = {s.champion: s.score for s in advisor.suggest(state, top_n=20)}
    assert scores["Darius"] < scores["Quinn"], scores


def test_role_filter_excludes_wrong_role():
    advisor = PickAdvisor(CHAMPIONS)
    state = DraftState(your_assigned_role="support")
    names = [s.champion for s in advisor.suggest(state, top_n=20)]
    assert "Zed" not in names
    assert "Thresh" in names and "Leona" in names


def test_bans_and_enemy_picks_are_excluded_from_pool():
    advisor = PickAdvisor(CHAMPIONS)
    state = DraftState(your_assigned_role="mid", all_bans=["Zed"], enemy_picks=["Ahri"])
    names = [s.champion for s in advisor.suggest(state, top_n=20)]
    assert "Zed" not in names
    assert "Ahri" not in names


def test_composition_flags_missing_frontline():
    profile = comp.build_profile(["Zed", "Ahri"], CHAMPIONS)
    assert comp.needs_frontline(profile) is True


def test_composition_flags_missing_engage():
    profile = comp.build_profile(["Zed", "Ahri", "Jinx"], CHAMPIONS)
    assert comp.needs_engage(profile) is True


def test_build_advisor_uses_curated_data_when_available():
    advisor = BuildAdvisor(CHAMPIONS)
    state = DraftState(your_champion="Darius", enemy_picks=["Vayne", "Ahri"])
    advice = advisor.advise(state)
    assert advice["curated"] is True
    assert advice["base_build"]["core_build"]


def test_build_advisor_falls_back_to_generic_template():
    advisor = BuildAdvisor(CHAMPIONS)
    state = DraftState(your_champion="Quinn", enemy_picks=["Vayne"])
    advice = advisor.advise(state)
    assert advice["curated"] is False
    assert advice["generic_template"] is not None


def test_build_advisor_flags_ad_heavy_enemy_comp():
    advisor = BuildAdvisor(CHAMPIONS)
    state = DraftState(your_champion="Jinx", enemy_picks=["Darius", "Renekton", "Vayne"])
    advice = advisor.advise(state)
    assert any("physical damage" in note for note in advice["situational_adjustments"])


def _run_all():
    tests = [obj for name, obj in sorted(globals().items()) if name.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except Exception:
            failed += 1
            print(f"FAIL  {t.__name__}")
            traceback.print_exc()
    print(f"\n{len(tests) - failed}/{len(tests)} tests passed")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    _run_all()
