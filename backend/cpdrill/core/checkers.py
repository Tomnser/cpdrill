"""Output checkers: exact | tokens | float:<eps> | custom (`checker.py` in the exercise folder).

A custom checker is invoked as `python checker.py <input> <expected> <actual>` and must exit
0 (accepted) or 1 (wrong answer), optionally printing a one-line message. Any other outcome is
a broken checker and raises CheckerError rather than blaming the submission.
"""

from __future__ import annotations

import math
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path

from cpdrill.core.exercise import CHECKER
from cpdrill.core.runner import run_process
from cpdrill.core.schema import CheckerKind, CheckerSpec

CUSTOM_CHECKER_KILL_AFTER_MS = 10_000
_SHOWN = 60


class CheckerError(Exception):
    pass


@dataclass(frozen=True)
class CheckResult:
    ok: bool
    message: str = ""


def check(
    spec: CheckerSpec, *, input: bytes, expected: bytes, actual: bytes, exercise_dir: Path
) -> CheckResult:
    match spec.kind:
        case CheckerKind.EXACT:
            return _exact(expected, actual)
        case CheckerKind.TOKENS:
            return _tokens(expected.split(), actual.split(), _same_token)
        case CheckerKind.FLOAT:
            eps = spec.eps if spec.eps is not None else 0.0
            return _tokens(expected.split(), actual.split(), lambda e, a: _close(e, a, eps))
        case CheckerKind.CUSTOM:
            return _custom(exercise_dir / CHECKER, input, expected, actual)


def _exact(expected: bytes, actual: bytes) -> CheckResult:
    """Byte equality, ignoring trailing whitespace on each line and trailing blank lines."""
    exp_lines, act_lines = _lines(expected), _lines(actual)
    for number, (e, a) in enumerate(zip_longest(exp_lines, act_lines), start=1):
        if e != a:
            return CheckResult(False, f"line {number}: expected {_show(e)}, got {_show(a)}")
    return CheckResult(True)


def _lines(data: bytes) -> list[bytes]:
    lines = [line.rstrip() for line in data.split(b"\n")]
    while lines and not lines[-1]:
        lines.pop()
    return lines


def _tokens(
    expected: list[bytes], actual: list[bytes], same: Callable[[bytes, bytes], bool]
) -> CheckResult:
    for number, (e, a) in enumerate(zip(expected, actual, strict=False), start=1):
        if not same(e, a):
            return CheckResult(False, f"token {number}: expected {_show(e)}, got {_show(a)}")
    if len(expected) != len(actual):
        return CheckResult(False, f"expected {len(expected)} tokens, got {len(actual)}")
    return CheckResult(True)


def _same_token(expected: bytes, actual: bytes) -> bool:
    return expected == actual


def _close(expected: bytes, actual: bytes, eps: float) -> bool:
    """Numeric tokens match within absolute *or* relative error `eps`; others must be equal."""
    if expected == actual:
        return True
    try:
        e, a = float(expected), float(actual)
    except ValueError:
        return False
    if not (math.isfinite(e) and math.isfinite(a)):
        return False
    diff = abs(e - a)
    return diff <= eps or diff <= eps * abs(e)


def _custom(checker: Path, input: bytes, expected: bytes, actual: bytes) -> CheckResult:
    with tempfile.TemporaryDirectory(prefix="cpdrill-check-") as tmp:
        paths = []
        for name, data in (("input", input), ("expected", expected), ("actual", actual)):
            path = Path(tmp) / name
            path.write_bytes(data)
            paths.append(str(path))
        result = run_process(
            [sys.executable, str(checker), *paths],
            b"",
            kill_after_ms=CUSTOM_CHECKER_KILL_AFTER_MS,
            cwd=checker.parent,
        )
    message = result.stdout.decode("utf-8", errors="replace").strip()
    if result.exit_code in (0, 1) and not result.killed_by_timeout:
        return CheckResult(result.exit_code == 0, message)
    detail = result.stderr.decode("utf-8", errors="replace").strip()[-500:]
    raise CheckerError(
        f"checker.py failed (exit {result.exit_code}, {result.signal_name}): {detail}"
    )


def _show(token: bytes | None) -> str:
    if token is None:
        return "<end of output>"
    text = token.decode("utf-8", errors="replace")
    return repr(text if len(text) <= _SHOWN else text[:_SHOWN] + "…")
