"""Constructs the language plugins from configuration."""

from __future__ import annotations

from cpdrill.core.config import Config
from cpdrill.core.languages.base import Language
from cpdrill.core.languages.cpp import CppLanguage
from cpdrill.core.languages.python import PythonLanguage

REFERENCE_LANGUAGE = "cpp"
"""Reference solutions and brute-force programs are written in this language."""


def build_languages(config: Config) -> dict[str, Language]:
    cpp = CppLanguage(
        config.cpp,
        shim_dir=config.shim_include_dir,
        cache_dir=config.cache_dir,
        cache_limit_bytes=config.judge.cache_limit_mb * 1024 * 1024,
    )
    languages: list[Language] = [cpp, PythonLanguage()]
    return {language.id: language for language in languages}
