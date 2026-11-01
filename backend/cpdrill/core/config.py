"""Application configuration, loaded from `config.toml` at the repository root."""

from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ROOT_ENV_VAR = "CPDRILL_ROOT"
INSTALL_ROOT = Path(__file__).resolve().parents[3]
"""The repository checkout holding code and `runtime/`, independent of the data root."""


class _Section(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PathsConfig(_Section):
    exercises: Path = Path("exercises")
    data: Path = Path("var")


class CppConfig(_Section):
    compiler: str | None = None
    release_flags: tuple[str, ...] = ("-std=c++20", "-O2", "-Wall", "-Wextra", "-Wshadow")
    debug_flags: tuple[str, ...] = (
        "-std=c++20",
        "-O0",
        "-g",
        "-fsanitize=address,undefined",
        "-fno-sanitize-recover=all",
        "-fno-omit-frame-pointer",
        "-D_GLIBCXX_ASSERTIONS",
    )
    link_flags: tuple[str, ...] = ("-Wl,-stack_size,0x10000000",)


class JudgeConfig(_Section):
    debug_time_factor: int = Field(5, ge=1)
    cache_limit_mb: int = Field(500, ge=1)


class ReviewConfig(_Section):
    """The AI review; it is offered only while `ANTHROPIC_API_KEY` is set."""

    model: str = "claude-sonnet-5-5"
    effort: Literal["low", "medium", "high", "xhigh", "max"] = "high"
    max_tokens: int = Field(16000, ge=1024)
    fallback: bool = True
    """Let the API retry a declined request on another model (`fallbacks: "default"`)."""


class Config(_Section):
    root: Path
    paths: PathsConfig = PathsConfig()
    cpp: CppConfig = CppConfig()
    judge: JudgeConfig = JudgeConfig()
    review: ReviewConfig = ReviewConfig()

    @property
    def exercises_dir(self) -> Path:
        return self.root / self.paths.exercises

    @property
    def data_dir(self) -> Path:
        return self.root / self.paths.data

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def shim_include_dir(self) -> Path:
        return INSTALL_ROOT / "runtime" / "include"


def repo_root() -> Path:
    """The repository root: `$CPDRILL_ROOT` if set, else derived from this file's location."""
    override = os.environ.get(ROOT_ENV_VAR)
    if override:
        return Path(override).resolve()
    return INSTALL_ROOT


def load_config(root: Path | None = None) -> Config:
    base = root if root is not None else repo_root()
    path = base / "config.toml"
    data = tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return Config.model_validate({**data, "root": base})
