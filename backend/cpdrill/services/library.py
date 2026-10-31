"""The template library: save accepted code as a new version of an entry, browse, export.

An exercise with a `library` block offers "save to library" once an attempt is accepted. Each
save appends a version (unless the code equals the current one) and the export uses the current
version of every entry. While a review attempt (blank rewrite) is open, the whole library is
locked: browsing, exporting and saving, so a template cannot be looked up during a review.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import groupby
from typing import Literal

from cpdrill.core.judge import Verdict
from cpdrill.core.library_export import NotebookEntry, section_title, to_latex, to_markdown
from cpdrill.db import attempts, submissions
from cpdrill.db import library as entries
from cpdrill.db.database import Connection, Database
from cpdrill.db.library import VersionRow
from cpdrill.services.attempts import AttemptConflict, AttemptNotFound, AttemptService
from cpdrill.services.catalog import Catalog, ExerciseNotFound
from cpdrill.services.clock import Clock, local_date, stamp, utc_now
from cpdrill.services.views import (
    LibraryEntryView,
    LibrarySaved,
    LibrarySectionView,
    LibraryVersionView,
    LibraryView,
)

ExportFormat = Literal["md", "tex"]
NOTEBOOK_TITLE = "cpdrill notebook"


class LibraryLocked(Exception):
    pass


@dataclass(frozen=True)
class ExportFile:
    filename: str
    media_type: str
    content: str


class LibraryService:
    def __init__(
        self, db: Database, catalog: Catalog, attempts: AttemptService, clock: Clock = utc_now
    ) -> None:
        self._db = db
        self._catalog = catalog
        self._attempts = attempts
        self._clock = clock

    def view(self) -> LibraryView:
        with self._db.transaction() as conn:
            self._require_unlocked(conn)
            rows = entries.all_versions(conn)
        sections: dict[str, list[LibraryEntryView]] = {}
        for (section, _), versions in groupby(rows, key=lambda r: (r.section, r.name)):
            sections.setdefault(section, []).append(self._entry(list(versions)))
        ordered = sorted(sections.items(), key=lambda item: section_title(item[0]).casefold())
        return LibraryView(
            sections=[
                LibrarySectionView(
                    section=section,
                    title=section_title(section),
                    entries=sorted(found, key=lambda e: e.name.casefold()),
                )
                for section, found in ordered
            ]
        )

    def save(self, attempt_id: int) -> LibrarySaved:
        """Save the attempt's accepted code as the next version of the exercise's entry."""
        with self._db.transaction() as conn:
            self._require_unlocked(conn)
            row = attempts.get(conn, attempt_id)
            if row is None:
                raise AttemptNotFound(f"attempt {attempt_id}")
            spec = self._catalog.get(row.exercise_id).spec
            if spec.library is None:
                raise AttemptConflict(f"{spec.id} has no library entry")
            if row.outcome != "ac":
                raise AttemptConflict("only an accepted attempt can be saved to the library")
            accepted = [
                s
                for s in submissions.for_attempt(conn, attempt_id)
                if s.kind == "submit" and s.verdict == Verdict.AC
            ]
            code = accepted[-1].code
            section, name = spec.library.section, spec.library.name
            current = entries.latest_version(conn, section, name)
            created = current is None or current.code != code
            if created:
                entries.add_version(
                    conn,
                    section=section,
                    name=name,
                    code=code,
                    exercise_id=spec.id,
                    attempt_id=attempt_id,
                    at=stamp(self._clock()),
                )
            versions = entries.versions(conn, section, name)
        return LibrarySaved(
            entry=self._entry(versions), version=versions[-1].version, created=created
        )

    def export(self, fmt: ExportFormat) -> ExportFile:
        with self._db.transaction() as conn:
            self._require_unlocked(conn)
            rows = entries.all_versions(conn)
        current = {(r.section, r.name): r for r in rows}  # ordered by version: the last one wins
        notebook = [NotebookEntry(r.section, r.name, r.code) for r in current.values()]
        title = f"{NOTEBOOK_TITLE} ({local_date(self._clock()).isoformat()})"
        if fmt == "md":
            return ExportFile("cpdrill-notebook.md", "text/markdown", to_markdown(notebook, title))
        return ExportFile("cpdrill-notebook.tex", "application/x-tex", to_latex(notebook, title))

    def _require_unlocked(self, conn: Connection) -> None:
        for row in attempts.open_with_blank_rewrite(conn):
            try:
                still_open = self._attempts.expire_in(conn, row).ended_at is None
            except ExerciseNotFound:
                continue  # removed from disk: that review can no longer be worked on
            if still_open:
                title = self._exercise_title(row.exercise_id)
                raise LibraryLocked(
                    f"The library is locked while the review of “{title}” is open;"
                    " finish it or give it up first"
                )

    def _entry(self, versions: list[VersionRow]) -> LibraryEntryView:
        return LibraryEntryView(
            section=versions[0].section,
            name=versions[0].name,
            versions=[
                LibraryVersionView(
                    version=v.version,
                    code=v.code,
                    exercise_id=v.exercise_id,
                    exercise_title=self._exercise_title(v.exercise_id),
                    created_at=v.created_at,
                )
                for v in versions
            ],
        )

    def _exercise_title(self, exercise_id: str) -> str | None:
        try:
            return self._catalog.get(exercise_id).spec.title
        except ExerciseNotFound:
            return None
