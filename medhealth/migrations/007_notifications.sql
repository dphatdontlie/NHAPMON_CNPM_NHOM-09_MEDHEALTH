CREATE TABLE notifications (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    kind TEXT NOT NULL,
    resource_id INTEGER NOT NULL,
    event_key TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL,
    read_at TEXT,
    UNIQUE(user_id, kind, resource_id, event_key)
);
CREATE INDEX notifications_by_user ON notifications(user_id, id DESC);
