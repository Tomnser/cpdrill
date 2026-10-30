from __future__ import annotations

from cpdrill.core.diagnostics import Diagnostic, attribute_to_user, parse_diagnostics

GCC_LOG = """\
main.cpp: In function 'int main()':
main.cpp:4:5: error: 'x' was not declared in this scope
    4 |     x = 1;
      |     ^
main.cpp:3:9: warning: unused variable 'y' [-Wunused-variable]
In file included from harness.cpp:4:
user.cpp:2:12: error: expected ';' before '}' token
harness.cpp:9:13: error: 'add' was not declared in this scope
/opt/homebrew/include/c++/16/bits/stl_vector.h:100:3: note: candidate expects 2 arguments
"""

CLANG_LOG = """\
main.cpp:7:3: error: use of undeclared identifier 'foo'
    7 |   foo();
      |   ^
1 error generated.
"""

LINKER_LOG = """\
Undefined symbols for architecture arm64:
  "add(long long, long long)", referenced from:
ld: symbol(s) not found for architecture arm64
collect2: error: ld returned 1 exit status
"""


def test_parses_gcc_locations_and_severities() -> None:
    diags = parse_diagnostics(GCC_LOG)
    assert diags[0] == Diagnostic(
        file="main.cpp",
        line=4,
        col=5,
        severity="error",
        message="'x' was not declared in this scope",
    )
    assert [(d.file, d.line, d.severity) for d in diags] == [
        ("main.cpp", 4, "error"),
        ("main.cpp", 3, "warning"),
        ("user.cpp", 2, "error"),
        ("harness.cpp", 9, "error"),
        ("/opt/homebrew/include/c++/16/bits/stl_vector.h", 100, "note"),
    ]


def test_parses_clang_output() -> None:
    (diag,) = parse_diagnostics(CLANG_LOG)
    assert (diag.file, diag.line, diag.col) == ("main.cpp", 7, 3)


def test_linker_errors_have_no_location() -> None:
    (diag,) = parse_diagnostics(LINKER_LOG)
    assert (diag.file, diag.line, diag.severity) == ("", 0, "error")
    assert "ld returned 1" in diag.message


def test_errors_outside_user_file_move_to_its_first_line() -> None:
    mapped = attribute_to_user(parse_diagnostics(GCC_LOG), "user.cpp")
    assert [(d.file, d.line) for d in mapped] == [
        ("user.cpp", 1),  # main.cpp error
        ("user.cpp", 2),  # the user's own error keeps its line
        ("user.cpp", 1),  # harness error
    ]
    assert mapped[2].message == "harness.cpp:9: 'add' was not declared in this scope"
