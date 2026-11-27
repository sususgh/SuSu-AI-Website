ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user';
ALTER TABLE users ADD COLUMN token_multiplier REAL NOT NULL DEFAULT 1.0;
ALTER TABLE users ADD COLUMN monthly_token_limit INTEGER NOT NULL DEFAULT 0;
ALTER TABLE api_keys ADD COLUMN owner_user_id TEXT REFERENCES users(id) ON DELETE CASCADE;
ALTER TABLE usage_events ADD COLUMN billed_tokens INTEGER NOT NULL DEFAULT 0;
ALTER TABLE api_traffic ADD COLUMN billed_tokens INTEGER NOT NULL DEFAULT 0;
CREATE INDEX IF NOT EXISTS idx_api_keys_owner ON api_keys(owner_user_id);
CREATE INDEX IF NOT EXISTS idx_usage_events_key_date ON usage_events(api_key_id,created_at);
