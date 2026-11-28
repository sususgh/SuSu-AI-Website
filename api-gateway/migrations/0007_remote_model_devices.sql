-- Remote model devices registered by authenticated SuSu AI users.
ALTER TABLE models ADD COLUMN owner_user_id TEXT REFERENCES users(id) ON DELETE CASCADE;
ALTER TABLE models ADD COLUMN visibility TEXT NOT NULL DEFAULT 'public';
ALTER TABLE models ADD COLUMN device_id TEXT;
CREATE INDEX IF NOT EXISTS idx_models_visibility_owner ON models(visibility, owner_user_id, enabled);

CREATE TABLE IF NOT EXISTS model_devices (
  id TEXT PRIMARY KEY,
  owner_user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  provider_id TEXT NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
  model_id TEXT NOT NULL REFERENCES models(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  visibility TEXT NOT NULL DEFAULT 'public' CHECK (visibility IN ('public','private')),
  status TEXT NOT NULL DEFAULT 'offline' CHECK (status IN ('online','offline','disabled')),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_checked_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_model_devices_owner ON model_devices(owner_user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_model_devices_status ON model_devices(status, last_checked_at);
