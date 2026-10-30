"""The exercise catalog, re-read from disk on demand so new folders appear without a restart."""

from __future__ import annotations

import threading
from pathlib import Path

from cpdrill.core.exercise import Exercise
from cpdrill.core.loader import Registry, discover


class ExerciseNotFound(Exception):
    pass


class Catalog:
    def __init__(self, root: Path) -> None:
        self._root = root
        self._lock = threading.Lock()
        self._registry = discover(root)

    def refresh(self) -> Registry:
        registry = discover(self._root)
        with self._lock:
            self._registry = registry
        return registry

    def get(self, exercise_id: str) -> Exercise:
        with self._lock:
            exercise = self._registry.get(exercise_id)
        if exercise is None:
            exercise = self.refresh().get(exercise_id)
        if exercise is None:
            raise ExerciseNotFound(exercise_id)
        return exercise
