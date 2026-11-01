"""Wires configuration, the catalog and language plugins into the application services."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

from cpdrill.core.config import Config
from cpdrill.core.languages.base import Language
from cpdrill.core.languages.registry import build_languages
from cpdrill.core.review import AnthropicReviewer, Reviewer
from cpdrill.db.database import Database
from cpdrill.services.attempts import AttemptService
from cpdrill.services.catalog import Catalog
from cpdrill.services.clock import Clock, utc_now
from cpdrill.services.custom_tests import CustomTestService
from cpdrill.services.drills import DrillService
from cpdrill.services.judging import JudgingService
from cpdrill.services.library import LibraryService
from cpdrill.services.reviews import ReviewService
from cpdrill.services.stats import StatsService
from cpdrill.services.stress import Background, StressService, in_thread

DATABASE_FILE = "cpdrill.db"
API_KEY_ENV_VAR = "ANTHROPIC_API_KEY"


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
    reviews: ReviewService


def build_services(
    config: Config,
    clock: Clock = utc_now,
    background: Background = in_thread,
    reviewer: Reviewer | None = None,
) -> Services:
    """Without a `reviewer` (tests pass a fake), the AI review exists only while
    `ANTHROPIC_API_KEY` is set."""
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
    if reviewer is None and (key := os.environ.get(API_KEY_ENV_VAR)):
        reviewer = AnthropicReviewer.from_key(config.review, key)
    reviews = ReviewService(db, catalog, attempts, reviewer, clock)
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
        reviews,
    )
