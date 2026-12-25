CREATE TABLE encounters (
    id INTEGER PRIMARY KEY,
    appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments(id),
    symptoms TEXT NOT NULL,
    findings TEXT NOT NULL,
    assessment TEXT NOT NULL,
    plan TEXT NOT NULL,
    follow_up_at TEXT,
    published_at TEXT,
    updated_at TEXT NOT NULL,
    version INTEGER NOT NULL CHECK(version >= 1)
);
