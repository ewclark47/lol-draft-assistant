"""Tests the GUI backend's HTTP layer. Uses a fake DraftEngine seeded from
fixture champion data (same fixtures as test_engine.py) instead of a real
DraftEngine, so this runs with no network access and no League Client.

Run with: python tests/test_api_server.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient

import api_server
from src.build_advisor import BuildAdvisor
from src.draft_engine import EngineSnapshot
from src.models import DraftState
from src.pick_advisor import PickAdvisor
from tests.test_lcu_parsing import CHAMPIONS


class FakeEngine:
    """Mimics DraftEngine's public surface without touching the network or LCU."""

    def __init__(self, champions):
        self.champions = champions
        self.pick_advisor = PickAdvisor(champions)
        self.build_advisor = BuildAdvisor(champions)
        self._next_snapshot = EngineSnapshot(connected=False)

    def set_next(self, snapshot: EngineSnapshot):
        self._next_snapshot = snapshot

    def poll(self) -> EngineSnapshot:
        return self._next_snapshot


client = TestClient(api_server.app)


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"ok": True}


def test_status_before_any_poll_shows_starting_up():
    # Reset to the module's initial default state
    with api_server._lock:
        api_server._latest_snapshot_json = {
            "connected": False,
            "status_message": "Starting up...",
            "phase": "None",
            "draft_state": None,
            "suggestions": [],
            "build_advice": None,
            "changed": False,
        }
    resp = client.get("/api/status")
    assert resp.status_code == 200
    body = resp.json()
    assert body["connected"] is False
    assert body["phase"] == "None"


def test_status_reflects_champ_select_snapshot():
    engine = FakeEngine(CHAMPIONS)
    state = DraftState(
        your_assigned_role="top",
        ally_picks=["Malphite"],
        enemy_picks=["Darius"],
        is_your_turn_to_pick=True,
        phase="ChampSelect",
    )
    suggestions = engine.pick_advisor.suggest(state)
    engine.set_next(EngineSnapshot(
        connected=True, status_message="It's your turn to pick", phase="ChampSelect",
        draft_state=state, suggestions=suggestions,
        comp_summary={
            "ally": {"total": 1, "ad_count": 0, "ap_count": 1, "hybrid_or_true_count": 0,
                      "frontline_count": 1, "engage_count": 1, "peel_count": 0},
            "enemy": {"total": 1, "ad_count": 1, "ap_count": 0, "hybrid_or_true_count": 0,
                       "frontline_count": 1, "engage_count": 1, "peel_count": 0},
        },
        changed=True,
    ))

    api_server._run_one_poll(engine)
    resp = client.get("/api/status")
    body = resp.json()

    assert body["connected"] is True
    assert body["phase"] == "ChampSelect"
    assert body["draft_state"]["ally_picks"] == ["Malphite"]
    assert body["draft_state"]["enemy_picks"] == ["Darius"]
    assert body["draft_state"]["is_your_turn_to_pick"] is True
    assert len(body["suggestions"]) > 0
    assert "champion" in body["suggestions"][0]
    assert "score" in body["suggestions"][0]
    assert body["comp_summary"]["ally"]["ap_count"] == 1
    assert body["comp_summary"]["enemy"]["ad_count"] == 1


def test_status_reflects_build_advice_snapshot():
    engine = FakeEngine(CHAMPIONS)
    state = DraftState(your_champion="Darius", enemy_picks=["Vayne", "Ahri"], phase="InProgress")
    advice = engine.build_advisor.advise(state)
    engine.set_next(EngineSnapshot(
        connected=True, status_message="In game", phase="InProgress",
        draft_state=state, build_advice=advice, changed=True,
    ))

    api_server._run_one_poll(engine)
    resp = client.get("/api/status")
    body = resp.json()

    assert body["phase"] == "InProgress"
    assert body["build_advice"]["champion"] == "Darius"
    assert body["build_advice"]["curated"] is True


def test_status_disconnected_state():
    engine = FakeEngine(CHAMPIONS)
    engine.set_next(EngineSnapshot(connected=False, status_message="Waiting for the League Client to start...", phase="None"))
    api_server._run_one_poll(engine)
    resp = client.get("/api/status")
    body = resp.json()
    assert body["connected"] is False
    assert body["draft_state"] is None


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
