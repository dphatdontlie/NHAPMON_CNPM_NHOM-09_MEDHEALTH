CREATE TABLE patient_profiles (
    user_id INTEGER PRIMARY KEY REFERENCES users(id),
    birth_date TEXT NOT NULL,
    phone TEXT NOT NULL,
    address TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
