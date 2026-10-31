-- Milestone 4: review grades and SRS cards, timing, drills.
--
-- `attempts` is rebuilt because its outcome CHECK gains 'timeout' and SQLite cannot alter a
-- CHECK. The migration runner turns foreign keys off, so dropping the old table cascades nothing.

CREATE TABLE drills (
    id           INTEGER PRIMARY KEY,
    filter       TEXT    NOT NULL,  -- JSON: {"tracks": [...], "tags": [...]}
    count        INTEGER NOT NULL,
    minutes_each INTEGER NOT NULL,
    started_at   TEXT    NOT NULL,
    ended_at     TEXT
);

CREATE TABLE attempts_new (
    id           INTEGER PRIMARY KEY,
    exercise_id  TEXT    NOT NULL,
    mode         TEXT    NOT NULL CHECK (mode IN ('practice', 'review', 'drill')),
    drill_id     INTEGER REFERENCES drills (id),
    started_at   TEXT    NOT NULL,
    unlocked_at  TEXT,
    deadline_at  TEXT,              -- drill attempts end with 'timeout' at this time
    ended_at     TEXT,
    outcome      TEXT    CHECK (outcome IN ('ac', 'gave_up', 'timeout')),
    elapsed_ms   INTEGER,           -- unlock to end; NULL if never unlocked
    grade        TEXT    CHECK (grade IN ('again', 'hard', 'good', 'easy')),
    choice_order TEXT    NOT NULL,  -- JSON: per question, displayed position -> original index
    CHECK ((ended_at IS NULL) = (outcome IS NULL))
);
INSERT INTO attempts_new (id, exercise_id, mode, started_at, unlocked_at, ended_at, outcome,
                          elapsed_ms, choice_order)
SELECT id, exercise_id, mode, started_at, unlocked_at, ended_at, outcome,
       CASE WHEN ended_at IS NOT NULL AND unlocked_at IS NOT NULL
            THEN CAST(round((julianday(ended_at) - julianday(unlocked_at)) * 86400000) AS INTEGER)
       END,
       choice_order
FROM attempts;
DROP TABLE attempts;
ALTER TABLE attempts_new RENAME TO attempts;
CREATE INDEX attempts_by_exercise ON attempts (exercise_id, id);
CREATE UNIQUE INDEX one_open_attempt_per_exercise ON attempts (exercise_id) WHERE ended_at IS NULL;

CREATE TABLE srs_cards (
    exercise_id   TEXT    PRIMARY KEY,
    ease          REAL    NOT NULL,
    interval_days INTEGER NOT NULL,
    reps          INTEGER NOT NULL,
    lapses        INTEGER NOT NULL,
    due           TEXT    NOT NULL  -- local date, YYYY-MM-DD
);

-- One row per graded review, with the card as it was scheduled afterwards.
CREATE TABLE srs_log (
    id            INTEGER PRIMARY KEY,
    exercise_id   TEXT    NOT NULL,
    attempt_id    INTEGER NOT NULL REFERENCES attempts (id) ON DELETE CASCADE,
    grade         TEXT    NOT NULL,
    reviewed_on   TEXT    NOT NULL,
    ease          REAL    NOT NULL,
    interval_days INTEGER NOT NULL,
    due           TEXT    NOT NULL
);

CREATE TABLE drill_items (
    drill_id    INTEGER NOT NULL REFERENCES drills (id) ON DELETE CASCADE,
    pos         INTEGER NOT NULL,
    exercise_id TEXT    NOT NULL,
    attempt_id  INTEGER REFERENCES attempts (id),  -- set when the drill reaches this item
    PRIMARY KEY (drill_id, pos)
);
