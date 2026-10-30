"""`cpdrill new`: copy the exercise template for a kind into `exercises/<track>/<id>/`."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from cpdrill.core.schema import EXERCISE_ID_PATTERN, Kind, Track

PLACEHOLDER_MARKER = "CPDRILL-PLACEHOLDER"
"""Present in scaffolded files; `cpdrill validate` fails while any file still contains it."""

TEMPLATES = Path(__file__).parent / "templates" / "new_exercise"


class ScaffoldError(Exception):
    pass


def create_exercise(exercises_root: Path, track: str, exercise_id: str, kind: Kind) -> Path:
    if track not in {t.value for t in Track}:
        raise ScaffoldError(f"unknown track {track!r}; use one of {[t.value for t in Track]}")
    if not re.fullmatch(EXERCISE_ID_PATTERN, exercise_id):
        raise ScaffoldError(f"id {exercise_id!r} must be lowercase words joined by '-'")
    target = exercises_root / track / exercise_id
    if target.exists():
        raise ScaffoldError(f"{target} already exists")
    for layer in ("common", kind.value):
        shutil.copytree(TEMPLATES / layer, target, dirs_exist_ok=True)
    return target
