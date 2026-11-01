# cpdrill

A local app for deliberate C++ practice for SWERC/ICPC. The design is in [PLAN.md](PLAN.md).

## Setup

Requirements: macOS, Homebrew GCC (`brew install gcc`), `uv` (`brew install uv`), Node 20+ with npm.

```bash
make setup        # install Python + npm deps, create config.toml, build generated hidden tests
make dev          # backend :8000 + Vite :5173 with hot reload → http://127.0.0.1:5173
make run          # build the frontend, serve everything from :8000 → http://127.0.0.1:8000
make check        # ruff, mypy --strict, pytest, frontend typecheck/lint/vitest, validate
```

Pages: the **dashboard** (`/`: due reviews, the next 7 days, progress, streak, median solve
times), the **exercise list** (`/exercises`, filterable by status including "due"), and **drill**
(`/drill`: a timed run of several exercises, due reviews first).

Reviews: exercises with `srs: true` are scheduled with SM-2 from an automatic grade (give up or
time out → again; ≥2 hints or ≥2 failed submits → hard; first submit AC with no hints within the
target time → easy; otherwise good). Opening a due exercise starts a **blank rewrite**: an empty
editor (or only the function signature), shuffled reasoning choices, previous code hidden.

Shortcuts on an exercise page: `Cmd+Enter` runs the samples, and `Cmd+Shift+Enter` submits
(samples, then hidden tests). On a runtime error, **Re-run with sanitizers** builds with
`-O0 -g -fsanitize=address,undefined` and shows the report.

## Authoring exercises

```bash
./cpdrill new algorithms/my-exercise --kind stdio    # or --kind function
./cpdrill build-tests algorithms/my-exercise          # gen.py → hidden inputs, solution → outputs
./cpdrill validate algorithms/my-exercise             # must pass before committing
```

The full guide is [AUTHORING.md](AUTHORING.md). Every exercise ships known-wrong solutions in
`wrong/` (overflow, off-by-one, too slow, …), and `validate` fails unless the hidden tests reject
each one with the verdict it declares. `make validate` checks every exercise. Generated hidden tests (`tests/hidden/gen-*`) are
gitignored and rebuilt with `make build-tests`, which skips exercises whose inputs are
unchanged. The committed `tests/manifest.json` pins every hidden file's hash. `validate`
regenerates the tests and fails on any difference. If a difference is intended, record it with:

```bash
./cpdrill validate --accept
```

## Known limitations

- Memory limits are **advisory**: macOS does not enforce `RLIMIT_AS`, so cpdrill reports peak
  memory and flags runs over the limit, but never gives an MLE verdict.
- Time limits use CPU time on your laptop. Judges are often slower, so keep a margin.
