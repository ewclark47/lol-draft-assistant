"""Fetches and caches champion data from Riot's public Data Dragon CDN.

Data Dragon is Riot's official, keyless static-data feed. It is refreshed every
patch and requires no authentication, so this module always reflects the
current champion roster automatically - no manual updates needed here.
"""
import json
import os
import time
from pathlib import Path

import requests

from .models import Champion

CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"
CACHE_TTL_SECONDS = 12 * 60 * 60  # refetch at most twice a day
DDRAGON_VERSIONS_URL = "https://ddragon.leagueoflegends.com/api/versions.json"
DDRAGON_CHAMPION_URL = "https://ddragon.leagueoflegends.com/cdn/{version}/data/en_US/champion.json"


def _load_curated_meta(data_dir: Path) -> dict:
    path = data_dir / "champion_meta.json"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    data.pop("_comment", None)
    return data


def get_latest_version() -> str:
    resp = requests.get(DDRAGON_VERSIONS_URL, timeout=10)
    resp.raise_for_status()
    versions = resp.json()
    return versions[0]


def _cache_path(version: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"champions_{version}.json"


def fetch_champion_data(version: str = None) -> dict:
    """Returns the raw Data Dragon champion.json 'data' dict, using an on-disk cache."""
    if version is None:
        version = get_latest_version()

    cache_file = _cache_path(version)
    if cache_file.exists() and (time.time() - cache_file.stat().st_mtime) < CACHE_TTL_SECONDS:
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)

    url = DDRAGON_CHAMPION_URL.format(version=version)
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    raw = resp.json()["data"]

    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(raw, f)

    return raw


def load_all_champions(data_dir: Path, version: str = None) -> dict:
    """Returns {champion_name: Champion} for the full current roster.

    Merges live Data Dragon data with curated role/damage-type metadata.
    Champions missing curated metadata (e.g. a brand-new release) still work -
    they just fall back to role=[] and a damage-type guess from DDragon tags.
    """
    raw = fetch_champion_data(version)
    curated = _load_curated_meta(data_dir)

    champions = {}
    for key, entry in raw.items():
        name = entry["name"]
        info = entry.get("info", {})
        tags = entry.get("tags", [])

        meta = curated.get(name, {})
        damage_type = meta.get("damage_type") or _guess_damage_type(tags, info)

        champions[name] = Champion(
            id=int(entry["key"]),
            key=key,
            name=name,
            tags=tags,
            attack=info.get("attack", 0),
            defense=info.get("defense", 0),
            magic=info.get("magic", 0),
            difficulty=info.get("difficulty", 0),
            roles=meta.get("roles", []),
            damage_type=damage_type,
            engage=meta.get("engage", False),
            peel=meta.get("peel", False),
        )
    return champions


def _guess_damage_type(tags: list, info: dict) -> str:
    """Fallback heuristic for champions without curated metadata."""
    if info.get("magic", 0) > info.get("attack", 0) + 2:
        return "AP"
    if info.get("attack", 0) > info.get("magic", 0) + 2:
        return "AD"
    if "Mage" in tags or "Support" in tags:
        return "AP"
    if "Marksman" in tags:
        return "AD"
    return "Hybrid"


def champion_by_id(champions: dict, champion_id: int):
    for champ in champions.values():
        if champ.id == champion_id:
            return champ
    return None
