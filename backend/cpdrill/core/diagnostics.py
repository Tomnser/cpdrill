"""Parsing of GCC/clang text diagnostics into structured locations."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict

Severity = Literal["error", "warning", "note"]

_LOCATED = re.compile(
    r"^(?P<file>[^:\n]+):(?P<line>\d+):(?P<col>\d+): "
    r"(?P<severity>fatal error|error|warning|note): (?P<message>.*)$"
)
_UNLOCATED_ERROR = re.compile(r"^(?:\S*ld|collect2|clang\S*|g\+\+\S*): (?:fatal )?error: (.*)$")


class Diagnostic(BaseModel):
    model_config = ConfigDict(frozen=True)

    file: str
    line: int
    col: int
    severity: Severity
    message: str


def parse_diagnostics(log: str) -> list[Diagnostic]:
    """Extract `file:line:col: severity: message` lines; linker errors get line 0."""
    found: list[Diagnostic] = []
    for raw in log.splitlines():
        if match := _LOCATED.match(raw):
            severity = match["severity"]
            found.append(
                Diagnostic(
                    file=match["file"],
                    line=int(match["line"]),
                    col=int(match["col"]),
                    severity="error" if severity == "fatal error" else severity,  # type: ignore[arg-type]
                    message=match["message"],
                )
            )
        elif match := _UNLOCATED_ERROR.match(raw):
            found.append(Diagnostic(file="", line=0, col=0, severity="error", message=match[1]))
    return found


def attribute_to_user(diagnostics: list[Diagnostic], user_file: str) -> list[Diagnostic]:
    """Keep the user's diagnostics; move errors located elsewhere onto line 1 of the user file.

    Errors inside the harness or a system header are almost always caused by the user's code
    (wrong signature, bad template argument), so they must still show up in the editor.
    """
    result = []
    for diag in diagnostics:
        if diag.file == user_file:
            result.append(diag)
        elif diag.severity == "error":
            where = f"{diag.file}:{diag.line}: " if diag.file else ""
            result.append(
                Diagnostic(
                    file=user_file, line=1, col=1, severity="error", message=where + diag.message
                )
            )
    return result
