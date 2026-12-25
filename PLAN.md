# cpdrill — Implementation Plan

Status: **approved 2026-10-30**. Milestones 1–7 (core engine, UI skeleton, reasoned flow, SRS + drill + dashboard, template library + stress testing, AI review, seed content + authoring guide) are done, plus a draft-safety fix after M3 and two rule changes after M4 (review rules in drills, non-due cards only move earlier). A first-launch warm-up for fresh binaries followed M5. **All planned milestones are done:** 28 seed exercises (6 basics, 10 stl, 12 algorithms, 4 of them disguised), each with known-wrong solutions that `validate` proves the hidden tests reject. Changes made during implementation are marked *(changed in Mn)*.

---

## 0. Findings from probing this machine (2026-10-30)

| Check | Result | Consequence |
|---|---|---|
| Arch | `arm64` (Apple Silicon) | — |
| Homebrew GCC | `g++-16` (GCC 16.2.0) in `/opt/homebrew/bin` | Main compiler. `bits/stdc++.h` + `__gnu_pbds` compile and run. |
| GCC `-fsanitize=address,undefined` | **Works.** A heap overflow gives a symbolized ASan report with `oob.cpp:2`. Signed overflow gives a UBSan report. | The debug run uses GCC. The clang fallback stays as the code path for machines where the probe fails. |
| UBSan default behaviour | Prints the error, then **exits 0** | The debug profile adds `-fno-sanitize-recover=all` so that UB becomes RE. |
| libstdc++ assertions (found in M1) | GCC 16 at `-O0` already aborts on `v[i]` out of range and `erase(end())` | The debug profile sets `-D_GLIBCXX_ASSERTIONS` explicitly. |
| Apple clang ASan binary | **Hung** until my 15 s alarm killed it (this may be caused by the sandbox I ran in) | The startup probe runs a *buggy* program under a timeout and requires both a report and a nonzero exit. Compiling a clean program is not enough to pass the probe. |
| Default macOS stack (8 MB) | Recursion of depth 2·10⁶ → **SIGSEGV** | Release and debug links add `-Wl,-stack_size,0x10000000` (256 MB), which matches judges whose stack limit is the memory limit. You can override it in config. A recursive DFS then fails because of a bug, not because of macOS. |
| `uv` | **Not installed** | `make setup` checks for it and tells you to run `brew install uv`. I will not install it without asking. |
| node / npm | v24.18 / 11.16 | OK |
| Python | 3.12 at `/opt/homebrew/bin/python3.12` | uv uses it. |
| Git | `SWERC/` is not a repo | Milestone 1 runs `git init`. |

---

## 1. Key decisions (with justification)

1. **Persistence: plain `sqlite3`, not SQLModel.** The schema is small and stable. Explicit SQL is easy to read and test, and it passes `mypy --strict` without plugin issues. SQLModel would add a second model system next to the Pydantic DTOs. All SQL lives in `db/` repository modules that return frozen dataclasses. `db.database.Connection` is re-exported so that services can type a unit of work without importing `sqlite3`; a layering test enforces that only `db/` imports it. Migrations are numbered `.sql` files tracked with `PRAGMA user_version`.
2. **SRS: SM-2 (Anki-style, 4 grades), not FSRS.** FSRS only beats SM-2 when its parameters are fitted to hundreds of reviews. With one user and about 30 cards there is too little data to fit them. The four auto-derived grades (again/hard/good/easy) map directly onto SM-2. The scheduler is a single pure function `schedule(card, grade, today) -> card`. It is fully unit-tested. *(M4 details)* Ease starts at 2.5, again −0.20, hard −0.15, easy +0.15, floor 1.3. Intervals: again → 1 day (lapse, reps reset); first success hard 1 / good 1 / easy 4; second success good 6; later good = interval·ease, hard = interval·1.2, easy = good·1.3; a success always adds at least a day, hard ≤ good < easy, cap 365 days. Due dates are local calendar days.
3. **Stress progress: polling (`GET /api/stress/{job}` every ~300 ms), not websockets.** One user, one job at a time. Polling has no connection state and is easy to test. *(M5 details)* Starting a job cancels the one in progress. The runner that starts a job's thread is injected (`create_app(…, background=…)`), so API tests run jobs inline and see them finished without waiting; one test covers the real thread.
4. **CE parsing: regex on GCC/clang text diagnostics** (`-fno-diagnostics-color`). Both compilers print `file:line:col: error|warning|note: msg`. GCC's JSON/SARIF formats are GCC-only and have changed between versions.
5. **Function exercises need no line remapping.** The user's code is written to its own file `user.cpp`, which `harness.cpp` `#include`s, so the compiler already reports `user.cpp:LINE`. Diagnostics whose location is in `harness.cpp` (for example a wrong signature) are attached to line 1 and labelled "harness". No line arithmetic is needed.
6. **Frontend types are generated from FastAPI's OpenAPI schema** (`openapi-typescript`, `make api-types`). The backend's Pydantic DTOs are the single source of truth, and the TS client cannot drift from them.
7. **Data lives in the repo:** `var/cpdrill.db` and `var/cache/` (gitignored), configurable in `config.toml`.
8. **Generated hidden tests are not committed** *(changed in M1)*. A max-size test is several MB, so committing them for ~28 exercises would add 100+ MB to git. `tests/hidden/gen-*` is gitignored and rebuilt deterministically by `make build-tests` (part of `make setup`), using fixed seeds and `random.Random(seed)` in `gen.py`. Hand-written `edge-*` tests and their outputs are committed. Each exercise also has a committed `tests/manifest.json` (see §4) that pins the exact bytes of every hidden file, so a rebuilt test set is proven identical.
9. **Answers are enforced server-side.** The API does not send any of these until they are allowed: MC answer indices and `explain`, hidden test data, `debrief.md`, the reference solution, the technique and tags of a disguised exercise. Locally this is honour-system anyway, but enforcing it on the server keeps the UI honest and simple.

