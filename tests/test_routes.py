"""Units U7 (C4 routes) and U8 (security): real requests against a real database."""
import re

import pytest

from app import create_app, data
from conftest import PASSWORD, new_complaint


def text(response):
    return response.get_data(as_text=True)


def test_tc_r01_public_pages_and_health(browser):
    anonymous = browser()
    for path in ("/", "/login", "/register"):
        assert anonymous.get(path).status_code == 200
    assert anonymous.get("/health").get_json() == {"application": "Civora", "database": True}
    assert anonymous.get("/nothing").status_code == 404


def test_tc_r02_register_login_logout(browser):
    client = browser()
    details = {"full_name": "Ann", "email": "ann@example.com", "password": PASSWORD, "confirm": PASSWORD}
    assert client.post("/register", details).status_code == 302
    assert client.post("/register", details).status_code == 400
    assert client.login("ann@example.com", "wrong-pass1").status_code == 401
    response = client.login("ann@example.com")
    assert response.headers["Location"] == "/complaints"
    assert client.get("/login").headers["Location"] == "/complaints"
    assert client.post("/logout").status_code == 302
    assert client.get("/complaints").headers["Location"] == "/login"


@pytest.mark.parametrize("who, home", [
    pytest.param("admin", "/admin/complaints", id="TC-R03-admin"),
    pytest.param("tech", "/technician/complaints", id="TC-R04-technician"),
])
def test_staff_land_on_their_page(browser, users, who, home):
    assert browser().login(users[who]["email"]).headers["Location"] == home


def test_tc_r05_complete_journey(browser, users):
    """UC1 to UC6 in order, as the three roles."""
    student = browser(users["student"]["email"])
    assert student.get("/complaints/new").status_code == 200
    created = student.post("/complaints/new", {"category": "IT and Wi-Fi", "location": "Library",
                                               "description": "Wi-Fi keeps dropping"})
    assert created.headers["Location"] == "/complaints/1"
    assert "CIV-000001" in text(student.get("/complaints"))

    admin = browser(users["admin"]["email"])
    assert "Library" in text(admin.get("/admin/complaints?keyword=library&status=Pending"))
    assert "Tech A" in text(admin.get("/admin/complaints/1/assign"))
    assert admin.post("/admin/complaints/1/assign",
                      {"priority": "High", "technician_id": users["tech"]["user_id"]}).status_code == 302

    tech = browser(users["tech"]["email"])
    assert "CIV-000001" in text(tech.get("/technician/complaints"))
    assert "In Progress" in text(tech.get("/complaints/1/status"))
    assert tech.post("/complaints/1/status", {"status": "In Progress", "comment": "Checking router"}).status_code == 302
    assert tech.post("/complaints/1/status", {"status": "Resolved", "comment": "Replaced"}).status_code == 302
    assert "resolved and can no longer" in text(tech.get("/complaints/1/status"))

    page = text(student.get("/complaints/1"))
    assert "Checking router" in page and "Replaced" in page
    assert "Workload dashboard" in text(admin.get("/admin/dashboard"))
    assert "resolved and can no longer" in text(admin.get("/admin/complaints/1/assign"))


def test_tc_r06_form_errors_return_400_and_keep_input(browser, users):
    student = browser(users["student"]["email"])
    response = student.post("/complaints/new", {"category": "Furniture", "location": "", "description": "Keep me"})
    assert response.status_code == 400 and "Keep me" in text(response)
    new_complaint(users["student"])
    admin = browser(users["admin"]["email"])
    assert admin.get("/admin/complaints?status=Bad").status_code == 400
    assert admin.post("/admin/complaints/1/assign", {"priority": "x"}).status_code == 400
    assert "Assign a technician" in text(admin.get("/complaints/1/status"))
    assert admin.post("/complaints/1/status", {"status": "In Progress"}).status_code == 400


@pytest.mark.parametrize("path", [
    pytest.param("/complaints", id="TC-S01-list"),
    pytest.param("/complaints/new", id="TC-S02-new"),
    pytest.param("/admin/complaints", id="TC-S03-admin-list"),
    pytest.param("/admin/dashboard", id="TC-S04-dashboard"),
    pytest.param("/technician/complaints", id="TC-S05-jobs"),
    pytest.param("/complaints/1", id="TC-S06-detail"),
])
def test_anonymous_is_sent_to_login(browser, path):
    response = browser().get(path)
    assert response.status_code == 302 and response.headers["Location"] == "/login"


