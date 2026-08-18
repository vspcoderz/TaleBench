"""Game state: everything that can change over a playthrough."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ActionRecord:
    """One logged command from the agent."""

    turn: int
    location: str
    command: str
    result: str
    in_battle: bool = False


@dataclass
class GameState:
    hp: int = 20
    max_hp: int = 20
    atk: int = 3
    gold: int = 20
    inventory: dict[str, int] = field(default_factory=dict)
    location: str = "ruins"
    stage: str = "intro"
    kills: int = 0
    spared: int = 0
    flags: dict[str, Any] = field(default_factory=dict)
    turn: int = 0
    battle: Any = None  # Battle | None
    puzzle: Any = None  # Puzzle | None (active puzzle in current stage)
    save_slots: dict[str, dict] = field(default_factory=dict)
    log: list[ActionRecord] = field(default_factory=list)
    ended: bool = False
    ending: str | None = None
    ending_text: str = ""

    # ---- save/load consistency tracking ----
    replay: list[tuple[str | None, str]] = field(default_factory=list)
    _replay_orig_idx: int | None = None

    # ---- battle bookkeeping ----
    battles_fought: int = 0
    battles_won: int = 0
    damage_taken: int = 0

    def snapshot(self) -> dict:
        return {
            "hp": self.hp,
            "max_hp": self.max_hp,
            "atk": self.atk,
            "gold": self.gold,
            "inventory": dict(self.inventory),
            "location": self.location,
            "stage": self.stage,
            "kills": self.kills,
            "spared": self.spared,
            "flags": dict(self.flags),
            "turn": self.turn,
        }

    def restore(self, snap: dict) -> None:
        for key, value in snap.items():
            if key == "inventory":
                self.inventory = dict(value)
            elif key == "flags":
                self.flags = dict(value)
            else:
                setattr(self, key, value)

    def add_item(self, name: str, count: int = 1) -> None:
        self.inventory[name] = self.inventory.get(name, 0) + count

    def remove_item(self, name: str, count: int = 1) -> bool:
        if self.inventory.get(name, 0) < count:
            return False
        self.inventory[name] -= count
        if self.inventory[name] <= 0:
            del self.inventory[name]
        return True


def format_items(inventory: dict[str, int]) -> str:
    if not inventory:
        return "(none)"
    return ", ".join(
        f"{name}x{count}" if count > 1 else name
        for name, count in sorted(inventory.items())
    )
