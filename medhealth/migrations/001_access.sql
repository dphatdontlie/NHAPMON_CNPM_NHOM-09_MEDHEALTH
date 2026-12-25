CREATE TABLE account_access (
    user_id INTEGER PRIMARY KEY REFERENCES users(id),
    role TEXT NOT NULL CHECK(role IN ('patient', 'doctor', 'reception', 'admin')),
    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0, 1)),
    doctor_id INTEGER UNIQUE REFERENCES doctors(id),
    CHECK ((role = 'doctor') = (doctor_id IS NOT NULL))
);
CREATE TABLE audit_events (
    id INTEGER PRIMARY KEY,
    actor_id INTEGER REFERENCES users(id),
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
