"""GUI backend. Runs DraftEngine.poll() on a timer in a background thread and
exposes the latest snapshot over HTTP for the React frontend to poll.

This is intentionally a thin wrapper - all draft logic lives in
src/draft_engine.py and is shared with the CLI (main.py). Run standalone
with `python api_server.py`, or let desktop_app.py launch it for you inside
the GUI window.
"""
import threading
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.draft_engine import DraftEngine, POLL_INTERVAL_SECONDS

app = FastAPI(title="LoL Draft Assistant API")

# The Vite dev server runs on 5173 by default; the packaged GUI loads from a
# file:// or 127.0.0.1 origin depending on platform, so we allow localhost
# broadly rather than hardcoding one origin.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["GET"],
    allow_headers=["*"],
)

_engine: DraftEngine = None
_lock = threading.Lock()
_latest_snapshot_json: dict = {
    "connected": False,
    "status_message": "Starting up...",
    "phase": "None",
    "draft_state": None,
    "suggestions": [],
    "build_advice": None,
    "changed": False,
}
_startup_error: str = None


def _run_one_poll(engine: DraftEngine):
    """Runs a single poll and publishes it. Split out from the loop below so
    it can be exercised directly in tests without spinning up a thread."""
    global _latest_snapshot_json
    snapshot = engine.poll()
    with _lock:
        _latest_snapshot_json = snapshot.to_json_dict()
    return snapshot


def _poll_loop():
    global _startup_error
    try:
        engine = DraftEngine()
    except Exception as exc:  # noqa: BLE001
        _startup_error = str(exc)
        with _lock:
            _latest_snapshot_json.update({
                "connected": False,
                "status_message": f"Could not load champion data: {exc}",
            })
        return

    while True:
        _run_one_poll(engine)
        time.sleep(POLL_INTERVAL_SECONDS)


@app.on_event("startup")
def start_background_poller():
    thread = threading.Thread(target=_poll_loop, daemon=True)
    thread.start()


@app.get("/api/status")
def get_status():
    """Single combined endpoint - phase, both comps, suggestions (when it's
    your turn), and build advice (once locked in). Poll this every ~1.5s."""
    with _lock:
        return _latest_snapshot_json


@app.get("/api/health")
def health():
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8756, log_level="warning")
