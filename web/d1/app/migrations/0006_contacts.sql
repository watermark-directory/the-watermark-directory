CREATE TABLE IF NOT EXISTS petition_connects (
  id           TEXT PRIMARY KEY,
  site         TEXT NOT NULL,
  contact_id   TEXT NOT NULL,
  display_name TEXT NOT NULL DEFAULT '',
  email        TEXT NOT NULL,
  message      TEXT NOT NULL DEFAULT '',
  created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_petition_connects_target ON petition_connects (site, contact_id, created_at);
CREATE TABLE IF NOT EXISTS bulletin_posts (
  id             TEXT PRIMARY KEY,
  site           TEXT NOT NULL,
  contact_id     TEXT NOT NULL DEFAULT '',
  author_name    TEXT NOT NULL,
  author_contact TEXT NOT NULL DEFAULT '',
  title          TEXT NOT NULL,
  body           TEXT NOT NULL,
  moderation     TEXT NOT NULL DEFAULT 'ok',
  created_at     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_bulletin_posts_site ON bulletin_posts (site, moderation, created_at);
