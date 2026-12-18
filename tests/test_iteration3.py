"""Units U11 (profile), U12 (Other category), U13 (notifications) and U14 (account deletion): real requests, real database."""
import io

import pytest

from app import create_app, data, profile, validation, workflow
from conftest import new_complaint

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
FULL = {"full_name": "Sam Student", "degree": "Bachelor's degree", "programme": "Computer Science",
        "semester": "3", "student_number": "UP2601150", "phone": "+44 7700 900123"}


def upload(content, name="me.png"):
    return {"photo": (io.BytesIO(content), name)}


def text(response):
    return response.get_data(as_text=True)


# ---- U11 profile ----
def test_tc_pf01_new_student_profile_is_10_percent_and_staff_40(browser, users):
    page = text(browser("student@example.com").get("/profile"))
    assert "Profile 10% complete" in page and "Degree, Programme, Semester" in page
    assert "Profile 40% complete" in text(browser("tech@example.com").get("/profile"))
    assert "Programme or course" not in text(browser("admin@example.com").get("/profile"))


def test_tc_pf02_full_student_profile_with_photo_is_100_percent(browser, users):
    student = browser("student@example.com")
    assert student.post("/profile", {**FULL, **upload(PNG)}, content_type="multipart/form-data").status_code == 302
    page = text(student.get("/profile"))
    assert "Profile 100% complete" in page and "Your profile is complete." in page
    assert profile.get_profile(data.fetch_user(user_id=users["student"]["user_id"]))["score"] == 100
    assert data.fetch_user(user_id=users["student"]["user_id"])["full_name"] == "Sam Student"


def test_tc_pf03_photo_is_served_to_its_owner_only_with_the_right_type(browser, users):
    student = browser("student@example.com")
    student.post("/profile", {**FULL, **upload(JPEG, "me.jpg")}, content_type="multipart/form-data")
    reply = student.get("/profile/photo")
    assert reply.status_code == 200 and reply.mimetype == "image/jpeg" and reply.data == JPEG
    assert reply.headers["X-Content-Type-Options"] == "nosniff"
    assert browser("student2@example.com").get("/profile/photo").status_code == 404
    assert browser().get("/profile/photo").status_code == 302


def test_tc_pf04_photo_can_be_replaced_and_removed(browser, users):
    student = browser("student@example.com")
    student.post("/profile", {**FULL, **upload(PNG)}, content_type="multipart/form-data")
    student.post("/profile", {**FULL, **upload(JPEG, "b.jpg")}, content_type="multipart/form-data")
    assert student.get("/profile/photo").mimetype == "image/jpeg"
    student.post("/profile", {**FULL, "remove_photo": "1"})
    assert student.get("/profile/photo").status_code == 404
    assert "Profile 85% complete" in text(student.get("/profile"))


@pytest.mark.parametrize("change", [
    {"full_name": "A"}, {"degree": "Wizard"}, {"semester": "13"}, {"semester": "0"},
    {"semester": "two"}, {"student_number": "12"}, {"student_number": "bad number!"},
    {"phone": "abc"}, {"programme": "x"}, {"programme": "p" * 81},
], ids=["name", "degree", "semester-13", "semester-0", "semester-word", "number-short",
        "number-chars", "phone", "programme-1", "programme-81"])
def test_tc_pf05_invalid_profile_values_are_refused(browser, users, change):
    student = browser("student@example.com")
    assert student.post("/profile", {**FULL, **change}).status_code == 400
    assert profile.get_profile(users["student"])["score"] == 10


@pytest.mark.parametrize("semester", ["1", "12"])
def test_tc_pf06_semester_limits_are_accepted(browser, users, semester):
    assert browser("student@example.com").post("/profile", {**FULL, "semester": semester}).status_code == 302


@pytest.mark.parametrize("content, size_ok", [
    (b"GIF89a" + b"\x00" * 20, False), (b"<script>alert(1)</script>", False),
    (PNG + b"\x00" * (250 * 1024 - len(PNG)), True), (PNG + b"\x00" * (250 * 1024 - len(PNG) + 1), False),
], ids=["gif", "script", "250KB", "250KB-plus-1"])
def test_tc_pf07_only_small_jpeg_or_png_photos_are_stored(browser, users, content, size_ok):
    reply = browser("student@example.com").post("/profile", {**FULL, **upload(content)},
                                               content_type="multipart/form-data")
    assert (reply.status_code == 302) is size_ok
    assert (data.fetch_photo(users["student"]["user_id"]) is not None) is size_ok


def test_tc_pf08_staff_profile_keeps_only_name_phone_and_photo(browser, users):
    tech = browser("tech@example.com")
    assert tech.post("/profile", {**FULL, **upload(PNG)}, content_type="multipart/form-data").status_code == 302
    saved = data.fetch_profile(users["tech"]["user_id"])
    assert saved["programme"] is None and saved["degree"] is None and saved["semester"] is None
    assert saved["phone"] == "+44 7700 900123" and "Profile 100% complete" in text(tech.get("/profile"))


