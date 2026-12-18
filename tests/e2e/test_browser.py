"""Unit U9 (C1 to C3 web pages): a real browser against a running server."""
import threading

import pytest
from werkzeug.serving import make_server

from app import create_app, data, workflow
from conftest import PASSWORD, new_complaint

playwright = pytest.importorskip("playwright.sync_api")


@pytest.fixture
def server():
    app = create_app({"SECRET_KEY": "e2e-only", "SESSION_COOKIE_SECURE": False})
    httpd = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


@pytest.fixture(scope="module")
def chromium():
    with playwright.sync_playwright() as p:
        instance = p.chromium.launch()
        yield instance
        instance.close()


@pytest.fixture
def page(chromium):
    context = chromium.new_context()
    tab = context.new_page()
    problems = []
    tab.on("pageerror", lambda error: problems.append(str(error)))
    tab.on("console", lambda m: problems.append(m.text) if m.type == "error" else None)
    yield tab
    context.close()
    assert problems == [], problems


def log_in(page, base, email):
    page.goto(base + "/login")
    page.fill("#email", email)
    page.fill("#password", PASSWORD)
    page.click("main form button.w-100")


def test_tc_e01_three_role_journey(page, server, users):
    log_in(page, server, users["student"]["email"])
    page.click("text=Report a problem")
    page.select_option("#category", "Classroom equipment")
    page.fill("#location", "Room 2.01")
    page.fill("#description", "Projector will not switch on")
    page.click("text=Submit complaint")
    page.wait_for_selector("text=was submitted")
    page.click("text=Log out")

    log_in(page, server, users["admin"]["email"])
    page.click("a.item")
    page.click("text=Prioritise and assign")
    page.select_option("#priority", "High")
    page.select_option("#technician_id", str(users["tech"]["user_id"]))
    page.click("main >> text=Save")
    page.wait_for_selector("text=Priority and technician saved")
    page.click("text=Dashboard")
    page.wait_for_selector("text=Workload dashboard")
    page.click("text=Log out")

    log_in(page, server, users["tech"]["email"])
    page.click("a.item")
    page.click("text=Update status")
    page.fill("#comment", "Bulb replaced")
    page.click("text=Save update")
    page.wait_for_selector("text=Status updated")


@pytest.mark.parametrize("width", [
    pytest.param(360, id="TC-E02-360px"),
    pytest.param(768, id="TC-E03-768px"),
    pytest.param(1280, id="TC-E04-1280px"),
])
def test_no_sideways_scrolling(page, server, users, width):
    """NFR05: every main page fits the window."""
    new_complaint(users["student"], "L" * 120, "w" * 300)
    data.insert_contact_message(None, "Sam Student", "sam@example.com", "Something else", "m" * 300)
    page.set_viewport_size({"width": width, "height": 800})

    def check(paths):
        for path in paths:
            page.goto(server + path)
            overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            assert overflow <= 0, f"{path} overflows by {overflow}px at {width}px"

    check(["/", "/login", "/register", "/contact", "/cookies", "/terms", "/privacy"])
    for who, paths in (("student", ["/complaints", "/complaints/new", "/complaints/1", "/profile", "/notifications"]),
                       ("admin", ["/admin/complaints", "/admin/dashboard", "/admin/complaints/1/assign"]),
                       ("tech", ["/technician/complaints"])):
        page.context.clear_cookies()
        log_in(page, server, users[who]["email"])
        check(paths)


def test_tc_e05_theme_is_switched_and_remembered(page, server):
    page.goto(server + "/")
    before = page.get_attribute("html", "data-bs-theme")
    page.click("#theme-toggle")
    after = page.get_attribute("html", "data-bs-theme")
    page.reload()
    assert before != after == page.get_attribute("html", "data-bs-theme")


def test_tc_e06_password_field_controls(page, server):
    page.goto(server + "/register")
    page.fill("#password", "abc")
    page.focus("#password")
    assert page.locator(".cast.shy").count() == 1
    page.fill("#password", "Longer-pass-123")
    assert page.inner_text("#strength-text") == "Strong"
    page.click("[data-show-password]")
    assert page.get_attribute("#password", "type") == "text"
    assert page.locator(".cast.shy").count() == 0


def test_tc_e07_styles_load_on_every_page(page, server, users):
    """Each page applies both style sheets and loads every file it asks for."""
    data.insert_contact_message(None, "Sam Student", "sam@example.com", "Something else", "Help")
    number = new_complaint(users["student"])
    workflow.prioritise_and_assign(users["admin"], number, "High", str(users["tech"]["user_id"]))
    failed = []
    page.on("response", lambda r: failed.append(r.url) if r.status >= 400 else None)

    def check(paths):
        for path in paths:
            page.goto(server + path)
            styles = page.evaluate(
                "[getComputedStyle(document.querySelector('.logo')).fontWeight,"
                " getComputedStyle(document.body).display,"
                " document.styleSheets.length]")
            assert styles == ["800", "flex", 2], path

    check(["/", "/login", "/register", "/contact", "/cookies", "/terms", "/privacy"])
    for who, paths in (("student", ["/complaints", "/complaints/new", "/complaints/1", "/profile", "/notifications"]),
                       ("admin", ["/admin/complaints", "/admin/dashboard", "/admin/complaints/1/assign"]),
                       ("tech", ["/technician/complaints", "/complaints/1/status"])):
        page.context.clear_cookies()
        log_in(page, server, users[who]["email"])
        check(paths)
    assert failed == []


@pytest.mark.parametrize("width", [pytest.param(360, id="TC-E08-360px"), pytest.param(1100, id="TC-E09-1100px")])
def test_button_labels_stay_on_one_line(page, server, users, width):
    """Regression: Search and Reset were once broken in the middle of the word."""
    data.insert_contact_message(None, "Sam Student", "sam@example.com", "Something else", "Help")
    number = new_complaint(users["student"])
    page.set_viewport_size({"width": width, "height": 800})

    def check(paths):
        for path in paths:
            page.goto(server + path)
            tall = page.evaluate("[...document.querySelectorAll('.btn')]"
                                 ".filter(b => b.offsetHeight > 56).map(b => b.textContent.trim())")
            assert tall == [], f"{path}: {tall}"

    check(["/", "/login", "/register", "/contact", "/cookies", "/terms", "/privacy"])
    for who, paths in (("student", ["/complaints", "/complaints/new", "/profile", "/notifications", f"/complaints/{number}"]),
                       ("admin", ["/admin/complaints", "/admin/messages", f"/admin/complaints/{number}/assign",
                                  f"/complaints/{number}"])):
        page.context.clear_cookies()
        log_in(page, server, users[who]["email"])
        check(paths)
