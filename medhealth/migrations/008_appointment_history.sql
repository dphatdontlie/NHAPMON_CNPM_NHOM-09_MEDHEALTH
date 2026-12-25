CREATE TABLE appointment_changes (
    id INTEGER PRIMARY KEY,
    appointment_id INTEGER NOT NULL REFERENCES appointments(id),
    action TEXT NOT NULL CHECK(action IN ('cancelled', 'rescheduled')),
    old_slot_id INTEGER NOT NULL REFERENCES slots(id),
    new_slot_id INTEGER REFERENCES slots(id),
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX appointment_changes_by_appointment ON appointment_changes(appointment_id, id);
ALTER TABLE reschedule_requests ADD COLUMN history_id INTEGER REFERENCES appointment_changes(id);