---

## 2. Architecture

```
            ┌────────────── frontend (React/TS/Vite) ──────────────┐
            │ pages · components · generated API client (OpenAPI)  │
            └───────────────────────────┬──────────────────────────┘
                                        │ HTTP JSON (127.0.0.1)
┌───────────────────────────── backend/cpdrill ─────────────────────────────┐
│ api/       thin routers: parse DTO → call services → return DTO          │
│ services/  use-case orchestration (attempt lifecycle, submit, drill…)    │
│              ↓ uses core (pure/engine)        ↓ uses db (persistence)     │
│ core/      schema · loader · languages · runner · checkers · judge ·     │
│            stress · srs · grading · review · library_export · config     │
│ db/        the only module importing sqlite3                             │
└──────────────────────────────────────────────────────────────────────────┘
                     exercises/  (data only: yaml, md, cpp, py)
```

**Layering rules (enforced by an AST-based import test in pytest, `tests/unit/test_layering.py`):**
- `core/` imports neither `fastapi` nor `db/`. It is pure logic plus the subprocess engine.
- `db/` imports `core.schema` types only.
- `services/` is the only layer that combines `core` and `db`. I added it to your layout so that `api/` really contains no business logic. For example, "end the attempt, derive the grade, update the SRS card" must live somewhere that is neither a router nor `core`.
- `api/` imports `services/` and DTOs only.
- Nothing outside `exercises/` refers to a specific exercise id.

### Engine pipeline

```
Exercise + user code
  → Language.build(BuildRequest{sources, profile}) → BuildResult{ok, artifact, diagnostics[], compiler, flags, cached}
  → for each TestCase: runner.run(cmd, stdin, time_limit) → RunResult{stdout, stderr, exit_code, signal, wall_ms, cpu_ms, peak_rss, timed_out}
  → checkers.check(spec, input, expected, actual) → CheckResult{ok, message}
  → judge: RunResult + CheckResult → TestVerdict{AC|WA|TLE|RE}; CE short-circuits
```

- **Runner:** creates a fresh `tempfile.TemporaryDirectory`, starts the process with `subprocess.Popen(..., start_new_session=True)`, and waits on stdin/stdout via `communicate(timeout=...)`. On timeout it calls `os.killpg(pgid, SIGKILL)`. `os.wait4` returns the rusage, which gives CPU time and peak RSS (macOS reports `ru_maxrss` in bytes). Output is capped at 64 MB; above that the verdict is "output limit".
- **TLE** means CPU time > `time_ms` *(changed in M1 from wall time)*. CPU time stays stable while `validate` runs exercises in parallel. A wall-clock hard kill at `2 × time_ms + 500 ms` stops programs that sleep or hang. The debug profile multiplies the limit by `debug_time_factor` (default 5).
- **Memory: best-effort, stated honestly.** macOS does not enforce `RLIMIT_AS`. The app reports the peak RSS of each test and shows a **"⚠ exceeded memory limit (advisory)"** badge when `peak_rss > memory_mb`. It never sets an MLE verdict. This is written in the UI tooltip, `AUTHORING.md` and `CLAUDE.md`.
- **Binary cache:** the key is `sha256(language id, compiler path + --version, flags, every source file's name+bytes)`. Binaries go in `var/cache/bin/<key>`. "Run", then "Submit" on the same code reuses the binary. The cache uses LRU eviction above 500 MB.
- **First-launch warm-up** *(changed after M5)*: macOS checks every new executable on its first launch, outside the process's CPU time, which took up to ~3 s here and was charged to the first test as a TLE. Every C++ program now links a small extra file first (`cpdrill_warmup.cpp`, generated by `cpp.py`) whose constructor calls `_exit(0)` before `main` when `CPDRILL_WARMUP` is set; each fresh build is launched once that way, so the check happens during the build and no user code runs. Mach-O has no constructor priorities, but initialisers run in link order, so linking the file first puts it before the user's globals (checked under GCC, GCC + sanitizers and clang). Cached builds are not warmed again; the file's bytes are part of the cache key, so binaries from before the change are rebuilt once. Measured: a fresh build's first test went from 300 ms–3 s to ~15 ms.
- **Toolchain detection (once at startup, `core/languages/cpp.py`):**
  1. If `config.toml` sets `cpp.compiler`, use it. Otherwise glob `$(brew --prefix)/bin/g++-[0-9]*` and pick the highest version. `g++` and `c++` are never used.
  2. Sanitizer probe: compile a program with a known heap overflow using `-fsanitize=address,undefined`, run it with a 10 s timeout, and require exit ≠ 0 and `AddressSanitizer` in stderr. If GCC fails the probe, run the same probe with `clang++` and `-I runtime/include`. If both fail, the debug run is disabled and the UI says why.
  3. If no GCC is found, use clang++ + shim for both profiles and show a persistent UI banner ("no GCC; `__gnu_pbds` unavailable"). An exercise that uses pbds then fails `validate` with a compile error.
  - The result is a `Toolchain` model exposed at `GET /api/toolchain`. Every BuildResult records the compiler and flags it used, and the Results tab shows them.
- **Profiles:**
  - `release`: `-std=c++20 -O2 -Wall -Wextra -Wshadow` + stack flag
  - `debug`: `-std=c++20 -O0 -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -D_GLIBCXX_ASSERTIONS` + stack flag. The assertions catch `v[i]` out of range and `erase(end())` with a readable message. GCC 16 enables them by default at `-O0`, but setting the flag explicitly makes this independent of the GCC version., env `ASAN_OPTIONS=detect_leaks=0:abort_on_error=0`, `UBSAN_OPTIONS=print_stacktrace=1`
