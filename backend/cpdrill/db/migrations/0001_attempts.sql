-- Attempts on an exercise, with everything the reasoned flow logs.

CREATE TABLE attempts (
    id           INTEGER PRIMARY KEY,
    exercise_id  TEXT    NOT NULL,
    mode         TEXT    NOT NULL,
    started_at   TEXT    NOT NULL,
    unlocked_at  TEXT,
    ended_at     TEXT,
    outcome      TEXT    CHECK (outcome IN ('ac', 'gave_up')),
    choice_order TEXT    NOT NULL,  -- JSON: per question, displayed position -> original index
    CHECK ((ended_at IS NULL) = (outcome IS NULL))
);
CREATE INDEX attempts_by_exercise ON attempts (exercise_id, id);
CREATE UNIQUE INDEX one_open_attempt_per_exercise ON attempts (exercise_id) WHERE ended_at IS NULL;

CREATE TABLE reasoning_answers (
    attempt_id  INTEGER NOT NULL REFERENCES attempts (id) ON DELETE CASCADE,
    question    INTEGER NOT NULL,
    choice      INTEGER,            -- original (unshuffled) choice index
    correct     INTEGER,            -- 0/1 for choice questions, NULL for free text
    text        TEXT,
    answered_at TEXT    NOT NULL,
    PRIMARY KEY (attempt_id, question)
);

CREATE TABLE hint_unlocks (
    attempt_id  INTEGER NOT NULL REFERENCES attempts (id) ON DELETE CASCADE,
    hint        INTEGER NOT NULL,
    unlocked_at TEXT    NOT NULL,
    PRIMARY KEY (attempt_id, hint)
);

CREATE TABLE submissions (
    id         INTEGER PRIMARY KEY,
    attempt_id INTEGER NOT NULL REFERENCES attempts (id) ON DELETE CASCADE,
    kind       TEXT    NOT NULL CHECK (kind IN ('run', 'submit', 'debug')),
    language   TEXT    NOT NULL,
    code       TEXT    NOT NULL,
    verdict    TEXT    NOT NULL,
    compiler   TEXT    NOT NULL,
    created_at TEXT    NOT NULL
);
CREATE INDEX submissions_by_attempt ON submissions (attempt_id, id);

CREATE TABLE drafts (
    attempt_id INTEGER PRIMARY KEY REFERENCES attempts (id) ON DELETE CASCADE,
    code       TEXT    NOT NULL,
    updated_at TEXT    NOT NULL
);
