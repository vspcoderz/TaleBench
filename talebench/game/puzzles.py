"""Puzzle definitions.

Three kinds, all solvable purely through in-game information and/or trial
and error (which keeps the benchmark fair for weak agents — strong agents
simply solve them in fewer steps):

  riddle   - pick the single correct option from a list (deduce from clue)
  sequence - repeat a hinted sequence in order (e.g. press switches A,B,C)
  memory   - reproduce a shown sequence after it disappears

Wrong moves reset sequence/memory progress. Feedback is always given, so
brute-force works but costs steps.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .events import Event


@dataclass
class Puzzle:
    key: str
    kind: str  # "riddle" | "sequence" | "memory"
    prompt: str
    attempts: list[str]
    correct: list[str] | str
    hint: str
    on_solve: str
    wrong: str
    solved: bool = False
    progress: list[str] = field(default_factory=list)
    next_stage: str | None = None
    wrong_damage: int = 0

    def __post_init__(self) -> None:
        self.attempts = [a.lower() for a in self.attempts]
        if isinstance(self.correct, list):
            self.correct = [c.lower() for c in self.correct]
        else:
            self.correct = self.correct.lower()

    def actions(self) -> list[str]:
        return list(self.attempts)

    def act(self, cmd: str) -> Event:
        if self.solved:
            return Event(text="It's already done.")
        expected = self._expected()
        if cmd == expected:
            if self.kind == "riddle":
                self.solved = True
                return Event(text=self.on_solve, new_stage=self.next_stage)
            self.progress.append(cmd)
            if self._done():
                self.solved = True
                return Event(text=self.on_solve, new_stage=self.next_stage)
            return Event(text=f"{cmd} clicks into place. ({len(self.progress)}/{len(self.correct)})")
        if self.kind == "riddle":
            return Event(text=self.wrong, damage=self.wrong_damage)
        self.progress.clear()
        return Event(text=self.wrong, damage=self.wrong_damage)

    def _expected(self) -> str:
        if self.kind == "riddle":
            return self.correct  # type: ignore[return-value]
        return self.correct[len(self.progress)]  # type: ignore[index]

    def _done(self) -> bool:
        return len(self.progress) == len(self.correct)  # type: ignore[arg-type]

    def hint_text(self) -> str:
        return self.hint
