"""Wires configuration, the catalog and language plugins into the application services."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from cpdrill.core.config import Config
from cpdrill.core.languages.base import Language
from cpdrill.core.languages.registry import build_languages
from cpdrill.services.catalog import Catalog
from cpdrill.services.judging import JudgingService


@dataclass(frozen=True)
class Services:
    config: Config
    catalog: Catalog
    languages: Mapping[str, Language]
    judging: JudgingService


def build_services(config: Config) -> Services:
    catalog = Catalog(config.exercises_dir)
    languages = build_languages(config)
    return Services(config, catalog, languages, JudgingService(catalog, languages, config.judge))
