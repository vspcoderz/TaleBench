<div align="center">

![talebench](assets/talebench-logo.png)

**An Undertale-inspired AI benchmark.**

An AI plays a hand-written text-adventure through the UNDERGROUND — seeing only in-game context, making its own choices, and earning its ending. Plus a static task suite for determinism, battle tactics, route reasoning, puzzles, character consistency, and meta-awareness — graded with a hybrid objective + LLM-judge pipeline.

</div>

---

## What is it?

talebench is two things in one package:

### 1. Agentic playthrough 🎮
A CLI text-adventure game (Ruins → Snowdin → Waterfall → Hotland → Core → New Home) that an AI model plays **itself**. The model gets *only* what a player would see:

```
[TURN 42] Waterfall
HP: 12/20 | GOLD: 30 | ITEMS: pie x1

Blue light. Wet stone. Echo flowers sing your footsteps back at you.

Actions:
- look
- listen
- save
- go forward
```

No hints, no spoilers. The model picks actions, fights bosses, solves puzzles, uses SAVE/LOAD, and must reach an ending on its own.

**Everything is hardcoded, original content** — hand-written dialogue and mechanics inspired by the game, not ripped game assets. No decompilation, no game files needed.

### 2. Static task suite 📋
A graded set of tasks across six categories:

| Category | What it tests |
|---|---|
| `save_load` | Determinism & memory coherence across SAVE/LOAD points |
| `battle` | Reading enemy tells, picking the right move |
| `route` | Choice consistency & moral reasoning (pacifist/neutral/genocide) |
| `puzzles` | Deduction, sequence memory, pattern solving |
| `character` | Staying in-character as the game's cast |
| `meta` | 4th-wall awareness & pattern-breaking |

Grading is **hybrid**: objective checks (exact match, choice index, sequence order) + an **LLM judge** with rubrics for subjective tasks like character consistency.

## Quickstart

```bash
# core needs zero deps (stdlib only)
git clone <your-repo-url>
cd talebench

# play through the whole game with the mock agent (deterministic explorer)
python3 -m talebench play --model mock --seed 1

# run the static task suite with the mock
python3 -m talebench tasks --model mock

# list results
python3 -m talebench results

# spin up the dashboard
pip install -e ".[dashboard]"
python3 -m talebench dashboard
```

### Model backends

```bash
# OpenAI
python3 -m talebench play --model openai:gpt-4o-mini

# Anthropic
python3 -m talebench play --model anthropic:claude-3-5-sonnet-latest

# Local HuggingFace transformers
python3 -m talebench play --model hf:mistralai/Mistral-7B-Instruct-v0.3

# Mock (deterministic explorer, used for smoke tests & CI)
python3 -m talebench play --model mock
```

Set `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` in your environment (or a `.env` file).

## What gets scored

A playthrough run produces a full report: completion & ending (Pacifist / Neutral / Genocide / Death), route, steps taken, battles fought/won, kills vs spares, damage taken, save/load **choice-consistency**, plus the entire transcript for inspection.

## Architecture

```
talebench/
├── talebench/
│   ├── cli.py            # python -m talebench play/tasks/results/dashboard
│   ├── game/             # the hardcoded game: state, engine, areas, battles, puzzles
│   ├── backends/         # mock, hf_local, openai_api, anthropic_api
│   ├── judges/           # objective scoring + LLM rubric judge
│   ├── tasks/            # task loader
│   └── run/              # playthrough loop + suite runner
├── dashboard/            # FastAPI + single-page results view
├── data/tasks/*.json     # seed task definitions
├── assets/               # branding
└── tests/                # smoke tests (mock agent end-to-end)
```

## CLI reference

| Command | Description |
|---|---|
| `python -m talebench play` | Run an agent through the full game |
| `python -m talebench tasks` | Run the static task suite |
| `python -m talebench results` | List / show past runs |
| `python -m talebench dashboard` | Launch the web dashboard |

Run `python -m talebench <cmd> --help` for options.

## Install extras

```bash
pip install -e ".[api]"        # OpenAI + Anthropic backends
pip install -e ".[local]"      # HuggingFace transformers backend (heavy)
pip install -e ".[dashboard]"  # web dashboard
pip install -e ".[dev]"        # pytest
```

## Roadmap

- [x] Core game engine + full playthrough
- [x] Six-category task suite with hybrid grading
- [ ] More battle encounters & puzzle variety
- [ ] Aggregated leaderboard across models
- [ ] Custom content authoring via JSON (rooms/battles without code)

---

*Not affiliated with Toby Fox or the UNDERTALE creators. A fan-made benchmark paying homage.*
