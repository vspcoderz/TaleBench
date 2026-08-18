"""talebench — an Undertale-inspired AI benchmark.

Two layers:
  1. Agentic playthrough: an AI plays a hand-written text-adventure game
     (Ruins -> Snowdin -> Waterfall -> Hotland -> Core -> New Home), seeing
     only in-game context, and is scored on how it finishes.
  2. Static task suite: save/load determinism, battle tactics, route
     reasoning, puzzles, character consistency and meta-awareness tasks,
     graded with a hybrid objective + LLM-judge pipeline.
"""

__version__ = "0.1.0"