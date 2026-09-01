"""Shared polling/state-machine core.

Both the terminal CLI (main.py) and the GUI backend (api_server.py) use this
same DraftEngine so there's exactly one implementation of "how do we read
champ select and turn it into suggestions" - the two surfaces just render
the resulting EngineSnapshot differently (rich terminal output vs JSON over
HTTP for the React frontend).
"""
import dataclasses
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from . import composition_analysis as comp
from . import data_dragon, lcu_connector
from .build_advisor import BuildAdvisor
from .lcu_connector import LCUConnectionLost
from .models import DraftState, PickSuggestion
from .pick_advisor import PickAdvisor

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
POLL_INTERVAL_SECONDS = 1.5
IDLE_PHASES = ("None", "Lobby", "Matchmaking", "ReadyCheck")


def parse_champ_select(session: dict, champions: dict) -> DraftState:
    state = DraftState()
    state.your_cell_id = session.get("localPlayerCellId")

    for player in session.get("myTeam", []):
        champion_id = player.get("championId") or 0
        champ = data_dragon.champion_by_id(champions, champion_id) if champion_id else None
        if player.get("cellId") == state.your_cell_id:
            state.your_assigned_role = player.get("assignedPosition") or None
            if champ:
                state.your_champion = champ.name
        if champ:
            state.ally_picks.append(champ.name)

    for player in session.get("theirTeam", []):
        champion_id = player.get("championId") or 0
        champ = data_dragon.champion_by_id(champions, champion_id) if champion_id else None
        if champ:
            state.enemy_picks.append(champ.name)

    bans = session.get("bans", {})
    ban_ids = list(bans.get("myTeamBans", [])) + list(bans.get("theirTeamBans", []))
    for ban_id in ban_ids:
        champ = data_dragon.champion_by_id(champions, ban_id)
        if champ:
            state.all_bans.append(champ.name)

    for action_group in session.get("actions", []):
        for action in action_group:
            if (
                action.get("actorCellId") == state.your_cell_id
                and action.get("type") == "pick"
                and action.get("isInProgress")
                and not action.get("completed")
            ):
                state.is_your_turn_to_pick = True

    return state


@dataclass
class EngineSnapshot:
    """Everything a UI needs to render, produced by one DraftEngine.poll() call."""
    connected: bool = False
    status_message: str = "Waiting for the League Client to start..."
    phase: str = "None"
    draft_state: Optional[DraftState] = None
    suggestions: list = field(default_factory=list)   # list[PickSuggestion], populated only on your turn
    build_advice: Optional[dict] = None                 # populated only once locked in / in game
    comp_summary: Optional[dict] = None                  # {"ally": {...}, "enemy": {...}} damage/frontline/engage counts
    changed: bool = False   # True if this poll differs meaningfully from the last one

    def to_json_dict(self) -> dict:
        """JSON-safe serialization for the API server."""
        return {
            "connected": self.connected,
            "status_message": self.status_message,
            "phase": self.phase,
            "draft_state": dataclasses.asdict(self.draft_state) if self.draft_state else None,
            "suggestions": [dataclasses.asdict(s) for s in self.suggestions],
            "build_advice": self.build_advice,
            "comp_summary": self.comp_summary,
            "changed": self.changed,
        }


class DraftEngine:
    """Owns champion data + advisors + the live LCU connection. Call poll()
    on a timer - a blocking loop for the CLI, a background thread for the
    GUI backend - and read the returned EngineSnapshot."""

    def __init__(self, data_dir: Path = DATA_DIR):
        self.data_dir = data_dir
        self.champions = data_dragon.load_all_champions(data_dir)
        self.pick_advisor = PickAdvisor(self.champions)
        self.build_advisor = BuildAdvisor(self.champions)

        self._client = None
        self._retry_flag: list = []
        self._last_signature = None
        self._final_draft_state: Optional[DraftState] = None
        self._build_advice_shown_for: Optional[str] = None

    @staticmethod
    def _profile_dict(profile: comp.CompProfile) -> dict:
        return {
            "total": profile.total,
            "ad_count": profile.ad_count,
            "ap_count": profile.ap_count,
            "hybrid_or_true_count": profile.hybrid_or_true_count,
            "frontline_count": profile.frontline_count,
            "engage_count": profile.engage_count,
            "peel_count": profile.peel_count,
        }

    def _comp_summary(self, state: DraftState) -> dict:
        ally_profile = comp.build_profile(state.ally_picks, self.champions)
        enemy_profile = comp.build_profile(state.enemy_picks, self.champions)
        return {"ally": self._profile_dict(ally_profile), "enemy": self._profile_dict(enemy_profile)}

    def poll(self) -> EngineSnapshot:
        try:
            if self._client is None:
                self._client = lcu_connector.connect(self._retry_flag)
                if self._client is None:
                    return EngineSnapshot(connected=False, phase="None")
                self._retry_flag.clear()

            phase = self._client.gameflow_phase()

            if phase in IDLE_PHASES:
                self._last_signature = None
                self._final_draft_state = None
                self._build_advice_shown_for = None
                return EngineSnapshot(connected=True, status_message=f"Connected - {phase}", phase=phase)

            if phase == "ChampSelect":
                session = self._client.champ_select_session()
                if session is None:
                    return EngineSnapshot(connected=True, status_message="Loading champ select...", phase=phase)

                state = parse_champ_select(session, self.champions)
                state.phase = phase
                self._final_draft_state = state

                signature = (
                    tuple(state.ally_picks),
                    tuple(state.enemy_picks),
                    tuple(state.all_bans),
                    state.is_your_turn_to_pick,
                )
                changed = signature != self._last_signature
                self._last_signature = signature

                suggestions = self.pick_advisor.suggest(state) if state.is_your_turn_to_pick else []
                return EngineSnapshot(
                    connected=True,
                    status_message="It's your turn to pick" if state.is_your_turn_to_pick else "In champ select",
                    phase=phase,
                    draft_state=state,
                    suggestions=suggestions,
                    comp_summary=self._comp_summary(state),
                    changed=changed,
                )

            if phase in ("GameStart", "InProgress"):
                build_advice = None
                changed = False
                comp_summary = None
                if self._final_draft_state and self._final_draft_state.your_champion:
                    self._final_draft_state.phase = phase
                    build_advice = self.build_advisor.advise(self._final_draft_state)
                    comp_summary = self._comp_summary(self._final_draft_state)
                    changed = self._build_advice_shown_for != self._final_draft_state.your_champion
                    self._build_advice_shown_for = self._final_draft_state.your_champion
                return EngineSnapshot(
                    connected=True,
                    status_message="In game",
                    phase=phase,
                    draft_state=self._final_draft_state,
                    build_advice=build_advice,
                    comp_summary=comp_summary,
                    changed=changed,
                )

            return EngineSnapshot(connected=True, status_message=f"Phase: {phase}", phase=phase)

        except LCUConnectionLost:
            self._client = None
            self._retry_flag = []
            return EngineSnapshot(connected=False, status_message="Lost connection to the League Client - reconnecting...", phase="None")