def test_tc_pf09_profile_needs_login_and_csrf_token(browser, users):
    assert browser().get("/profile").status_code == 302
    assert browser("student@example.com").client.post("/profile", data=FULL).status_code == 400
    assert browser().post("/profile", FULL).status_code == 302


# ---- U12 Other category ----
def test_tc_ot01_other_complaint_keeps_its_own_text_and_shows_it_everywhere(browser, users):
    student = browser("student@example.com")
    reply = student.post("/complaints/new", {"category": "Other", "other_detail": "Lift out of order",
                                            "location": "Block B", "description": "Stuck on floor 2."})
    assert reply.status_code == 302
    assert "Other: Lift out of order" in text(student.get("/complaints"))
    assert "Other: Lift out of order" in text(student.get("/complaints/1"))
    admin = browser("admin@example.com")
    assert "Other: Lift out of order" in text(admin.get("/admin/complaints?category=Other"))
    assert "Other: Lift out of order" in text(admin.get("/admin/complaints/1/assign"))
    assert "Other: Lift out of order" in text(admin.get("/admin/complaints?keyword=Stuck"))


@pytest.mark.parametrize("detail, ok", [("", False), ("  ", False), ("ab", False), ("abc", True),
                                        ("x" * 60, True), ("x" * 61, False)],
                         ids=["empty", "blank", "2-chars", "3-chars", "60-chars", "61-chars"])
def test_tc_ot02_other_needs_3_to_60_characters(browser, users, detail, ok):
    reply = browser("student@example.com").post("/complaints/new", {
        "category": "Other", "other_detail": detail, "location": "Hall", "description": "Problem."})
    assert (reply.status_code == 302) is ok


def test_tc_ot03_text_is_ignored_for_the_listed_categories(browser, users):
    browser("student@example.com").post("/complaints/new", {
        "category": "Furniture", "other_detail": "not used", "location": "Hall", "description": "Broken."})
    row = data.fetch_complaints(complaint_id=1)[0]
    assert row["other_detail"] is None and row["category_label"] == "Furniture"


def test_tc_ot04_form_offers_other_and_text_box(browser, users):
    page = text(browser("student@example.com").get("/complaints/new"))
    assert "<option >Other</option>" in page and 'name="other_detail"' in page


def test_tc_ot05_database_refuses_other_without_text(users):
    with pytest.raises(data.DatabaseError):
        data.insert_complaint(users["student"]["user_id"], "Other", "Hall", "Problem.", None)


# ---- U13 notifications ----
def notes(user):
    return [n["message"] for n in data.fetch_notifications(user["user_id"])]


def test_tc_nt01_new_complaint_notifies_the_student_and_every_administrator(browser, users):
    number = new_complaint(users["student"])
    assert any("was received" in m for m in notes(users["student"]))
    assert any(f"New complaint CIV-{number:06d}" in m for m in notes(users["admin"]))
    assert notes(users["tech"]) == [] and notes(users["student2"]) == []


def test_tc_nt02_assignment_notifies_technician_and_student(users):
    number = new_complaint(users["student"])
    workflow.prioritise_and_assign(users["admin"], number, "High", str(users["tech"]["user_id"]))
    assert any("was assigned to you" in m for m in notes(users["tech"]))
    assert any("was assigned to Tech A" in m for m in notes(users["student"]))


def test_tc_nt03_status_changes_and_resolution_reach_the_student(users):
    number = new_complaint(users["student"])
    workflow.prioritise_and_assign(users["admin"], number, "Low", str(users["tech"]["user_id"]))
    workflow.update_status(users["tech"], number, "In Progress", "On my way")
    workflow.update_status(users["tech"], number, "Resolved", "Replaced the bulb")
    latest = notes(users["student"])[:2]
    assert "has been resolved. Note: Replaced the bulb" in latest[0]
    assert "is now In Progress. Note: On my way" in latest[1]


def test_tc_nt04_contact_message_notifies_administrators(browser, users):
    browser().post("/contact", {"name": "Sam", "email": "sam@example.com",
                                "topic": "Account or login", "message": "Help"})
    assert any("New message (Account or login) from Sam" in m for m in notes(users["admin"]))


def test_tc_nt05_page_shows_unread_count_and_mark_all_read(browser, users):
    new_complaint(users["student"])
    student = browser("student@example.com")
    assert 'aria-label="1 unread"' in text(student.get("/complaints"))
    assert "New" in text(student.get("/notifications"))
    assert student.post("/notifications").status_code == 302
    page = text(student.get("/notifications"))
    assert "aria-label" not in text(student.get("/complaints")).split("Notifications")[1][:60]
    assert "Mark all as read" not in page


def test_tc_nt06_users_see_only_their_own_notifications_and_login_is_needed(browser, users):
    new_complaint(users["student"])
    assert "was received" not in text(browser("student2@example.com").get("/notifications"))
    assert browser().get("/notifications").status_code == 302


