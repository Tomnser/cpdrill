"""The Language plugin protocol. Each language turns source files into a runnable command."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol

from cpdrill.core.diagnostics import Diagnostic


class BuildProfile(StrEnum):
    RELEASE = "release"
    DEBUG = "debug"
    """Sanitizers / extra runtime checks; slower, so runs get a larger time limit."""


@dataclass(frozen=True)
class SourceFile:
    name: str
    content: bytes


@dataclass(frozen=True)
class BuildRequest:
    sources: tuple[SourceFile, ...]
    entry: str
    """The file handed to the compiler; the others are reachable through `#include`."""
    profile: BuildProfile


@dataclass(frozen=True)
class BuildResult:
    ok: bool
    command: tuple[str, ...]
    """Run command for the built program (empty when the build failed)."""
    compiler: str
    flags: tuple[str, ...]
    log: str
    diagnostics: tuple[Diagnostic, ...]
    cached: bool
    run_env: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ProfileStatus:
    available: bool
    compiler: str | None
    note: str = ""


@dataclass(frozen=True)
class ToolchainStatus:
    language: str
    available: bool
    profiles: dict[BuildProfile, ProfileStatus]
    warnings: tuple[str, ...] = ()


class Language(Protocol):
    id: str
    display_name: str
    source_ext: str

    def status(self) -> ToolchainStatus: ...

    def build(self, request: BuildRequest) -> BuildResult: ...
