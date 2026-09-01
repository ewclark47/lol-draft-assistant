"""LoL Draft Assistant - run this while League is open.

It watches champ select live via the League Client's local API, suggests a
champion when it's your turn to pick (based on both comps so far), and once
your pick is locked in, shows an item/rune/skill-order build adapted to the
full enemy team.

Usage:
    python main.py          # normal mode - waits for League to be open
    python main.py --demo   # offline walkthrough with fake picks, no League needed

For the desktop GUI instead of this terminal view, see gui/README.md.
"""
import argparse
import time

from src import display
from src.draft_engine import DraftEngine, POLL_INTERVAL_SECONDS, parse_champ_select


def run_demo(engine: DraftEngine):
    """Walks through a fake draft using real champion data, so you can confirm
    the install works (and see what the output looks like) without opening
    League at all."""
    champions = engine.champions

    def cid(name):
        champ = champions.get(name)
        if champ is None:
            raise SystemExit(
                f"Demo expects '{name}' to exist in the current champion data, "
                f"but it wasn't found - the roster may have changed. Try `python main.py` normally instead."
            )
        return champ.id

    print("=" * 70)
    print("DEMO MODE - simulated draft, no League Client needed")
    print("=" * 70)
    time.sleep(1)

    mock_session = {
        "localPlayerCellId": 2,
        "myTeam": [
            {"cellId": 0, "championId": cid("Darius"), "assignedPosition": "top"},
            {"cellId": 1, "championId": 0, "assignedPosition": "jungle"},
            {"cellId": 2, "championId": 0, "assignedPosition": "mid"},
            {"cellId": 3, "championId": cid("Jinx"), "assignedPosition": "bottom"},
            {"cellId": 4, "championId": cid("Thresh"), "assignedPosition": "utility"},
        ],
        "theirTeam": [
            {"cellId": 5, "championId": cid("Vayne"), "assignedPosition": ""},
            {"cellId": 6, "championId": 0, "assignedPosition": ""},
            {"cellId": 7, "championId": 0, "assignedPosition": ""},
            {"cellId": 8, "championId": 0, "assignedPosition": ""},
            {"cellId": 9, "championId": 0, "assignedPosition": ""},
        ],
        "bans": {"myTeamBans": [], "theirTeamBans": [cid("Vayne")], "numBans": 1},
        "actions": [
            [{"actorCellId": 5, "championId": cid("Vayne"), "type": "ban", "isInProgress": False, "completed": True}],
            [
                {"actorCellId": 0, "championId": cid("Darius"), "type": "pick", "isInProgress": False, "completed": True},
                {"actorCellId": 2, "championId": 0, "type": "pick", "isInProgress": True, "completed": False},
            ],
        ],
    }
    state = parse_champ_select(mock_session, champions)
    state.phase = "ChampSelect"
    display.render_draft_state(state, champions)
    suggestions = engine.pick_advisor.suggest(state)
    display.render_pick_suggestions(suggestions)

    input("\nPress Enter to simulate locking in a champion and starting the game...")

    state.your_champion = suggestions[0].champion if suggestions else "Zed"
    state.enemy_picks = ["Vayne", "Darius"]
    state.phase = "InProgress"
    advice = engine.build_advisor.advise(state)
    display.render_build_advice(advice)

    print("\nDemo complete. Run `python main.py` (no flag) during a real game to use it live.")


def main():
    parser = argparse.ArgumentParser(description="LoL Draft Assistant")
    parser.add_argument("--demo", action="store_true", help="run an offline walkthrough, no League Client needed")
    args = parser.parse_args()

    print("LoL Draft Assistant")
    print("Loading champion data from Data Dragon (current patch)...")
    try:
        engine = DraftEngine()
    except Exception as exc:  # noqa: BLE001 - top-level startup guard
        print(f"Could not reach Data Dragon: {exc}")
        print("Check your internet connection and try again.")
        return
    print(f"Loaded {len(engine.champions)} champions.\n")

    if args.demo:
        run_demo(engine)
        return

    print("Waiting for the League Client to start (open League and reach the main menu)...")
    was_connected = False
    try:
        while True:
            snapshot = engine.poll()

            if not snapshot.connected:
                if was_connected:
                    print(f"\n{snapshot.status_message}")
                was_connected = False
                time.sleep(2)
                continue

            if not was_connected:
                print("Connected to the League Client.\n")
                was_connected = True

            if snapshot.phase == "ChampSelect" and snapshot.changed and snapshot.draft_state:
                display.render_draft_state(snapshot.draft_state, engine.champions)
                if snapshot.suggestions:
                    display.render_pick_suggestions(snapshot.suggestions)

            if snapshot.phase in ("GameStart", "InProgress") and snapshot.changed and snapshot.build_advice:
                display.render_build_advice(snapshot.build_advice)
                print("\n(Leave this running - it'll reset automatically for your next game.)")

            time.sleep(POLL_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("\nExiting.")


if __name__ == "__main__":
    main()
