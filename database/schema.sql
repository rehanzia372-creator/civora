-- Civora database for PostgreSQL / Supabase.
-- Paste the whole file into the Supabase SQL Editor and press Run.
-- It is safe to run more than once: nothing is dropped or overwritten.

CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name     VARCHAR(100) NOT NULL CHECK (char_length(btrim(full_name)) >= 2),
    email         VARCHAR(254) NOT NULL UNIQUE CHECK (email = lower(email)),
    password_hash VARCHAR(255) NOT NULL,
    role          VARCHAR(20)  NOT NULL DEFAULT 'student'
                  CHECK (role IN ('student', 'admin', 'technician')),
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS complaints (
    complaint_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id   INTEGER NOT NULL REFERENCES users (user_id),
    assigned_to  INTEGER REFERENCES users (user_id),
    category     VARCHAR(50)   NOT NULL CHECK (category IN (
                     'IT and Wi-Fi', 'Classroom equipment', 'Furniture',
                     'Electrical and lighting', 'Washroom facilities', 'General maintenance',
                     'Other')),
    other_detail VARCHAR(60),
    location     VARCHAR(120)  NOT NULL CHECK (char_length(btrim(location)) >= 1),
    description  VARCHAR(1000) NOT NULL CHECK (char_length(btrim(description)) >= 1),
    status       VARCHAR(20)   NOT NULL DEFAULT 'Pending'
                 CHECK (status IN ('Pending', 'In Progress', 'Resolved')),
    priority     VARCHAR(10)   CHECK (priority IN ('Low', 'Medium', 'High')),
    created_at   TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS status_history (
    history_id    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    complaint_id  INTEGER NOT NULL REFERENCES complaints (complaint_id),
    changed_by    INTEGER NOT NULL REFERENCES users (user_id),
    new_status    VARCHAR(20) NOT NULL
                  CHECK (new_status IN ('Pending', 'In Progress', 'Resolved')),
    staff_comment VARCHAR(500),
    changed_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS contact_messages (
    message_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id    INTEGER REFERENCES users (user_id),
    name       VARCHAR(100)  NOT NULL CHECK (char_length(btrim(name)) >= 2),
    email      VARCHAR(254)  NOT NULL,
    topic      VARCHAR(40)   NOT NULL CHECK (topic IN (
                   'A complaint I submitted', 'Account or login',
                   'A fault on this website', 'Something else')),
    message    VARCHAR(1000) NOT NULL CHECK (char_length(btrim(message)) >= 1),
    status     VARCHAR(10)   NOT NULL DEFAULT 'Open' CHECK (status IN ('Open', 'Closed')),
    created_at TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS complaints_student_idx  ON complaints (student_id);
CREATE INDEX IF NOT EXISTS complaints_assigned_idx ON complaints (assigned_to);
CREATE INDEX IF NOT EXISTS history_complaint_idx   ON status_history (complaint_id);
CREATE INDEX IF NOT EXISTS contact_status_idx      ON contact_messages (status);

-- Supabase publishes the "public" schema through its own web API.
-- Row Level Security with no policies blocks that route completely.
-- Civora connects as the table owner, so the application is not affected.
ALTER TABLE users          ENABLE ROW LEVEL SECURITY;
ALTER TABLE complaints     ENABLE ROW LEVEL SECURITY;
ALTER TABLE status_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE contact_messages ENABLE ROW LEVEL SECURITY;

-- Added in iteration 3. These statements also bring an older database up to date.
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS other_detail VARCHAR(60);
ALTER TABLE complaints DROP CONSTRAINT IF EXISTS complaints_category_check;
ALTER TABLE complaints ADD CONSTRAINT complaints_category_check CHECK (category IN (
    'IT and Wi-Fi', 'Classroom equipment', 'Furniture', 'Electrical and lighting',
    'Washroom facilities', 'General maintenance', 'Other'));
ALTER TABLE complaints DROP CONSTRAINT IF EXISTS complaints_other_detail_check;
ALTER TABLE complaints ADD CONSTRAINT complaints_other_detail_check CHECK (
    category <> 'Other' OR char_length(btrim(coalesce(other_detail, ''))) >= 3);

CREATE TABLE IF NOT EXISTS user_profiles (
    user_id        INTEGER PRIMARY KEY REFERENCES users (user_id) ON DELETE CASCADE,
    degree         VARCHAR(40),
    programme      VARCHAR(80),
    semester       SMALLINT CHECK (semester BETWEEN 1 AND 12),
    student_number VARCHAR(20),
    phone          VARCHAR(20),
    photo          BYTEA,
    photo_type     VARCHAR(4) CHECK (photo_type IN ('jpeg', 'png')),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS notifications (
    notification_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    complaint_id    INTEGER REFERENCES complaints (complaint_id),
    message         VARCHAR(200) NOT NULL,
    is_read         BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS notifications_user_idx ON notifications (user_id, is_read);
ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;
