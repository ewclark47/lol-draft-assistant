"""Desktop GUI entry point.

Starts the FastAPI backend (api_server.py) in a background thread, serves the
built React frontend from frontend/dist, and opens both in a native OS
window via pywebview - no browser tab, no Electron/Node runtime needed.

Usage:
    cd frontend && npm install && npm run build   # once, or after UI changes
    cd ..
    python desktop_app.py

If frontend/dist doesn't exist yet, this tells you to build it first rather
than silently opening a blank window.
"""
import sys
import threading
from pathlib import Path

import uvicorn
import webview
from fastapi.staticfiles import StaticFiles

import api_server

ROOT = Path(__file__).resolve().parent
FRONTEND_DIST = ROOT / "frontend" / "dist"
API_PORT = 8756


def _start_backend():
    """Runs the FastAPI app (API routes + static frontend) in this thread."""
    uvicorn.run(api_server.app, host="127.0.0.1", port=API_PORT, log_level="warning")


def main():
    if not FRONTEND_DIST.exists():
        print("frontend/dist not found - build the frontend first:")
        print("  cd frontend")
        print("  npm install")
        print("  npm run build")
        print("  cd ..")
        print("  python desktop_app.py")
        sys.exit(1)

    # Serve the built frontend from the same FastAPI app that serves /api/*,
    # so the window loads from one origin and there's no CORS to worry about
    # in the packaged app (CORS is still enabled separately for `npm run dev`).
    api_server.app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")

    backend_thread = threading.Thread(target=_start_backend, daemon=True)
    backend_thread.start()

    webview.create_window(
        "LoL Draft Assistant",
        f"http://127.0.0.1:{API_PORT}/",
        width=900,
        height=720,
        min_size=(640, 480),
        background_color="#0e1319",
    )
    webview.start()


if __name__ == "__main__":
    main()
