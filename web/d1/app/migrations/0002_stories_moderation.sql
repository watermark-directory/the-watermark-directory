ALTER TABLE stories ADD COLUMN moderation TEXT NOT NULL DEFAULT 'ok';
ALTER TABLE stories ADD COLUMN published_at TEXT;
CREATE TABLE IF NOT EXISTS story_reports (
  id         TEXT PRIMARY KEY,
  story_id   TEXT NOT NULL REFERENCES stories (id) ON DELETE CASCADE,
  share_id   TEXT NOT NULL,
  reason     TEXT NOT NULL,
  detail     TEXT NOT NULL DEFAULT '',
  resolved   INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_story_reports_open ON story_reports (resolved, created_at);
CREATE INDEX IF NOT EXISTS idx_story_reports_story ON story_reports (story_id);
