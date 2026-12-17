-- The search_passages store in Cloudflare D1 (publish-by-default, 2026-12-17).
-- Written by `watermark passages-index` at the head of every load, so it is idempotent; read by
-- web/functions/api/_lib/passagesD1.ts and by its tests, which run it on node:sqlite.
--
-- `passages` holds the rows; `passages_fts` is an FTS5 index over their title + text, kept as an
-- external-content table so the text is stored once. `vec_id` (hex sha1 of the passage id) is the
-- key of the passage's vector in the Vectorize index, whose ids are capped at 64 bytes.
CREATE TABLE IF NOT EXISTS passages (
  rowid INTEGER PRIMARY KEY,
  id TEXT NOT NULL UNIQUE,
  vec_id TEXT NOT NULL,
  document_id TEXT NOT NULL,
  collection TEXT NOT NULL,
  title TEXT NOT NULL,
  page INTEGER NOT NULL,
  section TEXT,
  method TEXT NOT NULL,
  text TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS passages_vec_id ON passages (vec_id);
CREATE INDEX IF NOT EXISTS passages_document_id ON passages (document_id);
CREATE VIRTUAL TABLE IF NOT EXISTS passages_fts USING fts5 (
  title, text, content = 'passages', content_rowid = 'rowid', tokenize = 'porter unicode61'
);
