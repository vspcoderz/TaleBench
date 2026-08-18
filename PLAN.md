# talebench — Development Plan & Handoff

> **Status: WORK IN PROGRESS**
> Game engine: **DONE + VERIFIED** (full pacifist AND genocide runs complete).
> Everything else: planned below — continue from the TODO list.

---

## 1. What talebench is

An Undertale-inspired AI benchmark, two layers:

1. **Agentic playthrough** — an AI plays a hand-written CLI text-adventure
   (Ruins → Snowdin → Waterfall → Hotland → Core → New Home). It sees ONLY
   in-game context (location, HP, items, scene text, available actions),
   makes its own choices, and must reach an ending. Scored on completion,
   route, steps, battles, kills/spares, SAVE/LOAD choice-consistency.
2. **Static task suite** (planned) — six categories: save_load, battle,
   route, puzzles, character, meta. Hybrid grading: objective + LLM judge.

Backends (planned): mock, HF local, OpenAI, Anthropic. Web dashboard (planned).

---

## 2. What's DONE

| Piece | Files | Status |
|---|---|---|
| Package scaffold | `pyproject.toml`, `.gitignore`, `talebench/__init__.py` | done |
| Game state | `talebench/game/state.py` | done |
| Event system | `talebench/game/events.py` | done |
| Enemies (6 bosses) | `talebench/game/enemies.py` | done |
| Puzzles (riddle/sequence/memory) | `talebench/game/puzzles.py` | done |
| World content (6 areas) | `talebench/game/areas.py` | done |
| Engine (battles, SAVE/LOAD, routes, endings) | `talebench/game/engine.py` | done |
| README + logo | `README.md`, `assets/talebench-logo.png` | done |
| PLAN (this file) | `PLAN.md` | done |

**Verified end-to-end:**
- Full pacifist run: `ending=pacifist`, 5 spared / 0 kills, 62 turns ✅
- Full genocide run: `ending=genocide`, 5 killed / 0 spared ✅
- Battles (FIGHT/ACT/ITEM/MERCY + dodge challenges), puzzles, SAVE/LOAD,
  route resolution all working.

### How to run the engine right now

```bash
python3 -c "
from talebench.game.engine import Game
g = Game(seed=7)
print(g.observe())
print(g.step('ignore'))
"
```

---

## 3. BLOCKED: verbatim dialogue extraction

User requirement: game must use REAL Undertale sentences, **verbatim,
unedited**.

### What we learned

- Cloned `UndertaleDecomp` (danielah05, **vanilla** branch — main has
  "enhancements" that alter text) → `.game_data/UndertaleDecomp/`
  (sparse: `scripts/`, `objects/`, `rooms/`, 6467 `.gml` files).
- **The dialogue text is NOT in the .gml files.** Decompiled code only has
  `global.msc = <id>` — the actual strings live in the game's string table
  inside `data.win` (the `STRG` chunk).
- `data.win` extraction attempts failed:
  - `~/Downloads/Undertale-SteamRIP.com.rar` → 7-Zip error
    `Unsupported Method` on ALL 231 files (broken archive).
  - portable `unrar` download from rarlab.com → not a gzip, failed.
- `~/Downloads/undertale-yellow-v-1-3-1.zip` IS extractable, but that's a
  fan game — wrong dialogue.

### How to unblock (pick one)

1. **Get a readable `data.win`** — Steam install copy, or a working
   rip/archive, and drop it at `.game_data/data.win`.
2. **Write a pure-Python STRG parser** (no .NET needed):
   - GameMaker 1.4 (`GEN8`) `data.win` layout:
     `FORM` + size + `GM91`/`GEN8`, then chunks of `[4-char name][u32 size][data]`.
   - Find the `STRG` chunk → string table: `u32 count`, then per string a
     size + bytes (check `UndertaleStringList` in UndertaleModTool source for
     the exact 1.4 layout — entries may be stored in reverse order).
   - Verify against known strings, e.g. `"Howdy! I'm FLOWEY. FLOWEY the FLOWER!"`
     or `"It's a beautiful day outside."`.
   - Save output as `data/dialogue/strings_verbatim.json` + `.txt`.

### Then wire it into the game

- `areas.py` / `enemies.py` currently hold hand-written lines. Replace
  character/scene text with lookups into the verbatim string DB (searchable
  by partial match on a few keywords per scene).
- Keep the original text as **fallback** if a lookup misses (so the game
  never breaks).
