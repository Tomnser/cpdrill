---
name: new-exercise
description: Create one or more validated cpdrill exercises (exercises/<track>/<id>/) — statement, reference solution, generator, brute force, edge and max-size tests, and known-wrong solutions the tests must reject. Use when asked to add, write or seed exercises ("add 5 exercises on segment trees", "write the stl seed exercises").
---

# New cpdrill exercise

You are adding exercises to cpdrill. An exercise is done only when `./cpdrill validate
<track>/<id>` prints `ok`. Read [AUTHORING.md](../../../AUTHORING.md) once per session before
the first exercise: it is the format reference and the quality bar. Look at one existing exercise
of the same track and kind (`exercises/<track>/*/`) and match its style.

## Non-negotiable: known-wrong solutions

Every exercise ships a `wrong/` folder with **at least two** known-wrong solutions, one bug each,
and the **hidden** tests must reject every one of them with the verdict it declares (samples do
not count). `validate` enforces this. Each file starts with `// expect: WA` (or `TLE`, `RE`, or
alternatives like `WA|RE`) and a comment naming the bug, and has the same form as
`solution.cpp`.

Decide the wrong solutions **before** writing the tests: list the traps of the exercise, write
one wrong solution per trap, then design the tests that catch them. Consider each of these and
include every one that applies:

- **int overflow** (`int` instead of `long long` anywhere an intermediate can exceed 2^31−1) →
  `WA`, caught by values at the bound. The wrapped value must change the answer: a total that
  wraps negative under a `<= budget` check still passes, so make the bound bind.
- **off-by-one** (`<` vs `<=`, 0- vs 1-based, `pre[l]` vs `pre[l-1]`, missing last element) →
  `WA` (or `WA|RE`), caught by queries touching the first/last element and `l = r`.
- **missing optimisation** (loop per query, O(n²), re-sorting, linear search) → `TLE`, caught
  by a max-size test where it is ≥ 10× too slow (never less than 3×).
- **missing degenerate case** (empty input/result, `n = 1`, no answer) → `WA`/`RE`, caught by an
  `edge-*` test.
- **wrong tie-break or comparator key** → `WA`, caught by many equal keys.
- **wrong STL semantics** (`erase(x)` vs `erase(it)`, `upper_bound` vs `lower_bound`, `unique`
  without `erase`, `accumulate` with an `int` init) → `WA`.
- **undefined behaviour** (`erase(end())`, `*begin()` of an empty container) → `WA|RE`
  (`WA|RE|TLE` when a corrupted structure can loop).
- **input handling** (fixed count instead of EOF, stops at a blank line) → `WA`.

Never weaken or delete a wrong solution to make validation pass: when one is accepted, the tests
are too weak, so add the test that catches it. The one exception is a "bug" that turns out to be
correct (prove it, or stress it against `brute.cpp` with many seeds): then it is a valid
variant, so replace it with a real bug and mention the variant in the debrief. Example: in a
longest-window problem, shrinking the window once per step (`if` instead of `while`) is correct.

## Steps for each exercise

1. **Pick** track, kind and an id naming the content. basics: mostly `kind: function`,
   `require_before_coding: false`, `srs` default (false). stl/algorithms: `kind: stdio` unless
   the point is a single function, a gate with 1–3 choice questions plus the free-text plan.
2. **Scaffold**: `./cpdrill new <track>/<id> --kind stdio|function`. Replace every file's
   example content and remove every `CPDRILL-PLACEHOLDER` line (including the example in
   `wrong/`).
3. **Statement** (`statement.md`): precise input/output, explicit `## Constraints`, the output
   for degenerate cases, 1–2 samples checkable by hand without the traps in them. Function
   exercises describe the return value and what the harness reads/prints, not the signature.
4. **Reference** `solution.cpp`: idiomatic, warning-free under `-Wall -Wextra -Wshadow`, fast
   I/O for large inputs, comfortably under the limit (validate warns above 50%).
   **Brute** `brute.cpp`: the simplest obviously correct method, written independently.
5. **Wrong solutions** in `wrong/`, as above.
6. **Tests**: `tests/sample/01.in/.out` (`.out` by hand, then check it against the solution);
   `tests/hidden/edge-<what>.in` for each boundary; `gen.py <seed> <mode>` with `small` (sizes
   ≤ 10, for stress), `max` (every bound reached) and an adversarial mode per trap (all values
   maximal for overflow, sorted/chain/duplicates for structure). Use only
   `random.Random(int(sys.argv[1]))` and no set/dict iteration order of strings (it changes
   between runs; `validate` regenerates in a new process and catches it). List the modes in
   `tests.generate`: two or three `max` tests are enough; inputs above ~5 MB only when the
   exercise is about I/O speed.
7. **Metadata**: hints (three, question → method, no code), reasoning questions with teaching
   `explain`s, `debrief.md` (`## Key idea`, `## Pitfalls` matching `wrong/`, `## Related`),
   `library` when the code is a reusable template, `stress: {gen_args: [small]}`.
8. **Build and validate**: `./cpdrill build-tests <track>/<id>` then
   `./cpdrill validate -v <track>/<id>`. Fix every error; treat warnings (slow reference,
   compiler warnings) as errors too. Read the reference's CPU time on the max tests.
   `-v` prints which hidden test rejects each wrong solution: it must be the test you designed
   for that bug. A bug caught only by an unrelated test (the TLE solution dying on a random max
   test instead of the adversarial one) means the intended test does not work — fix it, the
   way it would fail for a contestant's slightly different version of the bug.
9. Check the statement's sample outputs and constraints once more against the solution and
   `gen.py`: the hidden tests must actually reach the stated bounds.

## When writing several exercises

Do them one at a time through step 8 — do not scaffold ten and validate at the end. Keep tags
consistent with existing exercises (`grep -h '^tags' exercises/*/*/exercise.yaml`). Finish with
`make validate` over everything, then `make check` before committing (commit
`tests/manifest.json`; `tests/hidden/gen-*` is gitignored).

## Disguised exercises

`reveal_technique: false`: the title, statement, hints and gate must not name the technique or
any tag (validate checks all four, matching whole words and tags with hyphens as spaces; it
cannot catch synonyms such as "union-find" for a `dsu` tag, so reread them). Ask which approach applies in the gate instead, with
plausible alternatives as choices described by what they do. The last hint describes the
method's steps without its name, so it overrides the "last hint names the method" rule; the
debrief may name everything.
