# Authoring exercises

An exercise is a folder of data under `exercises/<track>/<id>/`. No code refers to a specific
exercise: everything it does comes from these files. This guide is the reference for writing
one; `core/schema.py` is the source of truth for `exercise.yaml`, and PLAN.md §4 records why the
format is what it is.

## Workflow

```bash
./cpdrill new <track>/<id> --kind stdio        # or --kind function
# write every file (below), replacing the a+b example
./cpdrill build-tests <track>/<id>             # gen.py → hidden inputs, solution → all outputs
./cpdrill validate <track>/<id>                # must print "ok"
```

`make validate` checks every exercise, and `make check` includes it. A scaffold cannot be
committed by accident: `validate` fails while any file still contains `CPDRILL-PLACEHOLDER`.

Tracks: **basics** (input/output and language mechanics, target 5 min, no SRS by default),
**stl** (one standard-library tool, target 10 min), **algorithms** (scenario problems, target
20 min). The id is lowercase words joined by `-` and names the content (`lower-bound-counting`),
not the scenario.

## Files

| File | Required | What it is |
|---|---|---|
| `exercise.yaml` | yes | metadata, reasoning gate, hints, test generation, stress |
| `statement.md` | yes | the problem (Markdown + KaTeX `$…$`) |
| `debrief.md` | yes | shown after AC or give up: key idea, pitfalls, related |
| `solution.cpp` | yes | reference solution; it produces every expected output |
| `wrong/*.cpp` | yes (≥ 2) | **known-wrong solutions the tests must reject** (see below) |
| `tests/sample/NN.in/.out` | yes | hand-written, shown in the statement |
| `tests/hidden/edge-*.in` | yes | hand-written edge cases; `build-tests` writes the `.out` |
| `gen.py` | by convention | random generator for hidden tests and stress |
| `brute.cpp` | by convention | obviously correct slow solution, for stress |
| `harness.cpp`, `starter.cpp` | function only | the `main` around the user's function, and its stub |
| `checker.py` | `checker: custom` only | custom output checker |
| `tests/manifest.json` | generated, committed | pins every hidden file's hash |

The schema allows leaving out `gen.py` and `brute.cpp`, but every seed exercise has them: random tests
and stress testing are where weak hidden tests are found.

## exercise.yaml

Only `title` and `technique` are required. Commonly used fields:

```yaml
title: Open offers board             # what the user sees; for disguised ones, no technique/tag
kind: stdio                          # stdio | function
difficulty: 2                        # 1–5
tags: [multiset, ordered-containers] # lowercase, hyphenated; reuse existing tags
technique: std::multiset             # one name; used in stats and the debrief
reveal_technique: true               # false = disguised until solved or given up
target_minutes: 12                   # "easy" grade needs first-submit AC within this
limits: { time_ms: 1000 }            # CPU time; memory_mb is advisory on macOS
checker: tokens                      # exact | tokens | float:1e-6 | custom
srs: true                            # track default: basics false, stl/algorithms true
function:                            # kind: function only
  signature: "long long add(long long a, long long b)"
reasoning:
  require_before_coding: true        # the gate must be passed before the editor unlocks
  questions:
    - prompt: "…"
      choices: ["…", "…", "…"]
      answer: 1                      # 0-based
      explain: "…"                   # shown once the user commits an answer
    - prompt: "In one or two sentences: what is your plan?"
      free_text: true
hints: ["…", "…", "…"]
library: { name: DSU, section: data-structures }   # offer "Save to library" on AC
tests:
  generate:                          # gen.py <seed> <args...>; seeds are 1, 2, 3, … in order
    - { args: [small], count: 8 }
    - { args: [max], count: 3 }
stress:
  gen_args: [small]
  iterations: 300
```

## The statement

- Precise and complete: a reader with only the statement and the samples must be able to write
  an accepted solution. Define every term, the input format line by line, and the output format
  (including what to print in degenerate cases: empty, no answer, ties).