def test_tc_nt07_complaint_page_links_to_a_prefilled_contact_form(browser, users):
    number = new_complaint(users["student"])
    student = browser("student@example.com")
    assert f"/contact?complaint={number}" in text(student.get(f"/complaints/{number}"))
    page = text(student.get(f"/contact?complaint={number}"))
    assert f"About complaint CIV-{number:06d}: " in page and "<option selected>A complaint I submitted" in page


def test_tc_nt08_a_database_fault_does_not_break_pages_for_signed_in_users(browser, users, monkeypatch):
    student = browser("student@example.com")
    monkeypatch.setattr(data, "count_unread", lambda user_id: (_ for _ in ()).throw(data.DatabaseError("down")))
    assert student.get("/contact").status_code == 200


def test_tc_nt09_production_start_brings_an_old_database_up_to_date(monkeypatch):
    with data.get_connection() as connection:
        connection.execute("DROP TABLE notifications, user_profiles, contact_messages")
        connection.execute("ALTER TABLE complaints DROP COLUMN other_detail")
    monkeypatch.setenv("CIVORA_ENV", "production")
    create_app({"SECRET_KEY": "test-only"})
    with data.get_connection() as connection:
        found = connection.execute(
            "SELECT COUNT(*) AS n FROM pg_class WHERE relname IN "
            "('notifications', 'user_profiles', 'contact_messages')").fetchone()["n"]
        column = connection.execute("SELECT 1 AS ok FROM information_schema.columns "
                                    "WHERE table_name = 'complaints' AND column_name = 'other_detail'").fetchone()
    assert found == 3 and column


# ---- U14 account deletion (TC-DL) ----
def count(table, where="TRUE", args=()):
    with data.get_connection() as connection:
        return connection.execute(f"SELECT COUNT(*) AS n FROM {table} WHERE {where}", args).fetchone()["n"]


def test_tc_dl01_student_can_delete_the_account_and_everything_it_holds(browser, users):
    student = users["student"]
    number = new_complaint(student)
    data.insert_contact_message(student["user_id"], "Sam", "student@example.com", "Something else", "Hi")
    me = browser("student@example.com")
    response = me.post("/profile/delete", {"password": "Passw0rd!", "confirm": "yes"}, follow_redirects=True)
    assert "deleted" in text(response)
    assert count("users", "user_id = %s", (student["user_id"],)) == 0
    assert count("complaints", "student_id = %s", (student["user_id"],)) == 0
    assert count("status_history") == 0 and count("contact_messages") == 0
    assert count("notifications", "complaint_id IS NOT NULL") == 0 and number
    assert count("users", "user_id = %s", (users["student2"]["user_id"],)) == 1


def test_tc_dl02_wrong_password_or_missing_tick_keeps_the_account(browser, users):
    me = browser("student@example.com")
    assert "password is incorrect" in text(me.post("/profile/delete", {"password": "wrong", "confirm": "yes"},
                                                   follow_redirects=True))
    assert "Tick the box" in text(me.post("/profile/delete", {"password": "Passw0rd!"}, follow_redirects=True))
    assert count("users", "user_id = %s", (users["student"]["user_id"],)) == 1


def test_tc_dl03_staff_cannot_delete_through_this_route(browser, users):
    for email in ("admin@example.com", "tech@example.com"):
        assert browser(email).post("/profile/delete", {"password": "Passw0rd!", "confirm": "yes"}).status_code == 403
    assert count("users", "role <> 'student'") == 3
    from app import auth
    from app.errors import RuleError
    with pytest.raises(RuleError):
        auth.delete_account(users["admin"], "Passw0rd!", True)


def test_tc_dl04_deleting_needs_login_and_a_csrf_token(browser, users):
    assert browser().post("/profile/delete", {"password": "x", "confirm": "yes"}).status_code in (302, 401, 403)
    me = browser("student@example.com")
    assert me.client.post("/profile/delete", data={"password": "Passw0rd!", "confirm": "yes"}).status_code == 400
    assert count("users", "user_id = %s", (users["student"]["user_id"],)) == 1


def test_tc_dl05_only_students_see_the_delete_form_and_other_students_data_stays(browser, users):
    assert "Delete my account" in text(browser("student@example.com").get("/profile"))
    assert "Delete my account" not in text(browser("admin@example.com").get("/profile"))
    new_complaint(users["student2"])
    browser("student@example.com").post("/profile/delete", {"password": "Passw0rd!", "confirm": "yes"})
    assert count("complaints", "student_id = %s", (users["student2"]["user_id"],)) == 1


# ---- Site icon (TC-FV01), listed under unit U9 in the test plan ----
def test_tc_fv01_pages_link_a_site_icon_that_loads(browser):
    page = text(browser().get("/login"))
    assert 'rel="icon"' in page and "img/favicon.svg" in page
    for path in ("/static/img/favicon.svg", "/static/img/favicon-32.png", "/static/img/apple-touch-icon.png"):
        assert browser().get(path).status_code == 200
    assert browser().get("/favicon.ico").status_code == 301