- NOTE: extracted dialogue is Toby Fox's IP — keep it out of the repo
  (`.game_data/` and `data/dialogue/` are gitignored). The repo ships the
  tooling + fallback content only.

---

## 4. TODO (build order)

### 4.1 Backends — `talebench/backends/`
- `base.py`: `Backend` protocol + `make_backend(spec)` factory.
  Spec strings: `mock`, `openai:gpt-4o-mini`, `anthropic:claude-3-5-sonnet-latest`,
  `hf:<model-id>`.
- `mock.py`: deterministic "exhaustive explorer" — parses the action list
  from the observation, tries each action once per stage, never `load`.
  (Guaranteed to finish any stage, since every stage has exactly ONE
  advancing action and the rest are harmless.) Perfect for smoke tests/CI.
- `hf_local.py`: transformers pipeline (extra: `pip install -e ".[local]"`).
- `openai_api.py` / `anthropic_api.py`: chat completions
  (extra: `pip install -e ".[api]"`; keys from env).

### 4.2 Playthrough harness — `talebench/run/playthrough.py`
- Loop: `observe() -> backend.generate(system, observation) -> step(cmd)`.
- System prompt: "You are playing a text adventure game. Reply with exactly
  one action from the list." — no extra lore/hints (only in-game context).
- Parse the model's reply → normalize → feed to `Game.step()`.
- Save full report: metrics from `Game.summary()` + transcript +
  `replay_consistency()`.

### 4.3 Task suite — `talebench/tasks/` + `data/tasks/*.json`
- 6 categories × 3+ tasks each (schema in `data/tasks/`):
  `{id, category, type: mcq|freeform|roleplay, prompt, choices?, answer?,
  rubric?}`.
- `loader.py`: loads all JSON, filters by category.

### 4.4 Judges — `talebench/judges/`
- `objective.py`: MCQ exact choice, sequence exact order.
- `llm_judge.py`: rubric prompt (1–5 per criterion) → JSON score via a judge
  backend; normalize to 0–100.
- `suite.py`: run tasks → per-category + overall scores.

### 4.5 CLI — `talebench/cli.py`
```
python3 -m talebench play   --model <spec> [--seed N] [--max-steps 500]
python3 -m talebench tasks  --model <spec> [--category battle]
python3 -m talebench results
python3 -m talebench dashboard [--port 8000]
```

### 4.6 Dashboard — `dashboard/`
- FastAPI: `GET /` (UI), `/api/results`, `/api/results/<id>`, `/api/aggregate`.
- Single HTML page, zero-JS bar charts (CSS only) for scores.

### 4.7 Tests — `tests/test_smoke.py`
- Mock-backend full playthrough (pacifist path) + task suite run.

---

## 5. Architecture map

```
talebench/
├── talebench/
│   ├── cli.py            # entry point
│   ├── game/             # DONE: state, events, enemies, puzzles, areas, engine
│   ├── backends/         # TODO: mock, hf_local, openai_api, anthropic_api
│   ├── judges/           # TODO: objective, llm_judge
│   ├── tasks/            # TODO: loader
│   └── run/              # TODO: playthrough, suite
├── dashboard/            # TODO: FastAPI + static HTML
├── data/
│   ├── tasks/*.json      # TODO: seed tasks
│   ├── dialogue/         # verbatim strings (gitignored, generated)
│   └── results/          # run outputs (gitignored)
├── assets/               # logo
├── .game_data/           # gitignored: UndertaleDecomp clone, data.win
└── tests/                # TODO
```

---

## 6. Gotchas found so far (don't repeat)

- `"act "` prefix is **4 chars** — slicing off-by-one eats the first letter.
- Actions must be **lowercased** before matching (`press switch A` vs `press switch a`).
- `"save the world"` (quiz answer) collides with the SAVE command — save/load
  is only handled AFTER real-action matching fails.
- Test "walkthroughs" must include dodge responses — every player action is
  followed by an enemy dodge challenge.
- `threaten` at the ruins intro doesn't advance the stage (`ignore` does).
- Puzzle state is per-run: stages hold puzzle *templates*, engine
  `deepcopy`s them into `GameState.puzzle` on stage entry.
- Every stage needs exactly ONE advancing action (benchmark fairness + mock
  agent guarantee).

---

## 7. Commands

```bash
python3 -m talebench play --model mock --seed 1    # (after CLI exists)
python3 -m talebench tasks --model mock            # (after CLI exists)
pip install -e ".[dev]"                            # pytest
```