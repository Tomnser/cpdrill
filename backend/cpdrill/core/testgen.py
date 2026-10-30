"""`cpdrill build-tests`: regenerate `tests/hidden/gen-*` and compute every hidden `.out`.

Generated inputs use seeds 1, 2, 3, … in the order of `tests.generate`, so the hidden set is
reproducible. Hand-written hidden inputs (any name not starting with `gen-`) are kept; their
outputs are recomputed from the reference solution like the generated ones.
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

from cpdrill.core.exercise import Exercise, Role
from cpdrill.core.judge import build_program, execute, time_limit_ms
from cpdrill.core.languages.base import BuildProfile, Language
from cpdrill.core.loader import GENERATOR_FOR_TESTS
from cpdrill.core.stress import StressError, generate_input
from cpdrill.core.tests_io import GENERATED_PREFIX, TestGroup, group_dir, input_files


class TestGenError(Exception):
    __test__ = False


@dataclass(frozen=True)
class BuildTestsReport:
    generated: int
    outputs: int


def build_tests(exercise: Exercise, reference: Language) -> BuildTestsReport:
    hidden = group_dir(exercise, TestGroup.HIDDEN)
    hidden.mkdir(parents=True, exist_ok=True)
    for stale in hidden.glob(f"{GENERATED_PREFIX}*"):
        stale.unlink()

    seed = 0
    for spec in exercise.spec.tests.generate:
        for _ in range(spec.count):
            seed += 1
            try:
                data = generate_input(exercise, GENERATOR_FOR_TESTS, seed, spec.args)
            except StressError as exc:
                raise TestGenError(str(exc)) from exc
            (hidden / f"{GENERATED_PREFIX}{seed:02d}.in").write_bytes(data)

    solution = exercise.source(Role.SOLUTION, reference.source_ext).read_text(encoding="utf-8")
    build = build_program(exercise, reference, solution, BuildProfile.RELEASE)
    if not build.ok:
        raise TestGenError(f"reference solution does not compile:\n{build.log}")
    time_ms = time_limit_ms(exercise, 1)
    inputs = input_files(hidden)
    with tempfile.TemporaryDirectory(prefix="cpdrill-buildtests-") as cwd:
        for in_path in inputs:
            result = execute(build, in_path.read_bytes(), time_ms=time_ms, cwd=Path(cwd))
            if not result.ok or result.cpu_ms > time_ms:
                reason = result.signal_name or f"exit {result.exit_code}, {result.cpu_ms} ms"
                raise TestGenError(f"reference solution failed on hidden/{in_path.name}: {reason}")
            in_path.with_suffix(".out").write_bytes(result.stdout)
    return BuildTestsReport(generated=seed, outputs=len(inputs))
