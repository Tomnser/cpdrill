-- AI reviews of a submission: Socratic while the attempt is open, full once it has ended.

CREATE TABLE ai_reviews (
    id            INTEGER PRIMARY KEY,
    attempt_id    INTEGER NOT NULL REFERENCES attempts (id) ON DELETE CASCADE,
    submission_id INTEGER NOT NULL REFERENCES submissions (id) ON DELETE CASCADE,
    mode          TEXT    NOT NULL CHECK (mode IN ('socratic', 'full')),
    model         TEXT    NOT NULL,   -- the model that answered
    response      TEXT    NOT NULL,   -- JSON, in the mode's schema (core/review.py)
    created_at    TEXT    NOT NULL
);
CREATE INDEX ai_reviews_by_attempt ON ai_reviews (attempt_id, id);