@pytest.mark.parametrize("who, path", [
    pytest.param("student", "/admin/complaints", id="TC-S07"),
    pytest.param("student", "/admin/dashboard", id="TC-S08"),
    pytest.param("student", "/complaints/1/status", id="TC-S09"),
    pytest.param("student2", "/complaints/1", id="TC-S10-other-student"),
    pytest.param("tech", "/complaints/1", id="TC-S11-unassigned-technician"),
    pytest.param("tech", "/complaints/new", id="TC-S12"),
    pytest.param("admin", "/technician/complaints", id="TC-S13"),
])
def test_wrong_role_or_owner_gets_403_and_no_data(browser, users, who, path):
    new_complaint(users["student"], "Secret room")
    response = browser(users[who]["email"]).get(path)
    assert response.status_code == 403 and "Secret room" not in text(response)


def test_tc_s14_missing_record_is_404(browser, users):
    assert browser(users["admin"]["email"]).get("/complaints/999").status_code == 404


def test_tc_s15_post_without_token_rejected(browser, users):
    client = browser()
    for token in (None, "wrong", "é"):
        form = {"email": users["student"]["email"], "password": PASSWORD}
        if token:
            form["csrf_token"] = token
        assert client.client.post("/login", data=form).status_code == 400


def test_tc_s16_script_text_is_escaped(browser, users):
    new_complaint(users["student"], "<script>alert(1)</script>", "<img src=x onerror=alert(1)>")
    page = text(browser(users["admin"]["email"]).get("/complaints/1"))
    assert "<script>alert(1)" not in page and "&lt;script&gt;" in page and "<img src=x" not in page


def test_tc_s17_security_headers_and_cookie(browser, users):
    response = browser().login(users["student"]["email"])
    cookie = response.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    headers = browser().get("/").headers
    assert "script-src 'self'" in headers["Content-Security-Policy"]
    assert headers["X-Frame-Options"] == "DENY" and headers["Cache-Control"] == "no-store"


def test_tc_s18_oversized_request(browser):
    assert browser().client.post("/login", data={"email": "x" * 70_000}).status_code == 413


def test_tc_s19_database_down_shows_503(browser, users, monkeypatch):
    admin = browser(users["admin"]["email"])

    def broken(*_args, **_kwargs):
        raise data.DatabaseError("down")
    monkeypatch.setattr(data, "count_by", broken)
    response = admin.get("/admin/dashboard")
    assert response.status_code == 503 and "unavailable" in text(response)
    assert "Try again" in text(response)
    monkeypatch.setattr(data, "check_connection", lambda: False)
    assert admin.get("/health").status_code == 503


def test_tc_s20_production_requires_secret(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("CIVORA_ENV", "production")
    with pytest.raises(RuntimeError):
        create_app()
    monkeypatch.setenv("SECRET_KEY", "value")
    response = create_app().test_client().get("/")
    assert "Strict-Transport-Security" in response.headers
    monkeypatch.delenv("SECRET_KEY")
    monkeypatch.setenv("CIVORA_ENV", "development")
    assert create_app().config["SECRET_KEY"]


def test_tc_p01_main_pages_respond_within_3_seconds(browser, users):
    """NFR06, measured in-process on the test machine, not on the live host."""
    import time
    for n in range(50):
        new_complaint(users["student"], f"Room {n}")
    for who, path in (("student", "/complaints"), ("admin", "/admin/complaints"), ("admin", "/admin/dashboard")):
        client = browser(users[who]["email"])
        for _ in range(5):
            start = time.perf_counter()
            assert client.get(path).status_code == 200
            assert time.perf_counter() - start < 3


def test_tc_r07_styles_and_scripts_are_served_with_the_right_type(browser):
    """Regression: a wrong content type makes the browser drop the styling."""
    client = browser()
    page = text(client.get("/"))
    links = re.findall(r'(?:href|src)="(/static/[^"]+)"', page)
    assert len(links) == 5
    for link in links:
        expected = "text/css" if link.endswith(".css") else "text/javascript"
        assert client.get(link).mimetype == expected, link
