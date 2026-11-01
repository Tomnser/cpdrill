"""C++ support: compiler detection, sanitizer self-test, cached builds.

Release builds use the newest Homebrew `g++-NN` (plain `g++` on macOS is Apple clang).
Debug builds use GCC's sanitizers when a self-test proves they work, else clang++ with the
`bits/stdc++.h` shim. Without any GCC, clang++ and the shim are used for everything.

macOS checks every new executable on its first launch, which takes from a few hundred ms to
several seconds and would be charged to the first test (a TLE at 0 ms of CPU). So each program
links a small extra file whose constructor exits before `main` when `CPDRILL_WARMUP` is set, and
every fresh build is launched once that way: the check happens during the build, and no user
code runs. Mach-O has no constructor priorities, so the file is linked first: initialisers run in
link order, before the user's globals.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from cpdrill.core.config import CppConfig
from cpdrill.core.diagnostics import Diagnostic, parse_diagnostics
from cpdrill.core.languages.base import (
    BuildProfile,
    BuildRequest,
    BuildResult,
    ProfileStatus,
    ToolchainStatus,
)
from cpdrill.core.runner import run_process

COMPILE_TIMEOUT_S = 60
PROBE_KILL_AFTER_MS = 20_000
PROGRAM = "prog"
META = "build.json"

SANITIZER_PROBE = b"""#include <vector>
int main() { std::vector<int> v(3); int* p = v.data(); return p[5]; }
"""

WARMUP_FILE = "cpdrill_warmup.cpp"
WARMUP_ENV = "CPDRILL_WARMUP"
WARMUP_KILL_AFTER_MS = 30_000
WARMUP_SOURCE = f"""// Linked first into every program cpdrill builds: see core/languages/cpp.py.
#include <cstdlib>
#include <unistd.h>

