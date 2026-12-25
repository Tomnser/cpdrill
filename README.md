# cpdrill

[![CI](https://github.com/Tomnser/cpdrill/actions/workflows/ci.yml/badge.svg)](https://github.com/Tomnser/cpdrill/actions/workflows/ci.yml)

A local training app for competitive programming in C++, built to prepare for
[SWERC](https://swerc.eu), the ICPC regional contest for south-western Europe. It combines an
online-judge-style workflow (editor, samples, hidden tests, verdicts) with deliberate practice:
you reason before you code, and solved problems come back on a spaced-repetition schedule to be
rewritten from scratch.

**Stack:** Python 3.12, FastAPI, SQLite · React 19, TypeScript, Vite, Monaco · GCC with C++20

![Stress testing a wrong solution: the app finds a small counterexample](docs/images/stress.png)

*A stress test comparing a buggy solution with a brute force finds a two-number counterexample.*

## What it does

- **Judge.** Compiles with GCC, runs each test in its own process group with CPU-time limits, and
  reports AC / WA / TLE / RE / CE. Compiler errors appear as markers in the editor, and a failing
  test can be re-run with AddressSanitizer and UBSan.
- **Reasoning gate.** Almost every exercise asks about the approach or its pitfalls before the editor
  unlocks. "Disguised" exercises hide the technique, as a contest would.
- **Spaced repetition.** An SM-2 scheduler grades each attempt automatically from its hints, failed
  submits and solve time. A due exercise opens as a blank rewrite, with the previous code hidden.
- **Stress testing.** Compares your code with a brute force on random inputs, stops at the first
  mismatch, and can save it as a custom test.
- **Drills, dashboard and library.** Timed mixed sessions, progress and median solve times, and a
  versioned template library that exports to a Markdown or LaTeX team notebook.
- **Optional AI review.** With an Anthropic API key set, it asks Socratic questions while an attempt
  is open and gives a full review once it has ended.

It ships with 28 exercises (language basics, STL, algorithms) in English.

| Reasoning before coding | Dashboard (demo data) |
|---|---|
| ![Reasoning gate](docs/images/gate.png) | ![Dashboard](docs/images/dashboard.png) |

## How it is built

```
frontend/   React + TypeScript; API types generated from the backend's OpenAPI schema
backend/cpdrill/
  api/        thin FastAPI routers
  services/   use cases and policy (what may be shown, and when)
  core/       judge engine, scheduler, grading: no web or database imports
  db/         SQLite repositories and numbered migrations
exercises/  data only: statement, solution, brute force, generator, tests, known-wrong solutions
```

Some decisions worth a look:

- **The tests are tested.** Every exercise ships known-wrong solutions (overflow, off-by-one, too
  slow, …), 104 in total. Validation fails unless the hidden tests reject each one with the
  verdict it declares.
- **Hidden tests are reproducible.** Large inputs are generated from fixed seeds instead of being
  committed, and a manifest of hashes proves that a rebuilt set is identical.
- **Layering is enforced.** A test parses the imports and fails if, for example, `core/` reaches
  into the database or a router contains SQL access.
- **Withheld means not sent.** Hidden tests, answers and solutions are filtered by the server, not
  merely hidden in the UI.
- **macOS's first-launch check is not timed.** The system scans each new executable, which could
  turn a correct first run into a TLE. Each binary is warmed up without running any user code.

The full design, with the reasoning behind each decision, is in [PLAN.md](PLAN.md).

## Setup

Requirements: macOS, Homebrew GCC (`brew install gcc`), `uv` (`brew install uv`), Node 24 with npm.

```bash
make setup        # install Python + npm deps, create config.toml, build generated hidden tests
make run          # build the frontend, serve everything → http://127.0.0.1:8000
```

For development:

```bash
make dev          # backend :8000 + Vite :5173 with hot reload → http://127.0.0.1:5173
make check        # ruff, mypy --strict, pytest, frontend typecheck/lint/vitest, validate
```

On an exercise page, `Cmd+Enter` runs the samples and `Cmd+Shift+Enter` submits. Your progress stays
in a local SQLite database under `var/`. The AI review is off unless `ANTHROPIC_API_KEY` is set; when
you request one, your code and the exercise are sent to the Anthropic API.

> cpdrill runs the code you submit directly on your machine, without a security sandbox. It listens
> on `127.0.0.1` only and has no authentication, so do not expose it to a network.

## Authoring exercises

```bash
./cpdrill new algorithms/my-exercise --kind stdio    # or --kind function
./cpdrill build-tests algorithms/my-exercise          # gen.py → hidden inputs, solution → outputs
./cpdrill validate algorithms/my-exercise             # must pass before committing
```

The full guide is [AUTHORING.md](AUTHORING.md). Every exercise ships known-wrong solutions in
`wrong/` (overflow, off-by-one, too slow, …), and `validate` fails unless the hidden tests reject
each one with the verdict it declares. `make validate` checks every exercise.

Generated hidden tests (`tests/hidden/gen-*`) are gitignored and rebuilt with
`make build-tests`, which skips exercises whose inputs are unchanged. The committed
`tests/manifest.json` pins every hidden file's hash. `validate` regenerates the tests and fails on
any difference. If a difference is intended, record it with:

```bash
./cpdrill validate --accept
```

## Known limitations

- Memory limits are **advisory**: macOS does not enforce `RLIMIT_AS`, so cpdrill reports peak
  memory and flags runs over the limit, but never gives an MLE verdict.
- Time limits use CPU time on your laptop. Judges are often slower, so keep a margin.

## License

[MIT](LICENSE)
