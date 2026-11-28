CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    hash TEXT NOT NULL
);

CREATE TABLE patients(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    therapist_id INTEGER,

    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    birthday TEXT NOT NULL,

    status TEXT NOT NULL
        CHECK(status IN ('waiting','assigned','finished')),

    observations TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (therapist_id)
        REFERENCES therapists(id)
        ON DELETE SET NULL
);

CREATE TABLE therapists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    slots INTEGER NOT NULL
);

CREATE TABLE therapists_availability (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    therapist_id INTEGER NOT NULL,

    weekday INTEGER NOT NULL
        CHECK (weekday BETWEEN 1 AND 6),

    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,

    FOREIGN KEY (therapist_id)
        REFERENCES therapists(id)
        ON DELETE CASCADE,

    UNIQUE(
        therapist_id,
        weekday,
        start_time,
        end_time
    )
);

CREATE TABLE rooms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    patient_id INTEGER NOT NULL,
    therapist_id INTEGER NOT NULL,
    room_id INTEGER NOT NULL,

    weekday INTEGER NOT NULL CHECK (weekday BETWEEN 1 AND 6),
    time TEXT NOT NULL,
    semester TEXT NOT NULL, --EX.:2026.2

    notes TEXT,

    FOREIGN KEY (patient_id)
        REFERENCES patients(id)
        ON DELETE CASCADE,


    FOREIGN KEY (therapist_id)
        REFERENCES therapists(id)
        ON DELETE CASCADE,

    FOREIGN KEY (room_id)
        REFERENCES rooms(id)
        ON DELETE CASCADE

    UNIQUE( -- garante que o terapeuta não seja agendado no mesmo horário
        therapist_id,
        weekday,
        time,
        semester
    ),

    UNIQUE( -- garante que o paciente não seja agendado no mesmo horário
        patient_id,
        weekday,
        time,
        semester
    )

    UNIQUE(
        room_id,
        weekday,
        time,
        semester
    )
);

CREATE INDEX idx_patient_name
ON patients(name);

CREATE INDEX idx_patient_status
ON patients(status);

CREATE INDEX idx_appointments_therapist
ON appointments(therapist_id);

CREATE INDEX idx_availability_therapist
ON therapists_availability(therapist_id)
