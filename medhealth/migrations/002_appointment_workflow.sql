ALTER TABLE appointments ADD COLUMN workflow_status TEXT CHECK (
    workflow_status IN ('pending', 'confirmed', 'checked_in', 'in_progress', 'completed', 'rejected')
);
ALTER TABLE appointments ADD COLUMN version INTEGER NOT NULL DEFAULT 1 CHECK(version >= 1);
ALTER TABLE appointments ADD COLUMN decision_reason TEXT;

CREATE TABLE reschedule_requests (
    user_id INTEGER NOT NULL REFERENCES users(id),
    request_key TEXT NOT NULL,
    appointment_id INTEGER NOT NULL REFERENCES appointments(id),
    slot_id INTEGER NOT NULL REFERENCES slots(id),
    version INTEGER NOT NULL,
    PRIMARY KEY (user_id, request_key)
);