- **Checkers:** `exact` (byte-equal after normalizing trailing whitespace per line and trailing newlines), `tokens` (whitespace-split equality), `float:EPS` (tokens; numeric tokens match if abs **or** relative error ≤ EPS), `custom`. `custom` runs `python checker.py <input> <expected> <actual>` with the uv venv interpreter: exit 0 = AC, 1 = WA, stdout = message, anything else is a checker error and is shown as an internal error, never as WA.
- **Stress:** loops `gen.py <seed> <stress.gen_args...>` → brute (release build) → user (release build) → checker, and stops at the first mismatch, TLE or RE. Runs in a background thread. Jobs are kept in an in-memory registry with progress, plus a cancel flag.
- **Languages are plugins:** `Language` is a `typing.Protocol` with `id`, `display_name`, `source_ext`, `status() -> ToolchainStatus` and `build(request) -> BuildResult`. The `BuildResult` carries the run command and its environment. File names come from the extension: `starter<ext>`, `harness<ext>`, and `main<ext>` or `user<ext>` for the user's code. Reference programs (`solution.cpp`, `brute.cpp`) are always C++. `python.py` implements the protocol: `build` raises `NotImplementedError` and `status()` reports it as unavailable. The registry assigns it into a `list[Language]`, so mypy proves it conforms. Test data is stdin/stdout only, so tests are shared across languages.

---

## 3. File tree

```
SWERC/                              (repo root = the cpdrill app)
  Makefile                          setup · dev · run · build · build-tests · validate · test · lint · typecheck · check · api-types
  cpdrill                           wrapper script: runs the CLI from any directory
  config.example.toml               copied to config.toml (gitignored) by `make setup`
  PLAN.md  CLAUDE.md  AUTHORING.md  README.md   (CLAUDE.md written after M4; AUTHORING.md in M7)
  .claude/skills/new-exercise/SKILL.md
  .github/workflows/ci.yml          `make check` as parallel macOS jobs *(added after M7)*
  docs/images/                      README screenshots *(added after M7)*
  runtime/include/bits/stdc++.h     shim: every standard header, used only with clang
  var/                              gitignored: cpdrill.db, cache/bin/
  backend/
    pyproject.toml                  uv project; ruff, mypy, pytest config; `cpdrill` console script
    cpdrill/
      __init__.py
      main.py                       FastAPI app factory; serves frontend/dist in `run` mode
      cli.py                        typer: new · build-tests · validate · serve
      core/
        config.py                   Settings (Pydantic) loaded from config.toml
        schema.py                   Exercise yaml models
        exercise.py                 loaded Exercise (spec + folder), file-name conventions
        loader.py                   discover + validate → Registry
        tests_io.py                 TestCase discovery (sample/hidden/custom)
        scaffold.py · testgen.py · validate.py   logic behind `cpdrill new | build-tests | validate`
        languages/{base.py,cpp.py,python.py,registry.py}
        diagnostics.py              compiler-output → Diagnostic[] parser
        runner.py                   sandbox dir, timeouts, killpg, rusage
        checkers.py
        judge.py                    run a test set → JudgeReport
        stress.py
        srs.py                      SM-2, pure
        grading.py                  attempt facts → Grade, pure
        drill.py                    queue selection, pure
        review.py                   prompt building, response schema, API call
        library_export.py           Markdown + LaTeX notebook rendering, pure
        prompts/review.md           editable prompt template
        templates/new_exercise/     scaffolding for `cpdrill new` (common/ + stdio/ or function/)
      db/
        database.py  migrations/0001_attempts.sql   (each milestone adds its own migration)
        attempts.py  submissions.py  drafts.py  srs.py  library.py  custom_tests.py  reviews.py  drills.py  stats.py
      services/
        views.py                    request/response models (changed in M2, was api/dto.py)
        context.py                  wires config, catalog, languages into Services
        catalog.py                  exercise registry, re-read from disk on list
        languages.py · toolchain.py language lookup, compiler status
        exercises.py                list/detail, disguise redaction
        judging.py                  run/submit/debug-run orchestration, hidden-data policy
        attempts.py · stress.py · drills.py · library.py · reviews.py · stats.py   (later milestones)
      api/
        deps.py                     FastAPI dependency giving routers the Services
        routers/{meta,exercises,judge,…}.py
    tests/
      unit/        test_schema, test_loader, test_checkers, test_diagnostics, test_srs, test_grading, test_drill, test_library_export, test_review_prompt, test_layering
      engine/      test_runner (TLE/RE/killpg/large output), test_cpp_toolchain, test_judge, test_stress   (marked `needs_compiler`)
      api/         end-to-end flows with TestClient + temp DB + fixture exercises
      fixtures/exercises/…          tiny exercises used by tests (not shown in the app)
  frontend/
    package.json  vite.config.ts  tsconfig.json  eslint config
    src/
      api/{schema.d.ts (generated, committed), client.ts, queries.ts}
      monaco/setup.ts               bundles Monaco locally (no CDN) for @monaco-editor/react
      lib/{markers,filters,format}.ts (+ *.test.ts)   pure helpers, unit-tested with vitest
      pages/{ExerciseListPage,ExercisePage,…}.tsx
      components/{CodeEditor,DiffView,Statement,ResultsPanel,TestRow,Markdown,…}.tsx
  exercises/
    basics/<id>/…   stl/<id>/…   algorithms/<id>/…
```

**Libraries.** Backend: fastapi, uvicorn, pydantic v2, pyyaml, typer, anthropic; dev: ruff, mypy, pytest, import-linter. Frontend: react, react-router, @tanstack/react-query, @monaco-editor/react (editor, diff view, and `monaco.editor.colorize` for highlighting in the library, so no second highlighter), react-markdown + remark-math + rehype-katex, openapi-typescript; dev: vitest, eslint.

*(changed in M2)* Request/response models live in `services/views.py`, not `api/dto.py`. The services apply the redaction policy (hidden data, disguised techniques) while building them, and the API layer may not be what decides that. `import-linter` was replaced by an AST test. TypeScript is pinned to 5.9: typescript-eslint does not support 7.x yet, and openapi-typescript needs 5.x. npm `overrides` pin patched `dompurify` (pulled in by Monaco) and `katex` (pulled in by remark-math/rehype-katex), so `npm audit` reports 0 vulnerabilities.

