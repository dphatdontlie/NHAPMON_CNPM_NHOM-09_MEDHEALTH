CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL CHECK(length(trim(full_name)) BETWEEN 1 AND 100),
    email_normalized TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE web_sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    csrf_token TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX sessions_expiry ON web_sessions(expires_at);

CREATE TABLE specialties (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    name_search TEXT NOT NULL
);

CREATE TABLE doctors (
    id INTEGER PRIMARY KEY,
    specialty_id INTEGER NOT NULL REFERENCES specialties(id),
    full_name TEXT NOT NULL,
    name_search TEXT NOT NULL,
    facility TEXT NOT NULL,
    bio TEXT NOT NULL DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1))
);
CREATE INDEX doctors_specialty ON doctors(specialty_id);

CREATE TABLE slots (
    id INTEGER PRIMARY KEY,
    doctor_id INTEGER NOT NULL REFERENCES doctors(id),
    start_at TEXT NOT NULL,
    end_at TEXT NOT NULL CHECK(end_at > start_at),
    capacity INTEGER NOT NULL CHECK(typeof(capacity) = 'integer' AND capacity > 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
    UNIQUE(doctor_id, start_at)
);

CREATE TABLE appointments (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id),
    slot_id INTEGER NOT NULL REFERENCES slots(id),
    status TEXT NOT NULL CHECK(status IN ('confirmed', 'cancelled')),
    reason TEXT NOT NULL CHECK(length(trim(reason)) BETWEEN 1 AND 500),
    created_at TEXT NOT NULL,
    cancelled_at TEXT,
    CHECK((status = 'confirmed' AND cancelled_at IS NULL)
        OR (status = 'cancelled' AND cancelled_at IS NOT NULL))
);
CREATE UNIQUE INDEX one_active_appointment_per_user_slot
    ON appointments(user_id, slot_id) WHERE status = 'confirmed';
CREATE INDEX appointments_slot_status ON appointments(slot_id, status);
CREATE INDEX appointments_user ON appointments(user_id, created_at);

CREATE TABLE booking_requests (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    request_key TEXT NOT NULL,
    payload_hash TEXT NOT NULL,
    appointment_id INTEGER NOT NULL REFERENCES appointments(id),
    created_at TEXT NOT NULL,
    UNIQUE(user_id, request_key)
);
