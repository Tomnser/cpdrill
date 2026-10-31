"""Personal test cases: Run judges them after the samples, with their full data shown.

A test is either found by stress testing (input from the generator, expected output from the
brute force) or written by hand. They belong to the exercise, not to an attempt, so they stay
available in later attempts, reviews included: they are the user's own data, not the reference.
"""

from __future__ import annotations

from cpdrill.core.tests_io import TestCase, TestGroup
from cpdrill.db import custom_tests
from cpdrill.db.custom_tests import CustomTestRow
from cpdrill.db.database import Database
from cpdrill.services.catalog import Catalog
from cpdrill.services.clock import Clock, stamp, utc_now
from cpdrill.services.text import shown
from cpdrill.services.views import CustomTestRequest, CustomTestView


class CustomTestNotFound(Exception):
    pass


class CustomTestService:
    def __init__(self, db: Database, catalog: Catalog, clock: Clock = utc_now) -> None:
        self._db = db
        self._catalog = catalog
        self._clock = clock

    def for_exercise(self, exercise_id: str) -> list[CustomTestView]:
        self._catalog.get(exercise_id)
        with self._db.transaction() as conn:
            return [_view(row) for row in custom_tests.for_exercise(conn, exercise_id)]

    def cases(self, exercise_id: str) -> list[TestCase]:
        with self._db.transaction() as conn:
            rows = custom_tests.for_exercise(conn, exercise_id)
        return [TestCase(str(row.id), TestGroup.CUSTOM, row.input, row.expected) for row in rows]

    def add_manual(self, exercise_id: str, request: CustomTestRequest) -> CustomTestView:
        self._catalog.get(exercise_id)
        with self._db.transaction() as conn:
            row = custom_tests.insert(
                conn,
                exercise_id=exercise_id,
                input=_with_newline(request.input).encode(),
                expected=_with_newline(request.expected).encode(),
                source="manual",
                seed=None,
                at=stamp(self._clock()),
            )
            return _view(row)

    def add_found(
        self, exercise_id: str, *, input: bytes, expected: bytes, seed: int
    ) -> CustomTestView:
        """Save a case found by stress testing; the same case saved twice is stored once."""
        with self._db.transaction() as conn:
            row = custom_tests.find(conn, exercise_id, input, expected)
            if row is None:
                row = custom_tests.insert(
                    conn,
                    exercise_id=exercise_id,
                    input=input,
                    expected=expected,
                    source="stress",
                    seed=seed,
                    at=stamp(self._clock()),
                )
            return _view(row)

    def delete(self, test_id: int) -> None:
        with self._db.transaction() as conn:
            if not custom_tests.delete(conn, test_id):
                raise CustomTestNotFound(f"custom test {test_id}")


def _with_newline(text: str) -> str:
    """A textarea drops the final newline that every test file ends with."""
    return text if not text or text.endswith("\n") else text + "\n"


def _view(row: CustomTestRow) -> CustomTestView:
    return CustomTestView(
        id=row.id,
        exercise_id=row.exercise_id,
        source=row.source,
        seed=row.seed,
        created_at=row.created_at,
        input=shown(row.input),
        expected=shown(row.expected),
        input_bytes=len(row.input),
    )
