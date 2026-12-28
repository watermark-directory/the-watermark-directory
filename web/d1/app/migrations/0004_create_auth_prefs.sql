CREATE TABLE IF NOT EXISTS users (
  sub        TEXT PRIMARY KEY,
  email      TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_prefs (
  sub              TEXT PRIMARY KEY REFERENCES users (sub) ON DELETE CASCADE,
  display_name     TEXT,
  notif_sites      TEXT NOT NULL DEFAULT '[]',
  notif_categories TEXT NOT NULL DEFAULT '[]',
  notif_frequency  TEXT NOT NULL DEFAULT 'immediate' CHECK (notif_frequency IN ('immediate', 'daily')),
  updated_at       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log (
  id     TEXT PRIMARY KEY,
  actor  TEXT NOT NULL,
  target TEXT NOT NULL,
  action TEXT NOT NULL CHECK (
    action IN ('set-groups', 'set-admin-sites', 'grant-early-access', 'revoke-early-access')
  ),
  before TEXT NOT NULL,
  after  TEXT NOT NULL,
  at     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_target ON audit_log (target, at);
CREATE INDEX IF NOT EXISTS idx_audit_actor ON audit_log (actor, at);