- Explicit constraints in a `## Constraints` list, with every bound that matters for types and
  complexity (`$1 \le n \le 2 \cdot 10^5$`, `$|a_i| \le 10^9$`). The bounds are a promise: the
  hidden tests must actually reach them.
- Sections: a short story or direct task, `## Input`, `## Output`, `## Constraints`, optionally
  `## Notes`. Function exercises do not repeat the signature (the app shows it above the
  statement); they say what the function must return and what the harness reads and prints.
- basics and stl statements may name the tool when practising it is the point. algorithms
  statements are scenarios; disguised ones must not hint at the technique.
- 1–2 small samples that a person can check by hand, with at least one non-trivial case. A
  sample may show a trap when that defines the semantics (an empty line counts, `stop` is
  excluded), but the hidden tests must catch every trap on their own.

## Tests

Hidden tests are what make an exercise worth doing. Every exercise needs:

1. **Edge cases** as `tests/hidden/edge-<what>.in`, named for what they test: minimum sizes
   (`n = 1`, empty result), boundaries (`l = r`, first/last element), duplicates, all-equal,
   negative values, the degenerate output from the statement.
2. **Max-size tests** at the constraint bounds, generated by `gen.py` (mode `max`), so a
   solution with the wrong complexity gets TLE. Check the reference's time in the `validate`
   output: it warns above 50% of the limit.
3. **Overflow traps**: whenever an intermediate value can exceed $2^{31}-1$, a test where it
   does (all values at the maximum, sums over the whole array, products of maxima).
4. **Adversarial structure** where a natural shortcut is wrong: sorted/reversed inputs, chains,
   many duplicates, the case a greedy or a naive orientation gets wrong.

`gen.py` takes the seed as `argv[1]` and a mode as `argv[2]`, uses only
`random.Random(seed)` (never `random.random()` at module level, the clock or `hash()`), and
prints one valid input. Document the modes in its docstring. Keep `small` tiny (sizes ≤ 10, small
value range) so stress finds minimal counterexamples. The generated files are gitignored; the
committed `tests/manifest.json` pins their hashes, and `validate` regenerates and compares them.
If you change the generator, the solution, the harness or an edge input, run `build-tests` again.

## Known-wrong solutions (`wrong/`)

Strong tests are proven, not assumed. Each exercise has a `wrong/` folder with **at least two**
plausible wrong solutions, one bug each, that a real contestant would write. `validate` judges
every one of them on the **hidden tests only** (samples do not count) and fails when one passes
them all, does not compile, or gets a different verdict than it declares.

Each file starts with the verdict it must get, then explains the bug:

```cpp
// expect: WA
// The prefix array is int: sums up to 2·10^14 overflow.
```

`// expect: WA|RE` allows either (use it for undefined behaviour such as an out-of-bounds read,
which may crash or print garbage). Allowed verdicts: `WA`, `TLE`, `RE`. The file has the same
form as `solution.cpp`: a whole program for stdio, only the function for function exercises.

Write a wrong solution for **every trap the exercise is about**, and then make the tests catch
it. Pick from the list below whatever applies; most exercises need three or four.

| Bug | Expected verdict | The test that catches it |
|---|---|---|
| `int` where `long long` is needed | `WA` | values at the bound so the intermediate result exceeds $2^{31}-1$ **and the wrapped value changes the answer** (a total that wraps negative under a `<= budget` check still passes) |
| off-by-one in a bound (`<` vs `<=`, `pre[l]` vs `pre[l-1]`, 0- vs 1-based) | `WA` (or `WA\|RE`) | a query touching the first/last element, `l = r` |
| missing optimisation (loop per query, $O(n^2)$, re-sorting) | `TLE` | max-size test, where the slow version needs ≥ 10× the limit |
| wrong tie-break / unstable order / wrong comparator key | `WA` | many equal keys |
| missing degenerate case (empty, `n = 1`, no answer) | `WA` or `RE` | the matching `edge-*` test |
| undefined behaviour (`erase(end())`, `*begin()` of empty, out of bounds) | `WA\|RE` (add `\|TLE` if it can loop) | the input that triggers it |
| wrong STL overload or semantics (`erase(x)` vs `erase(it)`, `upper_bound` for `lower_bound`) | `WA` | duplicates at the boundary |
| reading input wrong (stops early, ignores EOF, fixed count) | `WA` | the format variant the statement allows |

