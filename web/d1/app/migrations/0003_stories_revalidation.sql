ALTER TABLE stories ADD COLUMN stale INTEGER NOT NULL DEFAULT 0;
ALTER TABLE stories ADD COLUMN revalidated_at TEXT;
CREATE INDEX IF NOT EXISTS idx_stories_catalog_version ON stories (catalog_version);
