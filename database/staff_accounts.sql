-- Create the administrator and technician accounts (run AFTER schema.sql).
-- 1. Replace the two values CHANGE_ME_ADMIN_1 and CHANGE_ME_TECH_1 with your
--    own passwords (at least 8 characters, with a letter and a number).
-- 2. Paste into the Supabase SQL Editor and press Run.
-- Never save your real passwords back into this file or push them to GitHub.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

DO $$
DECLARE
    admin_password TEXT := 'CHANGE_ME_ADMIN_1';
    tech_password  TEXT := 'CHANGE_ME_TECH_1';
BEGIN
    IF admin_password LIKE 'CHANGE_ME%' OR tech_password LIKE 'CHANGE_ME%' THEN
        RAISE EXCEPTION 'Replace both CHANGE_ME passwords before running this file.';
    END IF;
    IF length(admin_password) < 8 OR length(tech_password) < 8 THEN
        RAISE EXCEPTION 'Each password needs at least 8 characters.';
    END IF;

    INSERT INTO users (full_name, email, password_hash, role) VALUES
        ('Facilities Admin', 'admin@civora.example',
         crypt(admin_password, gen_salt('bf', 12)), 'admin'),
        ('Taylor Technician', 'tech1@civora.example',
         crypt(tech_password, gen_salt('bf', 12)), 'technician'),
        ('Sam Technician', 'tech2@civora.example',
         crypt(tech_password, gen_salt('bf', 12)), 'technician')
    ON CONFLICT (email) DO NOTHING;
END $$;

SELECT user_id, full_name, email, role FROM users ORDER BY user_id;
