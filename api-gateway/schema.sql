CREATE TABLE IF NOT EXISTS api_keys (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, key_hash TEXT NOT NULL UNIQUE, prefix TEXT NOT NULL,
 provider_id TEXT, model_name TEXT,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, last_used_at TEXT, request_count INTEGER NOT NULL DEFAULT 0, revoked_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_api_keys_active ON api_keys(key_hash,revoked_at);
CREATE TABLE IF NOT EXISTS providers (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, base_url TEXT NOT NULL, protocol TEXT NOT NULL DEFAULT 'openai-compatible',
 encrypted_api_key TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS models (
 id TEXT PRIMARY KEY, model_name TEXT NOT NULL UNIQUE, display_name TEXT NOT NULL, provider_id TEXT NOT NULL,
 upstream_model TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(provider_id) REFERENCES providers(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_models_provider ON models(provider_id,enabled);

-- Cloudflare Worker rate limiting counters are managed by Cloudflare bindings, not D1.


-- Per-key model usage telemetry (non-streaming responses with provider usage metadata).
CREATE TABLE IF NOT EXISTS usage_events (
 id TEXT PRIMARY KEY,
 api_key_id TEXT NOT NULL,
 model_name TEXT NOT NULL,
 prompt_tokens INTEGER NOT NULL DEFAULT 0,
 completion_tokens INTEGER NOT NULL DEFAULT 0,
 total_tokens INTEGER NOT NULL DEFAULT 0,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(api_key_id) REFERENCES api_keys(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_usage_events_key_created ON usage_events(api_key_id,created_at DESC);
CREATE INDEX IF NOT EXISTS idx_usage_events_key_model ON usage_events(api_key_id,model_name);

-- Request-level traffic and token telemetry, including streamed responses.
CREATE TABLE IF NOT EXISTS api_traffic (
 id TEXT PRIMARY KEY,
 api_key_id TEXT NOT NULL,
 model_name TEXT NOT NULL,
 prompt_tokens INTEGER NOT NULL DEFAULT 0,
 completion_tokens INTEGER NOT NULL DEFAULT 0,
 total_tokens INTEGER NOT NULL DEFAULT 0,
 request_bytes INTEGER NOT NULL DEFAULT 0,
 response_bytes INTEGER NOT NULL DEFAULT 0,
 duration_ms INTEGER NOT NULL DEFAULT 0,
 status_code INTEGER NOT NULL DEFAULT 0,
 is_stream INTEGER NOT NULL DEFAULT 0,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(api_key_id) REFERENCES api_keys(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_api_traffic_created ON api_traffic(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_api_traffic_key_created ON api_traffic(api_key_id,created_at DESC);
