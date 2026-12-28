CREATE TABLE IF NOT EXISTS stories (
  id              TEXT PRIMARY KEY,
  owner_kind      TEXT NOT NULL CHECK (owner_kind IN ('site', 'user')),
  owner_id        TEXT NOT NULL,
  site            TEXT NOT NULL,
  slug            TEXT NOT NULL,
  title           TEXT NOT NULL,
  dek             TEXT NOT NULL DEFAULT '',
  status          TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'published')),
  share_id        TEXT UNIQUE,
  source_format   TEXT NOT NULL CHECK (source_format IN ('dsl', 'mdx-data')),
  source_text     TEXT NOT NULL,
  sdm_json        TEXT NOT NULL,
  catalog_version TEXT NOT NULL DEFAULT '',
  created_at      TEXT NOT NULL,
  updated_at      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_stories_owner ON stories (owner_kind, owner_id, updated_at);
CREATE UNIQUE INDEX IF NOT EXISTS idx_stories_owner_slug ON stories (owner_kind, owner_id, site, slug);
CREATE TABLE IF NOT EXISTS story_refs (
  story_id TEXT NOT NULL REFERENCES stories (id) ON DELETE CASCADE,
  ord      INTEGER NOT NULL,
  handle   TEXT NOT NULL,
  kind     TEXT NOT NULL,
  title    TEXT NOT NULL,
  PRIMARY KEY (story_id, ord)
);
CREATE INDEX IF NOT EXISTS idx_story_refs_handle ON story_refs (handle);
