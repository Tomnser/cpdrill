# cpdrill — notes for Claude

A local, single-user app for deliberate C++ practice (SWERC/ICPC): FastAPI + SQLite backend,
React/TypeScript frontend, exercises as data folders. The full design and every decision with
its reason are in [PLAN.md](PLAN.md); read the relevant section before changing behaviour, and
record changes there as *(changed in Mn)*.

## Architecture

```
frontend/ (React, Vite, Monaco)  ──HTTP JSON on 127.0.0.1──▶  backend/cpdrill/
  api/        thin FastAPI routers: parse request → call a service → return a view
  services/   use cases: attempts, judging, drills, stats, library, stress jobs, custom
              tests, AI reviews; build views and apply policy
  core/       pure logic + the compile/run engine (schema, loader, languages, runner,
              checkers, judge, stress, reasoning, grading, srs, drill, stats, library_export,
              review: prompt, schemas and the Anthropic call)
  db/         SQLite repositories returning frozen dataclasses; numbered migrations
exercises/<track>/<id>/   data only: exercise.yaml, statement.md, solution.cpp, tests/, …
```

Engine pipeline: `Language.build` → `runner.run` per test → `checkers.check` → `judge` verdict
(AC/WA/TLE/RE; CE short-circuits). TLE is CPU time; memory limits are advisory on macOS (peak RSS
is reported, never an MLE verdict). The C++ toolchain is the newest Homebrew `g++-NN`; plain
`g++` (Apple clang) is never used.

## Module boundaries (enforced by `backend/tests/unit/test_layering.py`)

- `core/` imports neither FastAPI nor `db/`, `services/` or `api/`.
- `db/` is the only package that imports `sqlite3`; it imports no FastAPI, services or api.
  Services type a unit of work with `db.database.Connection`.
- `services/` is the only layer that combines `core` and `db`. Policy lives here: hidden test
  data, MC answers before commitment, debriefs, solutions and disguised techniques are withheld
  while building views (`services/views.py`), never in the API layer or the frontend.
- `api/` imports services and views only, never `db/` or `sqlite3`.
- No code refers to a specific exercise id; exercise behaviour comes from `exercise.yaml`.
- Schema changes are a new `db/migrations/NNNN_name.sql`; never edit a committed migration.
- Time comes from the injectable clock (`services/clock.py`); timestamps are stored as UTC ISO
  strings with milliseconds, due dates and streaks use the local calendar day.
- Frontend API types are generated from the backend's OpenAPI schema (`make api-types`,
  `frontend/src/api/schema.d.ts`, committed); never edit them by hand.

## Running and testing

```bash
make setup       # uv sync, npm ci, config.toml from config.example.toml, build hidden tests
make dev         # backend :8000 (reload) + Vite :5173 → http://127.0.0.1:5173
make run         # built frontend served by the backend → http://127.0.0.1:8000
make check       # ruff, mypy --strict, pytest, api-types + tsc + eslint + vitest, validate
make test        # pytest only;  cd frontend && npm run test  for vitest only
```

GitHub Actions (`.github/workflows/ci.yml`) runs the same checks as parallel jobs
(macOS for anything that compiles C++, Linux for the frontend).
`make check` must pass before every commit. Tests marked `needs_compiler` need a working g++.

**Tests never touch `var/cpdrill.db`.** Every test gets a throwaway data dir: API tests build their
app with `helpers.make_client(tmp_path, …)`, unit tests open `Database(tmp_path / …)`. A
session-wide guard in `tests/conftest.py` makes opening anything under the repository's `var/`
fail. The same goes for manual checks: run the server with `CPDRILL_ROOT` pointing at a scratch
directory whose `config.toml` sets `[paths] exercises = "<repo>/exercises"` and `data = "var"`.
Time-dependent behaviour (SRS due dates, drill deadlines, timers) is tested with `FakeClock`
from `tests/helpers.py` passed to `make_client(…, clock=…)`, never with real waiting. Stress jobs
run in a background thread in the app but inline under `make_client` (its `background=` hook).
`make api-types` builds the app on a temporary data dir (`main.openapi_schema()`) for the same
reason: creating an app opens and migrates its database.

**Tests never call the Anthropic API.** The AI review exists only while `ANTHROPIC_API_KEY` is set;
`tests/conftest.py` clears it for the session. API tests pass a fake reviewer
(`make_client(…, reviewer=…)`) and `AnthropicReviewer` is tested through an `httpx2.MockTransport`.
The review prompt is `backend/cpdrill/core/prompts/review.md`.

## Adding an exercise

```bash
./cpdrill new <track>/<id> --kind stdio      # or --kind function; track: basics | stl | algorithms
# fill in exercise.yaml, statement.md, solution.cpp, wrong/*.cpp, tests/sample/,
# tests/hidden/edge-*.in, gen.py (+ tests.generate), brute.cpp, and for function exercises
# harness.cpp + starter.cpp
./cpdrill build-tests <track>/<id>           # generated hidden tests + tests/manifest.json
./cpdrill validate -v <track>/<id>           # must pass; -v shows which test rejects each wrong/
```

- [AUTHORING.md](AUTHORING.md) is the authoring guide and quality bar; the
  `.claude/skills/new-exercise` skill walks through it. The schema is in PLAN.md §4
  (`core/schema.py` is the source of truth). Only `title` and `technique` are required.
- `wrong/*.cpp` are known-wrong solutions (≥ 2, one bug each: overflow, off-by-one, too slow, …).
  Each starts with `// expect: WA` (or `TLE`, `RE`, `WA|RE`, …); `validate` judges them on the
  hidden tests only and fails if one passes, does not compile or gets another verdict. When one
  passes, strengthen the tests; never weaken the wrong solution.
- Generated `tests/hidden/gen-*` files are gitignored and rebuilt deterministically; commit
  `tests/manifest.json`, which pins their hashes. If a regenerated difference is intended, run
  `./cpdrill validate --accept`.
- Disguised exercises (`reveal_technique: false`) must not name the technique or a tag in the
  title, statement, hints or gate questions; validation checks them (whole words only).
- Function exercises: the harness `#include`s `user.cpp`, so `starter.cpp` and the user's code
  contain only the function. Review attempts start from `function.signature`, not the starter.
- Test-only exercises live in `backend/tests/fixtures/exercises/` and are not shown in the app.