namespace {{
[[gnu::constructor]] void cpdrill_warmup() {{
    if (std::getenv("{WARMUP_ENV}") != nullptr) _exit(0);
}}
}}  // namespace
""".encode()

DEBUG_RUN_ENV = {
    "ASAN_OPTIONS": "detect_leaks=0:abort_on_error=0",
    "UBSAN_OPTIONS": "print_stacktrace=1",
}

Family = Literal["gcc", "clang"]


@dataclass(frozen=True)
class Compiler:
    path: str
    version: str
    family: Family
    needs_shim: bool

    @property
    def label(self) -> str:
        name = Path(self.path).name
        return self.version if self.version.startswith(name) else f"{name} ({self.version})"


@dataclass(frozen=True)
class CppToolchain:
    release: Compiler | None
    debug: Compiler | None
    warnings: tuple[str, ...]


class CppLanguage:
    id = "cpp"
    display_name = "C++20"
    source_ext = ".cpp"

    def __init__(
        self,
        config: CppConfig,
        *,
        shim_dir: Path,
        cache_dir: Path,
        cache_limit_bytes: int,
    ) -> None:
        self._config = config
        self._shim_dir = shim_dir
        self._cache_dir = cache_dir / "bin"
        self._cache_limit = cache_limit_bytes
        self._toolchain: CppToolchain | None = None
        self._lock = threading.Lock()

    @property
    def toolchain(self) -> CppToolchain:
        """Detected once per process; the sanitizer self-test takes about a second."""
        with self._lock:
            if self._toolchain is None:
                self._cache_dir.mkdir(parents=True, exist_ok=True)
                self._toolchain = detect_toolchain(self._config, self._shim_dir, self._cache_dir)
            return self._toolchain

    def status(self) -> ToolchainStatus:
        tc = self.toolchain
        profiles = {
            BuildProfile.RELEASE: _profile_status(tc.release),
            BuildProfile.DEBUG: _profile_status(tc.debug),
        }
        return ToolchainStatus(self.id, tc.release is not None, profiles, tc.warnings)

    def flags(self, compiler: Compiler, profile: BuildProfile) -> tuple[str, ...]:
        cfg = self._config
        base = cfg.release_flags if profile is BuildProfile.RELEASE else cfg.debug_flags
        shim = ("-isystem", str(self._shim_dir)) if compiler.needs_shim else ()
        return (*base, "-fdiagnostics-color=never", *shim, *cfg.link_flags)

    def build(self, request: BuildRequest) -> BuildResult:
        tc = self.toolchain
        compiler = tc.release if request.profile is BuildProfile.RELEASE else tc.debug
        if compiler is None:
            message = f"no C++ compiler available for {request.profile.value} builds"
            return BuildResult(
                ok=False,
                command=(),
                compiler="none",
                flags=(),
                log=message,
                diagnostics=(
                    Diagnostic(file="", line=0, col=0, severity="error", message=message),
                ),
                cached=False,
            )
        flags = self.flags(compiler, request.profile)
        entry = self._cache_dir / _cache_key(compiler, flags, request)
        ok, log, cached = _read_cached(entry)
        run_env = dict(DEBUG_RUN_ENV) if request.profile is BuildProfile.DEBUG else {}
        if ok is None:
            ok, log = self._compile(compiler, flags, request, entry)
            if ok:
                warm_up(entry / PROGRAM, run_env)
            self._prune()
        else:
            os.utime(entry)
        return BuildResult(
            ok=ok,
            command=(str(entry / PROGRAM),) if ok else (),
            compiler=compiler.label,
            flags=flags,
            log=log,
            diagnostics=tuple(parse_diagnostics(log)),
            cached=cached,
            run_env=run_env,
        )

    def _compile(
        self, compiler: Compiler, flags: tuple[str, ...], request: BuildRequest, entry: Path
    ) -> tuple[bool, str]:
        with tempfile.TemporaryDirectory(dir=self._cache_dir, prefix=".build-") as tmp:
            src, out = Path(tmp) / "src", Path(tmp) / "out"
            src.mkdir()
            out.mkdir()
            for source in request.sources:
                (src / source.name).write_bytes(source.content)
            (src / WARMUP_FILE).write_bytes(WARMUP_SOURCE)
            argv = [compiler.path, *flags, "-o", str(out / PROGRAM), WARMUP_FILE, request.entry]
            try:
                proc = subprocess.run(
                    argv, cwd=src, capture_output=True, timeout=COMPILE_TIMEOUT_S, check=False
                )
                ok = proc.returncode == 0
                log = (proc.stdout + proc.stderr).decode("utf-8", errors="replace")
            except subprocess.TimeoutExpired:
                ok, log = False, f"compilation timed out after {COMPILE_TIMEOUT_S}s"
            (out / META).write_text(json.dumps({"ok": ok, "log": log}), encoding="utf-8")
            # If a concurrent identical build won the race, its result is equivalent.
            with contextlib.suppress(OSError):
                out.rename(entry)
        return ok, log

    def _prune(self) -> None:
        entries = []
        for path in self._cache_dir.iterdir():
            if path.name.startswith(".") or not path.is_dir():
                continue
            size = sum(f.stat().st_size for f in path.iterdir())
            entries.append((path.stat().st_mtime, size, path))
        total = sum(size for _, size, _ in entries)
        for _, size, path in sorted(entries):
            if total <= self._cache_limit:
                break
            shutil.rmtree(path, ignore_errors=True)
            total -= size


def warm_up(program: Path, run_env: dict[str, str]) -> None:
    """Launch a new program once, exiting before `main`, so macOS checks it now (see above).

    The result is ignored: at worst the first test pays for the check, as it did before.
    """
    with tempfile.TemporaryDirectory(prefix="cpdrill-warmup-") as cwd:
        run_process(
            [str(program)],
            b"",
            kill_after_ms=WARMUP_KILL_AFTER_MS,
            cwd=Path(cwd),
            extra_env={**run_env, WARMUP_ENV: "1"},
        )


def _profile_status(compiler: Compiler | None) -> ProfileStatus:
    if compiler is None:
        return ProfileStatus(available=False, compiler=None, note="no working compiler")
    note = "using bits/stdc++.h shim" if compiler.needs_shim else ""
    return ProfileStatus(available=True, compiler=compiler.label, note=note)


def _cache_key(compiler: Compiler, flags: tuple[str, ...], request: BuildRequest) -> str:
    digest = hashlib.sha256()
    for part in (compiler.path, compiler.version, *flags, request.entry):
        digest.update(part.encode() + b"\0")
    digest.update(WARMUP_SOURCE + b"\0")  # binaries built before the warm-up file are rebuilt
    for source in sorted(request.sources, key=lambda s: s.name):
        digest.update(source.name.encode() + b"\0" + source.content + b"\0")
    return digest.hexdigest()[:32]


def _read_cached(entry: Path) -> tuple[bool | None, str, bool]:
    try:
        meta = json.loads((entry / META).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, "", False
    return bool(meta["ok"]), str(meta["log"]), True


# --- detection -------------------------------------------------------------------------------


def detect_toolchain(config: CppConfig, shim_dir: Path, scratch: Path) -> CppToolchain:
    warnings: list[str] = []
    clang = _clang()
    if config.compiler:
        release = _describe(config.compiler)
        if release is None:
            warnings.append(f"configured compiler {config.compiler!r} does not run")
    else:
        release = _newest_gcc()
        if release is None and clang is not None:
            release = clang
            warnings.append(
                "No Homebrew GCC found: using clang++ with the bits/stdc++.h shim. "
                "__gnu_pbds is unavailable. Install it with `brew install gcc`."
            )

    debug = None
    probe = _Probe(config, shim_dir, scratch)
    if release is not None and probe.sanitizers_work(release):
        debug = release
    elif clang is not None and clang != release and probe.sanitizers_work(clang):
        debug = clang
        warnings.append("GCC sanitizers failed the self-test: debug runs use clang++.")
    else:
        warnings.append("No compiler passed the sanitizer self-test: debug runs are disabled.")
    return CppToolchain(release, debug, tuple(warnings))


def _newest_gcc() -> Compiler | None:
    candidates: dict[Path, int] = {}
    for directory in _homebrew_bin_dirs():
        for path in directory.glob("g++-*"):
            if match := re.fullmatch(r"g\+\+-(\d+)", path.name):
                candidates[path] = int(match[1])
    for path in sorted(candidates, key=lambda p: -candidates[p]):
        compiler = _describe(str(path))
        if compiler is not None and compiler.family == "gcc":
            return compiler
    return None


def _homebrew_bin_dirs() -> list[Path]:
    dirs = []
    brew = shutil.which("brew")
    if brew:
        try:
            prefix = subprocess.run(
                [brew, "--prefix"], capture_output=True, text=True, timeout=10, check=True
            ).stdout.strip()
            dirs.append(Path(prefix) / "bin")
        except (OSError, subprocess.SubprocessError):
            pass  # fall back to the standard Homebrew prefixes below
    dirs += [Path("/opt/homebrew/bin"), Path("/usr/local/bin")]
    return list(dict.fromkeys(d for d in dirs if d.is_dir()))


def _clang() -> Compiler | None:
    path = shutil.which("clang++")
    return _describe(path) if path else None


def _describe(path: str) -> Compiler | None:
    try:
        proc = subprocess.run(
            [path, "--version"], capture_output=True, text=True, timeout=10, check=True
        )
    except (OSError, subprocess.SubprocessError):
        return None
    version = proc.stdout.strip().splitlines()[0] if proc.stdout.strip() else path
    family: Family = "clang" if "clang" in version.lower() else "gcc"
    return Compiler(path=path, version=version, family=family, needs_shim=family == "clang")


class _Probe:
    """Compiles a program with a known heap overflow; sanitizers work iff ASan reports it."""

    def __init__(self, config: CppConfig, shim_dir: Path, scratch: Path) -> None:
        self._config = config
        self._shim_dir = shim_dir
        self._scratch = scratch

    def sanitizers_work(self, compiler: Compiler) -> bool:
        with tempfile.TemporaryDirectory(dir=self._scratch, prefix=".probe-") as tmp:
            work = Path(tmp)
            (work / "probe.cpp").write_bytes(SANITIZER_PROBE)
            shim = ["-isystem", str(self._shim_dir)] if compiler.needs_shim else []
            argv = [
                compiler.path,
                *self._config.debug_flags,
                *shim,
                *self._config.link_flags,
                "-o",
                "probe",
                "probe.cpp",
            ]
            try:
                subprocess.run(
                    argv, cwd=work, capture_output=True, timeout=COMPILE_TIMEOUT_S, check=True
                )
            except (OSError, subprocess.SubprocessError):
                return False
            result = run_process(
                [str(work / "probe")],
                b"",
                kill_after_ms=PROBE_KILL_AFTER_MS,
                cwd=work,
                extra_env=DEBUG_RUN_ENV,
            )
        reported = b"AddressSanitizer" in result.stderr
        return reported and not result.ok and not result.killed_by_timeout
