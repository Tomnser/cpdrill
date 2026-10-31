-- Review rules (blank rewrite, shuffled choices) are a property of the attempt, not of its
-- mode: a drill attempt on a due SRS exercise follows them too.

ALTER TABLE attempts ADD COLUMN blank_rewrite INTEGER NOT NULL DEFAULT 0
    CHECK (blank_rewrite IN (0, 1));
UPDATE attempts SET blank_rewrite = 1 WHERE mode = 'review';