*(changed in M5)* `make api-types` gets the schema from `main.openapi_schema()`, which builds the app on a temporary data dir. It used to call `create_app()` with the default config, which opened and migrated `var/cpdrill.db`.

**`make dev`** runs uvicorn `--reload` on 127.0.0.1:8000 and Vite on 127.0.0.1:5173 (which proxies `/api`). **`make run`** builds the frontend and runs uvicorn serving `frontend/dist`. Both bind only to `127.0.0.1`. **`make api-types`** regenerates `frontend/src/api/schema.d.ts` from FastAPI's OpenAPI schema, and `make check` runs it before the frontend typecheck, so drift between backend and frontend fails the check.

---

## 4. Exercise schema (final)

Folder name = `id`; parent folder = `track`. If the YAML repeats them they must match. Every field except `title` and `technique` has a default.

```yaml
id: dsu-online-connectivity        # default: folder name
title: Online connectivity queries # required
track: algorithms                  # default: parent folder; basics | stl | algorithms
kind: stdio                        # stdio | function            default stdio
difficulty: 2                      # 1–5                         default 2
tags: [dsu, graphs]                # default []
technique: Disjoint Set Union      # required (shown on debrief, used for stats)
reveal_technique: true             # default true
target_minutes: 15                 # default by track: basics 5, stl 10, algorithms 20
limits: { time_ms: 1000, memory_mb: 256 }   # defaults 1000 / 256 (memory advisory)
checker: exact                     # exact | tokens | float:<eps> | custom    default tokens
srs: true                          # default: true for stl/algorithms, false for basics
function:                          # required iff kind: function
  signature: "long long range_sum(const vector<long long>& pre, int l, int r)"
reasoning:                         # default: no gate
  require_before_coding: true      # default false
  questions:
    - prompt: "Amortized cost per operation with both optimizations?"
      choices: ["O(log n)", "O(α(n))", "O(√n)", "O(1) worst case"]
      answer: 1                    # 0-based
      explain: "Path compression + union by size gives inverse-Ackermann amortized."
    - prompt: "In one or two sentences: what is your plan?"
      free_text: true
hints: ["…", "…"]                  # default []
library: { name: DSU, section: data-structures }   # optional
tests:
  generate:                        # used by `cpdrill build-tests`; optional
    - { args: [small], count: 15 } # gen.py <seed> small
    - { args: [max],   count: 4 }
stress:                            # optional; requires gen.py + brute.cpp
  generator: gen.py                # default gen.py
  brute: brute.cpp                 # default brute.cpp
  gen_args: [small]                # default []
  iterations: 300                  # default 300
```

Validation inside the schema (Pydantic validators): every question has exactly one of `choices`+`answer` or `free_text`, and `answer` is in range. `checker: custom` ⇒ `checker.py` exists. `kind: function` ⇒ `function`, `harness.cpp` and `starter.cpp` exist (without a starter the signature could not match the harness). `stress` ⇒ both files exist. `reveal_technique: false` ⇒ the title contains neither the technique name nor any tag (catches accidental leaks).

**Tests folder:**
- `tests/sample/NN.in/.out`: hand-written and shown in the statement.
- `tests/hidden/`: hand-written edge cases `edge-*.in` (their `.out` is filled in by `build-tests`) plus generated `gen-*.in/.out`. `build-tests` deletes and regenerates only `gen-*`, with deterministic seeds (`seed = index`), so the hidden set is reproducible. `gen-*` files are gitignored (see §1.8).
- `tests/manifest.json` (committed) stores `inputs`, a sha256 over `gen.py`, `solution.cpp`, `harness.cpp` (function exercises), the `tests.generate` spec (which fixes the seeds) and the hand-written hidden inputs. It also stores a sha256 for every hidden `.in`/`.out` file.
  - `build-tests` skips an exercise when `inputs` matches and the files on disk match. When the inputs changed, it regenerates and rewrites the manifest. When only files are missing (fresh clone), it regenerates and **fails** if the result differs from the manifest. `--force` regenerates even when everything is up to date.
  - `validate` regenerates the whole hidden set into a temp dir and fails when the inputs are stale, the regenerated files differ from the manifest, or the files on disk differ from it. `validate --accept` installs the regenerated files and rewrites the manifest instead.
- With no argument, `cpdrill build-tests` and `cpdrill validate` process every exercise. An argument is either a path or `<track>/<id>`.
- `cpdrill new` scaffolds a working a+b example marked `CPDRILL-PLACEHOLDER`. `validate` fails until every marker has been removed, so a scaffold cannot be committed by accident.
- *(changed in M7)* **Known-wrong solutions** `wrong/*.cpp` (at least 2 per exercise, same form as `solution.cpp`): each starts with `// expect: V[|V…]` (V ∈ WA, TLE, RE) and contains one realistic bug (int overflow, off-by-one, missing optimisation → TLE, wrong STL semantics, missing degenerate case, UB). `validate` judges each on the **hidden tests only** and fails when one passes them all, does not compile, or gets a verdict it does not declare. Reason: "strong hidden tests" was a claim nothing checked; this makes it a property `make validate` enforces, and a passing wrong solution means a missing test. Samples are excluded because they may show a trap to define the semantics, while the hidden set must catch it on its own. `wrong/` is not part of the manifest inputs (it does not change the tests) and is never served by the API. The scaffold includes two example wrong solutions.
- *(changed in M7, part 2)* `cpdrill validate -v` prints, as `info` issues (they never fail an exercise), which hidden test rejects each wrong solution, so an accidental catch by an unrelated test is visible; authors must check it is the test designed for that bug. Reason: two designed tests (an MST chain, an overflow edge case) turned out not to work and the bugs were only caught by chance.
- *(changed in M7, part 2)* For `reveal_technique: false`, validate checks the statement, hints and gate questions (prompts, choices, explanations) as well as the title for whole-word mentions of the technique or a tag (hyphens also read as spaces). Synonyms are not caught.

