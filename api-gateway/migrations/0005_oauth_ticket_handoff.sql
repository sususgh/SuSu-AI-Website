CREATE TABLE IF NOT EXISTS oauth_tickets (
 ticket_hash TEXT PRIMARY KEY,
 user_id TEXT NOT NULL,
 expires_at TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_oauth_tickets_expiry ON oauth_tickets(expires_at);
INSERT OR IGNORE INTO d1_migrations(name) VALUES('0005_oauth_ticket_handoff.sql');