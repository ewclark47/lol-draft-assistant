"""Shared data structures for the draft assistant."""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Champion:
    """A champion as known to the tool, merging Data Dragon + curated metadata."""
    id: int
    key: str          # Data Dragon internal key, e.g. "MonkeyKing"
    name: str         # Display name, e.g. "Wukong"
    tags: list = field(default_factory=list)          # Data Dragon tags, e.g. ["Fighter", "Tank"]
    attack: int = 0
    defense: int = 0
    magic: int = 0
    difficulty: int = 0
    roles: list = field(default_factory=list)          # curated: ["top"], ["jungle"], etc.
    damage_type: str = "Hybrid"                          # curated: AD / AP / Hybrid / True
    engage: bool = False
    peel: bool = False


@dataclass
class DraftState:
    """A snapshot of the champ select session at a point in time."""
    your_cell_id: Optional[int] = None
    your_assigned_role: Optional[str] = None
    ally_picks: list = field(default_factory=list)      # list[str] champion names, in pick order
    enemy_picks: list = field(default_factory=list)     # list[str] champion names revealed so far
    all_bans: list = field(default_factory=list)        # list[str] champion names banned by either side
    your_champion: Optional[str] = None                  # set once you've locked in
    phase: str = "None"                                   # LCU gameflow phase
    is_your_turn_to_pick: bool = False


@dataclass
class PickSuggestion:
    champion: str
    score: float
    reasons: list = field(default_factory=list)