**Function exercises:** `harness.cpp` starts with `#include <bits/stdc++.h>`, `using namespace std;`, `#include "user.cpp"`, so the user's file can contain just the function. The app renders `function.signature` above the statement, so statements refer to it rather than repeating it.

---

## 5. Domain model (DB)

- `attempts(id, exercise_id, mode practice|review|drill, drill_id?, started_at, unlocked_at?, ended_at?, outcome ac|gave_up|timeout|null, hints_used, failed_submits, first_submit_ac, choice_perm json, grade?)`
- `reasoning_answers(attempt_id, q_index, choice?, correct?, text?)` · `hint_unlocks(attempt_id, hint_index, at)`
- `submissions(id, attempt_id, kind run|submit|debug, code, compiler, flags, verdict, created_at)` · `test_results(submission_id, test_name, group, verdict, wall_ms, peak_rss)`
- `drafts(exercise_id, attempt_id, code, updated_at)`
- `srs_cards(exercise_id PK, ease, interval_days, reps, lapses, due)` · `srs_log(…)`
- `library_entries(id, section, name, UNIQUE(section,name))` · `library_versions(entry_id, version, code, exercise_id, created_at)`
- `custom_tests(id, exercise_id, input, expected, source stress|manual, seed?)`
- `ai_reviews(id, attempt_id, submission_id, mode socratic|full, model, response json, created_at)`
- `drills(id, filter json, count, minutes_each, started_at, ended_at)` · `drill_items(drill_id, pos, exercise_id, attempt_id)`

*(changed in M3)* Tables arrive with the milestone that uses them. `0001_attempts.sql` creates `attempts`, `reasoning_answers`, `hint_unlocks`, `submissions` and `drafts`. Hint counts and failed-submit counts are derived from `hint_unlocks` and `submissions` rather than stored on the attempt.

