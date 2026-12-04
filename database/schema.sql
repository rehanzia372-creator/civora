CREATE TABLE IF NOT EXISTS users (
    user_id       SERIAL PRIMARY KEY,
    full_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          VARCHAR(20)  NOT NULL DEFAULT 'student'
                  CHECK (role IN ('student', 'admin', 'technician')),
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS complaints (
    complaint_id SERIAL PRIMARY KEY,
    student_id   INTEGER NOT NULL REFERENCES users (user_id),
    assigned_to  INTEGER REFERENCES users (user_id),
    category     VARCHAR(50)  NOT NULL,
    location     VARCHAR(120) NOT NULL,
    description  VARCHAR(1000) NOT NULL,
    status       VARCHAR(20)  NOT NULL DEFAULT 'Pending'
                 CHECK (status IN ('Pending', 'In Progress', 'Resolved')),
    priority     VARCHAR(10)  CHECK (priority IN ('Low', 'Medium', 'High')),
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS status_history (
    history_id    SERIAL PRIMARY KEY,
    complaint_id  INTEGER NOT NULL REFERENCES complaints (complaint_id),
    changed_by    INTEGER NOT NULL REFERENCES users (user_id),
    new_status    VARCHAR(20) NOT NULL
                  CHECK (new_status IN ('Pending', 'In Progress', 'Resolved')),
    staff_comment VARCHAR(500),
    changed_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
