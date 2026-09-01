"""Connects to the local League Client (LCU) API.

The League Client exposes a local HTTPS REST API on a random port, secured
with a per-launch auth token. Both are passed as command-line arguments to
the LeagueClientUx process, so we read them straight out of the running
process rather than relying on install-path lockfiles (which vary by OS and
install location). This is the same technique used by community tools like
league-connect and lcu-driver.
"""
import re
from dataclasses import dataclass
from typing import Optional

import psutil
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

PROCESS_NAMES = ("LeagueClientUx.exe", "LeagueClientUx")


@dataclass
class LCUCredentials:
    port: str
    token: str

    @property
    def base_url(self) -> str:
        return f"https://127.0.0.1:{self.port}"

    @property
    def auth(self):
        return ("riot", self.token)


class LCUNotFoundError(Exception):
    """Raised when the League Client process isn't running."""


class LCUConnectionLost(Exception):
    """Raised when a previously-connected client stops responding (e.g. it was closed)."""


def find_lcu_credentials() -> Optional[LCUCredentials]:
    for proc in psutil.process_iter(["name", "cmdline"]):
        try:
            name = proc.info.get("name") or ""
            if name not in PROCESS_NAMES:
                continue
            cmdline = " ".join(proc.info.get("cmdline") or [])
            port_match = re.search(r"--app-port=(\d+)", cmdline)
            token_match = re.search(r"--remoting-auth-token=([\w-]+)", cmdline)
            if port_match and token_match:
                return LCUCredentials(port=port_match.group(1), token=token_match.group(1))
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return None


class LCUClient:
    """Thin wrapper for polling the handful of endpoints this tool needs."""

    def __init__(self, credentials: LCUCredentials):
        self.creds = credentials
        self.session = requests.Session()
        self.session.auth = credentials.auth
        self.session.verify = False

    def _get(self, path: str):
        try:
            resp = self.session.get(f"{self.creds.base_url}{path}", timeout=3)
        except requests.exceptions.ConnectionError:
            raise LCUConnectionLost()
        except requests.exceptions.RequestException:
            return None
        if resp.status_code == 404:
            return None
        if not resp.ok:
            return None
        try:
            return resp.json()
        except ValueError:
            return None

    def gameflow_phase(self) -> str:
        # This endpoint returns a bare JSON string, e.g. "ChampSelect" or "None".
        result = self._get("/lol-gameflow/v1/gameflow-phase")
        return result if result else "None"

    def champ_select_session(self) -> Optional[dict]:
        return self._get("/lol-champ-select/v1/session")

    def current_summoner(self) -> Optional[dict]:
        return self._get("/lol-summoner/v1/current-summoner")


def connect(retry_message_shown: list) -> Optional[LCUClient]:
    """Attempts one connection; returns None (and prints once) if the client isn't up yet."""
    creds = find_lcu_credentials()
    if creds is None:
        if not retry_message_shown:
            print("Waiting for the League Client to start (open League and reach the main menu)...")
            retry_message_shown.append(True)
        return None
    return LCUClient(creds)