*(changed in M4)* `0002_srs_drills.sql` adds `srs_cards`, `srs_log`, `drills` and `drill_items`, and rebuilds `attempts` (SQLite cannot alter a CHECK) with `drill_id`, `deadline_at`, `elapsed_ms` and `grade`, and `timeout` as an outcome. Elapsed times of M3 attempts are backfilled; grades and cards are not, so an SRS exercise gets its card when its first attempt ends from M4 on. The migration runner switches foreign keys off while migrating (so the rebuild's `DROP TABLE` cascades nothing) and runs `PRAGMA foreign_key_check` before committing. A card exists only once an SRS exercise has finished an attempt; until then it is new and never due.

*(changed in M5)* `0004_library_custom_tests.sql` adds `library_entries`, `library_versions` and `custom_tests`. `library_versions` is keyed by `(entry_id, version)` and also records the `attempt_id` it was saved from. `custom_tests` gets `created_at`, and `seed` is set exactly when `source = 'stress'`.

*(changed in M6)* `0005_ai_reviews.sql` adds `ai_reviews` as planned. `model` is the model that answered, which is a fallback model when the configured one declined; `response` is the review JSON in its mode's schema.

*(changed after M4)* `0003_blank_rewrite.sql` adds `attempts.blank_rewrite`: review rules are a property of the attempt, set when it opens on a due SRS exercise, whatever its mode. Existing `review` attempts get it set.

**Attempt lifecycle:** an attempt is created when you open an exercise and none is active. It is *unlocked* when the gate is passed (or immediately when there is no gate), and that starts the timer. It ends on AC (`outcome=ac`) or give-up (`gave_up`), or for drill attempts at their deadline (`timeout`). For SRS exercises, ending the attempt derives the grade and updates the card in the same DB transaction. *(changed in M3)* *(M4)* Every ended attempt stores its grade; only `srs: true` exercises update a card, and any mode can (practice, review, drill). *(changed after M4)* A card that is **not due** when the attempt ends may only move earlier: **again** reschedules it as usual; **hard** reschedules it (ease −0.15, new interval) but keeps the current due date if the new one would be later; **good** and **easy** leave it unchanged (the attempt keeps its grade, and no `srs_log` row is written). Since every success adds at least a day to the interval, hard on a card that is not due in practice always keeps its due date. A due card, or an exercise without a card yet, is scheduled from any grade. The elapsed time for the "within target" rule always runs from **Start coding** to the end, in drills too, where the countdown itself starts earlier. Deadlines are applied lazily whenever the attempt or its drill is read, so a closed tab cannot stretch one; the attempt ends at the deadline, not when it is noticed. A Submit that started before the deadline still counts if it finishes after it.
- **Reopening an exercise** shows its latest attempt, even a finished one. A new attempt starts only on the first visit or when you click **Practice again**, so opening a solved exercise to look at it does not re-lock the editor.
- **Exception for due reviews** *(added before M4, implemented in M4)*: when an exercise with `srs: true` is due (its card's due date is today or earlier) and its latest attempt is finished, opening it starts a new **review** attempt with blank-rewrite rules (see §6) instead of showing the finished one. An exercise that is not due keeps the behaviour above. An attempt that is already open is never discarded: it is shown, and it is graded when it ends. *(M4)* `GET /api/exercises/{id}/attempt` returns null in that case, and `POST …/attempts` picks the mode on the server (review when due, else practice), so the page's existing "no attempt → start one" path does it. **Practice again** on a due exercise is labelled **Start review**.
- **Unlocking:** the editor unlocks on an explicit **Start coding** (`POST /api/attempts/{id}/unlock`) after the last answer, so reading the final explanation is not timed.
- **Drafts** *(changed after M3)*: every editor change is mirrored at once to localStorage (`cpdrill:draft:<attempt>`, with a timestamp), and the server copy is saved after a 0.8 s pause in typing. A pending save is flushed with `fetch(…, {keepalive: true})` on `pagehide` and on unmount. On load, the newer of the server draft (`draft_saved_at`, millisecond precision) and the local copy wins; a restored local copy is then saved back to the server. Local copies older than 30 days are pruned at startup.
- **Judging:** Run, Submit and debug runs are `POST /api/attempts/{id}/run|submit|debug`. They are refused while the gate is locked, and every call is stored in `submissions`.

**Grading** (`core/grading.py`, pure; the first matching rule wins, checked from worst to best):
1. gave up / timeout → **again** (the debrief can only be opened after AC or give-up; before AC, "Debrief" *is* give up, with a confirmation)
2. ≥2 hints **or** ≥2 failed submits → **hard**
3. first submit AC **and** 0 hints **and** elapsed ≤ target → **easy**
4. otherwise (≤1 hint, or over time, or 1 failed submit) → **good**

Your spec does not say where exactly 1 failed submit with 0 hints goes. I put it under "good". "Failed submit" means a Submit with a non-AC verdict, CE included. Runs never count.

*(changed after M6)* A **Socratic AI review counts as one hint**, the same as unlocking one (`AttemptFacts.socratic_reviews`, added to `hints_used` in every rule above). Only stored Socratic reviews of the attempt count: asking again about the same submission returns the stored review and is not a second hint, a discarded reply (code found in it) is not stored and does not count, and full reviews come after the end and cannot.

**Run / Submit:** Run = sample + your custom tests (full data shown; *(M5)* custom tests are named by their id and shown as "Custom #id", and "Re-run with sanitizers" works on them too). Submit = sample + hidden. Hidden WA shows "failed hidden test #k (input: N lines, B bytes)". *(changed in M2)* A hidden WA also drops the checker message, because it quotes expected tokens. Submit runs the samples first and runs hidden tests (stopping at the first failure) only when every sample passes. RE shows the signal name (`SIGSEGV`, `SIGABRT`, `SIGFPE`…) and a "Re-run with sanitizers" button. That button runs the debug profile on the failing test only and shows the sanitizer stderr.

---

## 6. Feature notes

- **Reasoning gate:** the server stores the choice permutation per attempt (identity in practice, shuffled in review). MC answers are checked server-side, and `explain` is returned only after you commit an answer. MC correctness is logged and shown in stats but does not change the SRS grade (your grading rules don't mention it).
- **Disguised exercises:** until the exercise is solved or given up, the list and the page hide `technique` and `tags`, and tag filters skip it. The list's "disguised" filter still works.
- **Blank rewrite (every review attempt)** *(changed before M4; after M4 also every drill attempt on a due exercise)*: previous drafts and submissions are hidden, the library page and the "save to library" action are blocked while the review attempt is active, and the gate is shown again with shuffled choices. What the editor starts with depends on the exercise's **kind**, not its track:
  - **`stdio` exercises:** a completely empty editor.
  - **`function` exercises:** only the function signature with an empty body, e.g. `long long add(long long a, long long b) {` / `}`. No comments, no hints, no includes: the harness already provides `bits/stdc++.h` and `using namespace std`. The app generates this from `function.signature` in `exercise.yaml` rather than using `starter.cpp`, so nothing the starter file explains can leak into a review. Practice attempts still open `starter.cpp`.
- **Timer:** wall clock from unlock to AC, shown in the header. Elapsed times are stored on the attempt. *(M4)* Shown as `elapsed / target` in the editor toolbar; it also stops on give-up and timeout.
- **Drill:** filter by track and/or tags, plus a count and minutes per exercise. Exercises are ordered due first, then unsolved, then least recently practised, randomly within each group. The countdown hitting 0 ends the attempt with `timeout` and moves to the next exercise. You can also skip, which counts as give up. The summary shows solved count, times and the verdict sequence for each exercise.
  *(M4 details)* One drill runs at a time (`/drill` resumes it); **End drill** gives up the current exercise and leaves the rest unreached. Tags match if an exercise has any of them; a disguised exercise's tags only match once it is revealed. Exercises with an open attempt are not selected, so a drill never takes over work in progress; if one is opened between selection and its turn, the drill adopts it and gives it the deadline. Each exercise's countdown runs from when the drill reaches it, so it includes the reasoning gate. *(changed after M4)* A drill attempt on a due SRS exercise follows review rules (blank rewrite, shuffled choices; its mode stays `drill`); drill attempts on exercises that are not due follow practice rules (starter shown, choices in authored order). An attempt adopted by the drill keeps the rules it was opened with. The verdict sequence is the Submit verdicts in order.
- **Library:** "Save to library" appears on AC when `library` is set and adds a new version. The page lists entries grouped by section, with highlighting, a copy button and version history. Export (pure functions, unit-tested): one Markdown file and one LaTeX file (`article`, two-column landscape, `\small` + `listings` monospace, section → `\section`, entry → `\subsection`), downloaded from the page.
  *(M5 details)* `POST /api/attempts/{id}/library` saves the attempt's last accepted Submit code; it is refused unless the attempt ended with AC and the exercise has a `library` block. Saving code identical to the current version keeps that version (`created: false`), so clicking twice adds nothing. "Save to library" sits in the Accepted banner. While any blank-rewrite attempt is open (deadlines applied first), the library page, both exports and saving return **423** with the review's title; the page shows that message. `ExerciseDetail.library` is withheld while a disguised technique is, because an entry's name usually is the technique. Sections are titled from their id (`data-structures` → "Data structures") and sorted by title, entries by name; the export uses each entry's current version and is titled "cpdrill notebook (date)". Versions show their date and source exercise, with a side-by-side "compare with the previous version". Highlighting uses `monaco.editor.colorize` with `vs-dark`. LaTeX is meant for pdflatex: names are escaped, code is not; a `\end{lstlisting}` inside code is written as `\end {lstlisting}` so it cannot close the listing, and each non-ASCII character in code gets a `literate` mapping (è → `\`{e}`, otherwise its ASCII form or `?`). Markdown fences are longer than any backtick run in the code. No LaTeX toolchain is installed here, so the `.tex` output is checked by unit tests, not compiled.
- **Stress tab:** start/cancel, progress bar (`i / N`). On a mismatch it shows the seed, the input, brute vs your output with a diff, and an "Add as custom test" button.
  *(M5 details)* `POST /api/attempts/{id}/stress` (gate must be open; 409 without a `stress` block), `GET /api/stress/{job}`, `POST …/cancel`, `POST …/custom-test`. Job statuses: `building` (compiling both programs), `running`, then `passed`, `failed` (WA, TLE or RE), `cancelled` (stops after the current iteration), `ce` (your code; diagnostics are shown and jump to the line) or `error` (generator or brute force failed: not your code). Jobs live in memory and the last 20 are kept, so a restart forgets them. "Add as custom test" saves the full input and the brute force's output from the job on the server (the client only sees the 64 KB display copy); the same case is stored once. The tab is labelled **Stress** when the exercise has a `stress` block and **Custom tests** otherwise, and also lists your custom tests: expand to see their data, delete, or add one by hand (input + expected output; a missing final newline is added). Custom tests belong to the exercise, not the attempt, so they stay available in later attempts and reviews. The job id lives in the workspace, so switching tabs keeps the run.
- **AI review:** hidden when `ANTHROPIC_API_KEY` is unset. Model from config (default `claude-sonnet-5-5`). The prompt template is `core/prompts/review.md`, with mode-specific sections. The response is constrained to a JSON schema (sections: `summary`, `issues[{region, question|explanation, severity}]`, `complexity`, `edge_cases`, `idioms`, `speed_tips`) and parsed with Pydantic. In Socratic mode the schema has no code fields, and the server rejects responses that contain a fenced code block, so leaks are blocked structurally as well as by the prompt. Reviews are stored in `ai_reviews`. Before milestone 6 I'll check the current SDK structured-output API.
  *(M6 details)* **SDK:** `anthropic` 2.3.0; `client.beta.messages.parse(output_format=<Pydantic model>)` sends the mode's schema as the structured output format (`output_config.format`) and parses the reply. `config.toml` `[review]` sets `model`, `effort` (default `high`), `max_tokens` (16000) and `fallback`: when true (the default) the request carries `fallbacks: "default"` (beta `server-side-fallback-2026-07-01`), so a declined request is retried on another model by the API. A refusal, a cut-off or malformed reply, or an API error is a 502 with a readable message, and nothing is stored.
  **Mode** is picked by the server from the attempt, never by the client: **Socratic** while the attempt is open, **full** once it has ended. *(decision)* "Ended" includes give-up and timeout, not only AC: that is the point where the debrief and reference solution open anyway, so there is nothing left to protect, and the attempt can no longer be submitted.
  **What is reviewed:** the attempt's latest judged code (Run, Submit or sanitizer re-run, with its verdict); for a solved attempt, the accepted Submit. Before the first Run there is nothing to review (409). The editor's unsaved content is never sent. Each submission is reviewed once per mode: asking again returns the stored review without a new call, and the UI says to run again for a new one.
  **Prompt:** `core/prompts/review.md`, read again for every review, has the sections `@system`, `@socratic`, `@full`, `@exercise` and `@reference`. The system prompt is `@system` + the mode's section; the user message is `@exercise` (title, statement with up to 3 samples, whole program or function signature, limits, last verdict, the code with line numbers), plus `@reference` (technique, reference solution, debrief) in full mode only. A placeholder outside its own section is an error, so editing the template cannot put the reference into a Socratic prompt. The Socratic prompt therefore contains neither the technique, the tags, the solution nor the debrief, also for disguised exercises.
  **Schema:** `summary`, `issues[{region: {start_line, end_line}, severity: high|medium|low, …}]`, `complexity` (text), `edge_cases`, `idioms`, `speed_tips` (lists). Socratic issues carry a `question`; full issues an `explanation` and a `fix` (replacement code, may be empty). The Socratic schema has no `explanation` or `fix` field, and the server rejects a Socratic reply with a ``` or ~~~ fence anywhere in it (502, not stored). Regions are clamped to the reviewed code.
  *(changed after M6)* The first live test showed the Socratic review was too generous: on a CE it already raised complexity, overflow and edge cases. A **Socratic review now has only `summary` (one sentence leading into the questions) and at most two `issues`**, the most important problems with the current code, most important first: compile errors if it does not compile, otherwise what makes the last verdict fail (wrong output, crash, time limit). `complexity`, `edge_cases`, `idioms` and `speed_tips` exist only in the full schema and prompt. Structured outputs cannot bound a list, so extra issues are dropped by `SocraticReview`'s validator. Socratic reviews stored before the change still load, without those sections; `ReviewView.complexity` is null and the lists are empty for a Socratic review. The live test also confirmed the real call, the `fallbacks: "default"` option and that no code leaked.
  **Availability:** the reviewer is built at startup only when `ANTHROPIC_API_KEY` is set. `GET /api/review/status` → `{enabled, model}`; `GET`/`POST /api/attempts/{id}/reviews` (newest first; POST is 503 while disabled). The **AI review** tab is hidden while disabled.
  **UI:** one button ("Ask for hints on my code" while open, "Full review" after), then a card per review: mode, judged verdict, time and model; summary; issues by severity, each with its lines cut from the stored submission (our copy of the user's code, not model output), the question or explanation, and a suggested fix in full mode; in full reviews, complexity, edge cases, idioms and speed tips. A region link jumps to the line while the editor still holds the reviewed code. The Socratic button's note says it counts as a hint.
  *(changed after M6)* A Socratic review counts as one hint for grading (§5); M6 had it not affect the grade.
  **Tests never call the API:** API tests pass a fake `Reviewer` to `make_client(…, reviewer=…)`; `AnthropicReviewer` is tested through the real SDK with an `httpx2.MockTransport` (request shape, both schemas, refusal, truncation, API errors). `tests/conftest.py` removes `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN` and `ANTHROPIC_PROFILE` and points `ANTHROPIC_BASE_URL` at a closed local port for the whole session.
- **Dashboard / stats:** due today, upcoming (next 7 days), per-track and per-tag progress, streak (consecutive local days with at least one AC), median solve time per technique (all AC attempts). List filters: track, tag, difficulty, status (new / attempted / solved / due), disguised.
  *(M4 details)* The dashboard is the home page (`/`); the list moved to `/exercises`. A day without an AC yet does not break the streak until it is over. Per-tag progress counts a disguised exercise under its tags only once it is revealed. The dashboard also shows the share of multiple-choice reasoning answers that were right.

---

## 7. Milestones

Each milestone ends with `make validate`, `make test`, `make lint` and `make typecheck` green, followed by a commit.

1. **Core engine.** `git init`, uv project, config, schema, loader, C++ language (detection, sanitizer probe, shim, stack flag), diagnostics parser, runner, checkers, judge, binary cache, Python stub, CLI `new`/`build-tests`/`validate`, layering test, pytest suite, 3 seed exercises (basics: prefix sums [function], stl: multiset erase-one, algorithms: DSU).
2. **UI skeleton.** Vite app, OpenAPI type generation, exercise list, exercise page (statement with KaTeX, Monaco), Run/Submit + shortcuts, Results tab with diff, hidden-test summary, RE signal, CE markers, debug re-run.
3. **Reasoned flow.** DB + migrations, attempts, reasoning gate, hints, give up, debrief (side-by-side diff with the reference), draft autosave.
4. **SRS + blank rewrite + timer + drill + dashboard.** This includes the due-review rule from §5: opening a due `srs: true` exercise starts a new blank-rewrite review attempt instead of showing the latest finished one.
5. **Template library + export, stress testing + custom tests.**
6. **AI review.**
7. **The other 25 seed exercises** (6 basics, 10 stl, 12 algorithms in total), `AUTHORING.md`, `.claude/skills/new-exercise/SKILL.md`, `CLAUDE.md`.
   - *Part 1 (done):* AUTHORING.md, the skill, the `wrong/` check (§4), wrong solutions for the three M1 seeds, and the remaining basics and stl exercises:
     basics `python-range` (function; step and exclusive bound), `fast-io-running-totals` (10⁶ numbers in, 10⁶ lines out, 400 ms), `read-until-eof` (getline loop, empty lines count), `grid-neighbours` (function; 4/8 neighbours with offset arrays), `letter-frequency` (function; `c - 'a'` counts, multi-digit counts);
     stl `sort-multi-key`, `lower-bound-counting`, `coordinate-compression`, `min-heap-pairs`, `frequency-map`, `next-permutation`, `bitmask-subsets`, `numeric-gcd-lcm`, `tuple-sorting`. Each has 3–4 wrong solutions, all rejected by hidden tests alone.
   - *Part 2 (done):* the 11 remaining algorithms exercises, written with the skill, each with 4–5 wrong solutions caught by the test designed for them (`validate -v`):
     `bfs-grid-walls`, `dfs-components`, `dijkstra-roads` (library), `kruskal-mst` (disguised, library), `topological-sort-kahn` (library), `binary-search-answer` (disguised), `fenwick-tree` (library), `segment-tree-min` (library), `sieve-modpow` (library), `two-pointers-window` (disguised), `lis-nlogn` (disguised, library). BFS grid and iterative DFS get no library entry (too short to be worth a notebook page); binary search on the answer and two pointers are patterns, not templates.
   - *(found in M7, part 2)* Gaps fixed in AUTHORING.md and the skill: hints of a disguised exercise describe the method's steps instead of naming it (the guide said the last hint names it); an overflow test must make the wrapped value change the answer; a "wrong" solution that turns out correct is replaced, not kept (shrinking a longest-window once per step is a valid variant); and the two validate additions above.
   - *(found in M7)* The fast-I/O exercise cannot reach the 10× TLE margin the guide asks for: synchronised streams need ~1.5 s CPU against ~70 ms unsynchronised (scanf/printf ~130 ms), so the limit is 400 ms (≈ 4× margin). Its generated tests are ~70 MB on disk (gitignored). Undefined behaviour in a wrong solution can also loop: `erase(end())` on a multiset hangs on the corrupted tree, so that file declares `WA|RE|TLE`.

Every algorithms exercise ships with `gen.py` + `brute.cpp` and hidden tests that include max-size and overflow cases. Planned disguised exercises (4 of 12): two-pointers, binary search on the answer, Kruskal, LIS.

---

## 8. Known limitations (documented, not hidden)

- Memory limit is advisory on macOS (see §2).
- Time is wall-clock on a laptop. Judges are usually slower, so aim for a margin.
- The clang fallback cannot provide `__gnu_pbds`.
- Restrictions in blank rewrite and the disguise are enforced by the local server, which is honour-system protection, not security.
- *(M6)* The Socratic review blocks code structurally only as fenced blocks and missing schema fields. A short inline expression inside a question (for example `sum = 0`) is held back by the prompt alone.
- *(fixed after M6)* Leaving a tab with a diff (Results, Debrief, library compare) logged Monaco's "TextModel got disposed before DiffEditorWidget model got reset": `@monaco-editor/react` disposes a diff editor's models before the editor. Every diff now goes through `SafeDiffEditor`, which keeps the wrapper away from the models, disposes the editor first and then its models (a second dispose of the editor by the wrapper is a no-op).
- *(found in M5, fixed after M5)* The first launch of a freshly compiled binary takes from ~300 ms to several seconds on macOS (the system checks new executables). In the M5 UI check, the first Submit of new code got TLE on sample 1 at 0 ms CPU, killed by the wall-clock guard. Fresh builds are now warmed up during the build (see §2, binary cache).
