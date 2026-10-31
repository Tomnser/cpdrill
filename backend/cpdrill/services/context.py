"""Wires configuration, the catalog and language plugins into the application services."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from cpdrill.core.config import Config
from cpdrill.core.languages.base import Language
from cpdrill.core.languages.registry import build_languages
from cpdrill.db.database import Database
from cpdrill.services.attempts import AttemptService
from cpdrill.services.catalog import Catalog
from cpdrill.services.clock import Clock, utc_now
from cpdrill.services.custom_tests import CustomTestService
from cpdrill.services.drills import DrillService
from cpdrill.services.judging import JudgingService
from cpdrill.services.library import LibraryService
from cpdrill.services.stats import StatsService
from cpdrill.services.stress import Background, StressService, in_thread

DATABASE_FILE = "cpdrill.db"


@dataclass(frozen=True)
class Services:
    config: Config
    catalog: Catalog
    languages: Mapping[str, Language]
    attempts: AttemptService
    judging: JudgingService
    stats: StatsService
    drills: DrillService
    custom_tests: CustomTestService
    library: LibraryService
    stress: StressService


def build_services(
    config: Config, clock: Clock = utc_now, background: Background = in_thread
) -> Services:
    catalog = Catalog(config.exercises_dir)
    languages = build_languages(config)
    db = Database(config.data_dir / DATABASE_FILE)
    attempts = AttemptService(db, catalog, clock)
    custom_tests = CustomTestService(db, catalog, clock)
    judging = JudgingService(attempts, custom_tests, languages, config.judge)
    stats = StatsService(db, catalog, clock)
    drills = DrillService(db, catalog, attempts, stats, clock)
    library = LibraryService(db, catalog, attempts, clock)
    stress = StressService(attempts, custom_tests, languages, background)
    return Services(
        config,
        catalog,
        languages,
        attempts,
        judging,
        stats,
        drills,
        custom_tests,
        library,
        stress,
    )
