# cpdrill

A local app for deliberate C++ practice for SWERC/ICPC. The design is in [PLAN.md](PLAN.md).

## Setup

Requirements: macOS, Homebrew GCC (`brew install gcc`), `uv` (`brew install uv`), Node 20+.

```bash
make setup        # install Python deps, create config.toml, build generated hidden tests
make check        # lint + mypy --strict + pytest + validate every exercise
```

## Authoring exercises

```bash
./cpdrill new algorithms/my-exercise --kind stdio    # or --kind function
./cpdrill build-tests algorithms/my-exercise          # gen.py → hidden inputs, solution → outputs
./cpdrill validate algorithms/my-exercise             # must pass before committing
```

`make validate` checks every exercise. Generated hidden tests (`tests/hidden/gen-*`) are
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
