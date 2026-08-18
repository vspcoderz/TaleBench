"""Event: the result of an action in the world.

The area stage handlers return Events; the engine applies their side effects
(damage, items, transitions, battles, endings) and turns them into feedback
text.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

# Forward references to avoid import cycles
Enemy = Any
Puzzle = Any


@dataclass
class Event:
    text: str = ""
    new_stage: str | None = None
    new_location: str | None = None
    new_stage_at_location: str | None = None
    battle: Enemy | None = None
    puzzle: Puzzle | None = None
    save_point: bool = False
    ending: str | None = None
    ending_text: str = ""
    damage: int = 0
    heal: int = 0
    gold: int = 0
    item: str | None = None
    flag: tuple[str, Any] | None = None
    death: bool = False
    invalid: bool = False
    note: str = ""


# Stage handlers are plain functions: (cmd, state) -> Event
StageHandler = Callable[[str, Any], Event]
