from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

from cpdrill.core import runner
from cpdrill.core.runner import run_process


def py(code: str, stdin: bytes = b"", kill_after_ms: int = 5000) -> runner.RunResult:
    return run_process(
        [sys.executable, "-c", code], stdin, kill_after_ms=kill_after_ms, cwd=Path.cwd()
    )


def test_echo_and_accounting() -> None:
    result = py("import sys; sys.stdout.write(sys.stdin.read().upper())", b"hello")
    assert result.ok
    assert result.stdout == b"hello".upper()
    assert (result.exit_code, result.signal) == (0, None)
    assert result.wall_ms > 0
    assert result.peak_rss_bytes > 1024 * 1024


def test_runs_in_the_given_directory(tmp_path: Path) -> None:
    result = run_process(
        [sys.executable, "-c", "import os; print(os.getcwd())"],
        b"",
        kill_after_ms=5000,
        cwd=tmp_path,
    )
    assert Path(result.stdout.decode().strip()).resolve() == tmp_path.resolve()


def test_exit_code_and_stderr() -> None:
    result = py("import sys; sys.stderr.write('boom'); sys.exit(3)")
    assert not result.ok
    assert (result.exit_code, result.signal, result.stderr) == (3, None, b"boom")


def test_signal_is_reported_by_name() -> None:
    result = py("import os, signal; os.kill(os.getpid(), signal.SIGSEGV)")
    assert result.exit_code is None
    assert result.signal_name == "SIGSEGV"


def test_timeout_kills_the_process() -> None:
    start = time.monotonic()
    result = py("import time; time.sleep(30)", kill_after_ms=300)
    assert result.killed_by_timeout
    assert result.signal_name == "SIGKILL"
    assert time.monotonic() - start < 5


def test_children_are_killed_with_the_group() -> None:
    """A grandchild holding stdout open must not keep the runner waiting."""
    code = (
        "import subprocess, sys; "
        "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)']); "
        "print('parent done')"
    )
    start = time.monotonic()
    result = py(code)
    assert result.stdout == b"parent done\n"
    assert not result.killed_by_timeout
    assert time.monotonic() - start < 5


def test_cpu_time_is_measured() -> None:
    result = py(
        "import time\nend = time.process_time() + 0.3\nwhile time.process_time() < end: pass"
    )
    assert result.cpu_ms >= 250


def test_peak_memory_is_measured() -> None:
    result = py("b = bytearray(200 * 1024 * 1024); b[::4096] = b'x' * len(b[::4096])")
    assert result.peak_rss_bytes > 150 * 1024 * 1024


def test_output_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "STDOUT_LIMIT_BYTES", 1000)
    result = py("import sys\nwhile True: sys.stdout.write('x' * 4096)")
    assert result.output_limit_exceeded
    assert len(result.stdout) == 1000
    assert not result.killed_by_timeout