`./cpdrill validate -v` prints which hidden test rejects each wrong solution. Check that it is
the test meant for that bug: a bug caught by accident by an unrelated test is not covered,
because a contestant's slightly different version of it will pass.

A `TLE` wrong solution must be slow by a wide margin (target ≥ 10× the limit, at least 3×), or it
will pass on a fast day. If a wrong solution passes, add the hidden test that catches it — do not
delete the wrong solution, unless it turns out to be correct (prove it or stress it against
`brute.cpp`): then it is a valid variant for the debrief, and you need a different real bug.

## Function exercises

`harness.cpp` starts with `#include <bits/stdc++.h>`, `using namespace std;` and
`#include "user.cpp"`, reads the input, calls the function and prints the result. The user's file
(and `solution.cpp`, `brute.cpp`, `starter.cpp`, `wrong/*.cpp`) contains only the function and
any helpers. `starter.cpp` is the exact signature with a stub body that compiles (a `return` of
the right type, no comments that give anything away). Review attempts start from
`function.signature` instead, so the signature in `exercise.yaml` must match the harness.

## Reasoning gate, hints and debrief

- **Questions**: 1–3 multiple-choice questions on the decision that matters (complexity, the
  right overload, the type that holds the answer), each with an `explain` that teaches, plus the
  free-text plan question for stl/algorithms. Wrong choices should be plausible mistakes. basics
  exercises usually have no gate (`require_before_coding: false`) or one light question.
- **Hints**: three, from a nudge to almost the answer. The first asks a question, the last
  names the method precisely — except in a disguised exercise, where it describes the method's
  steps without its name or any tag (see below). No code blocks (`validate` rejects them).
- **Debrief**: `## Key idea` (the method and its complexity, a short snippet is fine),
  `## Pitfalls` (one bullet per trap, matching the `wrong/` solutions), `## Related` (variants,
  neighbouring tools).

## Disguised exercises

`reveal_technique: false` hides technique and tags until the exercise is solved or given up.
The title, statement, hints and gate questions (prompts, choices and explanations) must name
neither the technique nor any tag; `validate` checks all of them for whole words, reading a
tag's hyphens as spaces. It cannot catch synonyms, so reread them. A gate question asking which technique applies is
the point of a disguised exercise. Hints describe the steps ("sort the cables by cost and take
each one that joins two separate networks") instead of naming the method, because a hint is
shown while the technique is still hidden. Leave out of `tags` anything the last hint has to
say in words; the debrief may name everything.

## Library entries

Set `library` when the accepted code is a reusable template (DSU, Fenwick tree, Dijkstra,
modular power). `section` is a lowercase id (`data-structures`, `graphs`, `number-theory`,
`strings`, `techniques`); `name` is how the entry appears in the notebook.

## Checklist

- [ ] Statement: precise, input/output/constraints, degenerate cases specified, samples by hand.
- [ ] `solution.cpp`: clean, idiomatic, compiles without warnings, well under the time limit.
- [ ] `brute.cpp`: independent and obviously correct; agrees with the solution under stress.
- [ ] `gen.py`: `small` (stress), `max` (bounds), plus adversarial modes; seeded only.
- [ ] `edge-*` tests for every boundary; overflow and max-size tests where they apply.
- [ ] `wrong/`: ≥ 2 files, one per trap, each rejected with its declared verdict.
- [ ] Gate questions, three hints, debrief whose pitfalls match `wrong/`.
- [ ] `./cpdrill build-tests` then `./cpdrill validate` print ok; commit `tests/manifest.json`.
