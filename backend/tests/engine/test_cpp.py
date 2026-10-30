from __future__ import annotations

from pathlib import Path

import pytest

from cpdrill.core.config import Config
from cpdrill.core.languages.base import BuildProfile, BuildRequest, SourceFile
from cpdrill.core.languages.cpp import CppLanguage
from cpdrill.core.languages.python import PythonLanguage
from cpdrill.core.runner import RunResult, run_process

pytestmark = pytest.mark.needs_compiler


def build_and_run(
    cpp: CppLanguage, code: str, profile: BuildProfile = BuildProfile.RELEASE, stdin: bytes = b""
) -> RunResult:
    result = cpp.build(BuildRequest((SourceFile("main.cpp", code.encode()),), "main.cpp", profile))
    assert result.ok, result.log
    return run_process(
        result.command, stdin, kill_after_ms=20_000, cwd=Path.cwd(), extra_env=result.run_env
    )


def test_release_uses_homebrew_gcc_when_present(cpp: CppLanguage) -> None:
    release = cpp.toolchain.release
    assert release is not None
    if release.family != "gcc":
        pytest.skip("no Homebrew GCC on this machine")
    assert Path(release.path).name.startswith("g++-")
    assert not release.needs_shim


def test_flags_follow_config(cpp: CppLanguage, config: Config) -> None:
    release = cpp.toolchain.release
    assert release is not None
    flags = cpp.flags(release, BuildProfile.RELEASE)
    assert flags[: len(config.cpp.release_flags)] == config.cpp.release_flags
    assert "-Wl,-stack_size,0x10000000" in flags


def test_gnu_extensions_compile(cpp: CppLanguage) -> None:
    release = cpp.toolchain.release
    assert release is not None
    if release.needs_shim:
        pytest.skip("__gnu_pbds needs libstdc++")
    code = """
#include <bits/stdc++.h>
#include <ext/pb_ds/assoc_container.hpp>
using namespace std;
using namespace __gnu_pbds;
int main() {
    tree<int, null_type, less<int>, rb_tree_tag, tree_order_statistics_node_update> t;
    for (int x : {5, 1, 3}) t.insert(x);
    cout << *t.find_by_order(1) << ' ' << t.order_of_key(4) << '\\n';
}
"""
    assert build_and_run(cpp, code).stdout == b"3 2\n"


def test_builds_are_cached(cpp: CppLanguage) -> None:
    request = BuildRequest(
        (SourceFile("main.cpp", b"int main() { return 0; } // cache test"),),
        "main.cpp",
        BuildProfile.RELEASE,
    )
    first, second = cpp.build(request), cpp.build(request)
    assert first.ok and second.ok
    assert not first.cached
    assert second.cached
    assert first.command == second.command


def test_compile_errors_are_located(cpp: CppLanguage) -> None:
    code = "#include <bits/stdc++.h>\nint main() {\n    int x = undefined_name;\n}\n"
    result = cpp.build(
        BuildRequest((SourceFile("main.cpp", code.encode()),), "main.cpp", BuildProfile.RELEASE)
    )
    assert not result.ok
    assert result.command == ()
    errors = [d for d in result.diagnostics if d.severity == "error"]
    assert errors
    assert (errors[0].file, errors[0].line) == ("main.cpp", 3)


def test_deep_recursion_has_a_large_stack(cpp: CppLanguage) -> None:
    code = """
#include <bits/stdc++.h>
int depth(int n) { volatile char pad[64]; pad[0] = 1; return n == 0 ? pad[0] : depth(n - 1) + 0; }
int main() { std::cout << depth(2000000) << '\\n'; }
"""
    result = build_and_run(cpp, code)
    assert result.ok, result.signal_name


def test_debug_profile_catches_out_of_bounds(cpp: CppLanguage) -> None:
    if not cpp.status().profiles[BuildProfile.DEBUG].available:
        pytest.skip("no sanitizer-capable compiler")
    code = "#include <vector>\nint main() { std::vector<int> v(3); return v.data()[7]; }\n"
    result = build_and_run(cpp, code, BuildProfile.DEBUG)
    assert not result.ok
    assert b"AddressSanitizer" in result.stderr
    assert b"main.cpp:2" in result.stderr


def test_debug_profile_turns_ub_into_a_failure(cpp: CppLanguage) -> None:
    if not cpp.status().profiles[BuildProfile.DEBUG].available:
        pytest.skip("no sanitizer-capable compiler")
    code = (
        "#include <climits>\nint main(int c, char**) { int x = INT_MAX; x += c; return x & 1; }\n"
    )
    result = build_and_run(cpp, code, BuildProfile.DEBUG)
    assert not result.ok
    assert b"signed integer overflow" in result.stderr


def test_cache_is_pruned_to_its_limit(config: Config, tmp_path: Path) -> None:
    small = CppLanguage(
        config.cpp, shim_dir=config.shim_include_dir, cache_dir=tmp_path, cache_limit_bytes=1
    )
    for i in range(3):
        code = f"int main() {{ return {i}; }}".encode()
        small.build(BuildRequest((SourceFile("main.cpp", code),), "main.cpp", BuildProfile.RELEASE))
    entries = [p for p in (tmp_path / "bin").iterdir() if not p.name.startswith(".")]
    assert len(entries) <= 1


def test_python_plugin_is_an_explicit_stub() -> None:
    python = PythonLanguage()
    assert not python.status().available
    with pytest.raises(NotImplementedError):
        python.build(BuildRequest((), "main.py", BuildProfile.RELEASE))
