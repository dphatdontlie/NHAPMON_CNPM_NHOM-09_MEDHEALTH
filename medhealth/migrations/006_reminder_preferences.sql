CREATE TABLE reminder_preferences (
    user_id INTEGER PRIMARY KEY REFERENCES users(id),
    enabled INTEGER NOT NULL CHECK(enabled IN (0, 1)),
    lead_minutes INTEGER NOT NULL CHECK(lead_minutes BETWEEN 5 AND 10080)
);
