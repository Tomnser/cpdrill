"""Wires configuration, the catalog and language plugins into the application services."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from cpdrill.core.config import Config
from cpdrill.core.languages.base import Language
from cpdrill.core.languages.registry import build_languages
from cpdrill.db.database import Database
from cpdrill.services.attempts import AttemptService, Clock, utc_now
from cpdrill.services.catalog import Catalog
from cpdrill.services.judging import JudgingService

DATABASE_FILE = "cpdrill.db"


@dataclass(frozen=True)
class Services:
    config: Config
    catalog: Catalog
    languages: Mapping[str, Language]
    attempts: AttemptService
    judging: JudgingService


def build_services(config: Config, clock: Clock = utc_now) -> Services:
    catalog = Catalog(config.exercises_dir)
    languages = build_languages(config)
    attempts = AttemptService(Database(config.data_dir / DATABASE_FILE), catalog, clock)
    judging = JudgingService(attempts, languages, config.judge)
    return Services(config, catalog, languages, attempts, judging)
