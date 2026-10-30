"""Runs one process with a wall-clock kill switch and per-process resource accounting.

The child gets its own session (process group), so a timeout kills everything it spawned.
CPU time and peak RSS come from `wait4`. Memory is *measured, not limited*: macOS does not
enforce RLIMIT_AS, so callers may only report an advisory warning.
"""

from __future__ import annotations

import contextlib
import os
import resource
import signal
import subprocess
import tempfile
import threading
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import IO

STDOUT_LIMIT_BYTES = 64 * 1024 * 1024
STDERR_LIMIT_BYTES = 1024 * 1024


@dataclass(frozen=True)
class RunResult:
    stdout: bytes
    stderr: bytes
    exit_code: int | None
    """Exit status when the process exited normally; None when it died from a signal."""
    signal: int | None
    wall_ms: int
    cpu_ms: int
    peak_rss_bytes: int
    killed_by_timeout: bool
    output_limit_exceeded: bool

    @property
    def ok(self) -> bool:
        return self.exit_code == 0 and not self.killed_by_timeout

    @property
    def signal_name(self) -> str | None:
        if self.signal is None:
            return None
        try:
            return signal.Signals(self.signal).name
        except ValueError:
            return f"signal {self.signal}"


def run_process(
    cmd: Sequence[str],
    stdin: bytes,
    *,
    kill_after_ms: int,
    cwd: Path,
    extra_env: Mapping[str, str] | None = None,
) -> RunResult:
    env = {**os.environ, **(extra_env or {})}
    with tempfile.TemporaryFile() as stdin_file:
        stdin_file.write(stdin)
        stdin_file.seek(0)
        start = time.monotonic()
        proc = subprocess.Popen(
            list(cmd),
            stdin=stdin_file,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=cwd,
            env=env,
            start_new_session=True,
        )
    assert proc.stdout is not None and proc.stderr is not None
    kill_group = _GroupKiller(proc.pid)
    out = _Capture(proc.stdout, STDOUT_LIMIT_BYTES, on_overflow=kill_group)
    err = _Capture(proc.stderr, STDERR_LIMIT_BYTES, on_overflow=None)
    waiter = _Waiter(proc.pid, start)

    waiter.join(kill_after_ms / 1000)
    killed_by_timeout = waiter.is_alive()
    if killed_by_timeout:
        kill_group()
        waiter.join()
    kill_group()  # leftover children would otherwise keep our pipes open
    out.join()
    err.join()

    status, rusage, end = waiter.result()
    # We reaped the child ourselves; tell Popen so it never tries to.
    proc.returncode = os.waitstatus_to_exitcode(status)
    return RunResult(
        stdout=out.data(),
        stderr=err.data(),
        exit_code=os.WEXITSTATUS(status) if os.WIFEXITED(status) else None,
        signal=os.WTERMSIG(status) if os.WIFSIGNALED(status) else None,
        wall_ms=round((end - start) * 1000),
        cpu_ms=round((rusage.ru_utime + rusage.ru_stime) * 1000),
        peak_rss_bytes=rusage.ru_maxrss,  # bytes on macOS
        killed_by_timeout=killed_by_timeout,
        output_limit_exceeded=out.overflowed,
    )


class _GroupKiller:
    def __init__(self, pgid: int) -> None:
        self._pgid = pgid

    def __call__(self) -> None:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(self._pgid, signal.SIGKILL)


class _Waiter(threading.Thread):
    def __init__(self, pid: int, start: float) -> None:
        super().__init__(daemon=True)
        self._pid = pid
        self._start = start
        self._outcome: tuple[int, resource.struct_rusage, float] | None = None
        self.start()

    def run(self) -> None:
        _, status, rusage = os.wait4(self._pid, 0)
        self._outcome = (status, rusage, time.monotonic())

    def result(self) -> tuple[int, resource.struct_rusage, float]:
        assert self._outcome is not None
        return self._outcome


class _Capture(threading.Thread):
    """Drains a pipe, keeping at most `limit` bytes; calls `on_overflow` once past it."""

    def __init__(self, pipe: IO[bytes], limit: int, on_overflow: _GroupKiller | None) -> None:
        super().__init__(daemon=True)
        self._pipe = pipe
        self._limit = limit
        self._on_overflow = on_overflow
        self._chunks: list[bytes] = []
        self._size = 0
        self.overflowed = False
        self.start()

    def run(self) -> None:
        with self._pipe:
            while chunk := self._pipe.read1(1 << 16):  # type: ignore[attr-defined]
                if self._size < self._limit:
                    self._chunks.append(chunk[: self._limit - self._size])
                self._size += len(chunk)
                if self._size > self._limit and not self.overflowed:
                    self.overflowed = True
                    if self._on_overflow is not None:
                        self._on_overflow()

    def data(self) -> bytes:
        return b"".join(self._chunks)
