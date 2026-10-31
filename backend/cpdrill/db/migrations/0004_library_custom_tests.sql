-- The template library (entries with a version history) and personal custom tests.

CREATE TABLE library_entries (
    id      INTEGER PRIMARY KEY,
    section TEXT    NOT NULL,
    name    TEXT    NOT NULL,
    UNIQUE (section, name)
);

CREATE TABLE library_versions (
    entry_id    INTEGER NOT NULL REFERENCES library_entries (id) ON DELETE CASCADE,
    version     INTEGER NOT NULL,   -- 1, 2, … per entry
    code        TEXT    NOT NULL,
    exercise_id TEXT    NOT NULL,
    attempt_id  INTEGER REFERENCES attempts (id) ON DELETE SET NULL,
    created_at  TEXT    NOT NULL,
    PRIMARY KEY (entry_id, version)
);

CREATE TABLE custom_tests (
    id          INTEGER PRIMARY KEY,
    exercise_id TEXT    NOT NULL,
    input       BLOB    NOT NULL,
    expected    BLOB    NOT NULL,
    source      TEXT    NOT NULL CHECK (source IN ('stress', 'manual')),
    seed        INTEGER,            -- the generator seed, for tests found by stress
    created_at  TEXT    NOT NULL,
    CHECK ((source = 'stress') = (seed IS NOT NULL))
);
CREATE INDEX custom_tests_by_exercise ON custom_tests (exercise_id, id);
