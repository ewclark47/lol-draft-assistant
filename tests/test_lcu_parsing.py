"""Validates main.parse_champ_select against a realistic mock LCU session
payload (shape taken from the documented /lol-champ-select/v1/session
schema), without needing a running League Client.

Run with: python tests/test_lcu_parsing.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import parse_champ_select
from src.models import Champion

CHAMPIONS = {
    "Darius": Champion(id=122, key="Darius", name="Darius", tags=["Fighter", "Tank"],
                        roles=["top"], damage_type="AD"),
    "Ahri": Champion(id=103, key="Ahri", name="Ahri", tags=["Mage", "Assassin"],
                      roles=["mid"], damage_type="AP"),
    "Jinx": Champion(id=222, key="Jinx", name="Jinx", tags=["Marksman"],
                      roles=["adc"], damage_type="AD"),
    "Thresh": Champion(id=412, key="Thresh", name="Thresh", tags=["Support"],
                        roles=["support"], damage_type="AP", engage=True, peel=True),
    "Zed": Champion(id=238, key="Zed", name="Zed", tags=["Assassin"],
                     roles=["mid"], damage_type="AD"),
    "Vayne": Champion(id=67, key="Vayne", name="Vayne", tags=["Marksman"],
                       roles=["adc", "top"], damage_type="AD"),
}

MOCK_SESSION = {
    "localPlayerCellId": 2,
    "myTeam": [
        {"cellId": 0, "championId": 122, "assignedPosition": "top"},
        {"cellId": 1, "championId": 0, "assignedPosition": "jungle"},
        {"cellId": 2, "championId": 0, "assignedPosition": "mid"},  # you - not locked yet
        {"cellId": 3, "championId": 222, "assignedPosition": "bottom"},
        {"cellId": 4, "championId": 412, "assignedPosition": "utility"},
    ],
    "theirTeam": [
        {"cellId": 5, "championId": 67, "assignedPosition": ""},
        {"cellId": 6, "championId": 0, "assignedPosition": ""},  # not revealed yet
        {"cellId": 7, "championId": 0, "assignedPosition": ""},
        {"cellId": 8, "championId": 0, "assignedPosition": ""},
        {"cellId": 9, "championId": 0, "assignedPosition": ""},
    ],
    "bans": {"myTeamBans": [], "theirTeamBans": [67], "numBans": 1},
    "actions": [
        [{"actorCellId": 5, "championId": 67, "type": "ban", "isInProgress": False, "completed": True}],
        [
            {"actorCellId": 0, "championId": 122, "type": "pick", "isInProgress": False, "completed": True},
            {"actorCellId": 2, "championId": 0, "type": "pick", "isInProgress": True, "completed": False},
        ],
    ],
}


def test_parses_your_role_and_cell():
    state = parse_champ_select(MOCK_SESSION, CHAMPIONS)
    assert state.your_cell_id == 2
    assert state.your_assigned_role == "mid"


def test_parses_ally_and_enemy_picks():
    state = parse_champ_select(MOCK_SESSION, CHAMPIONS)
    assert "Darius" in state.ally_picks
    assert "Jinx" in state.ally_picks
    assert "Thresh" in state.ally_picks
    assert state.enemy_picks == ["Vayne"]  # only the revealed one


def test_detects_your_turn_to_pick():
    state = parse_champ_select(MOCK_SESSION, CHAMPIONS)
    assert state.is_your_turn_to_pick is True


def test_you_have_not_locked_in_yet():
    state = parse_champ_select(MOCK_SESSION, CHAMPIONS)
    assert state.your_champion is None


def test_parses_bans():
    state = parse_champ_select(MOCK_SESSION, CHAMPIONS)
    assert state.all_bans == ["Vayne"]


def _run_all():
    import traceback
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
