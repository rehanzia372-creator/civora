"""Draw the architecture diagram, taking its content from the code in app/.

The function names and the arrows come from the modules and their real imports.
The positions are fixed here so that the lines stay straight and never cross.
Needs Playwright with Chromium (already in requirements-dev.txt).
Run from the project root: python scripts/make_architecture.py
"""
import ast
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
HELPERS = {"not_allowed", "not_found", "flash_all", "go_home"}
SERVICES = ["auth", "complaints", "workflow", "dashboard"]
EXTRA = ["support", "profile", "notices"]
SHARED = ["validation", "data"]
PAGES = {
    "C1 Student pages": ["register.html", "submit.html", "my_complaints.html"],
    "C2 Administrator pages": ["admin_list.html", "assign.html", "dashboard.html", "admin_messages.html"],
    "C3 Technician pages": ["assigned.html", "update_status.html"],
}
COMMON = ["home.html", "login.html", "complaint.html", "error.html", "base.html", "_macros.html",
          "profile.html", "notifications.html", "contact.html", "cookies.html", "terms.html", "privacy.html"]
WIDTH, HEIGHT = 1200, 2090
T2H = 1233  # height of the application tier
SHIFT = 232  # room for the second row of services
INK, LINE = "#14213d", "#334155"
BLUE, VIOLET, GREEN = ("#eef4ff", "#2f5fd0"), ("#f4f1ff", "#6a4bd1"), ("#ecfaf3", "#16865a")


def read(module):
    """Return the public function names and imported app modules of one module."""
    tree = ast.parse((ROOT / "app" / f"{module}.py").read_text(encoding="utf-8"))
    functions = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)
                 and not n.name.startswith("_") and n.name not in HELPERS]
    used = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "app":
            used.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and (node.module or "").startswith("app."):
            used.add(node.module.split(".")[1])
    return functions, used & {"routes", *SERVICES, *EXTRA, *SHARED}


def check_code():
    """Stop if the code no longer matches the shape that is drawn."""
    expected = {"routes": {*SERVICES, *EXTRA, "validation"}, "validation": set(), "data": set()}
    expected.update({service: set(SHARED) for service in SERVICES + EXTRA})
    expected["notices"] = {"data"}  # notifications need no validation
    for module, targets in expected.items():
        found = read(module)[1]
        if found != targets:
            raise SystemExit(f"{module}.py imports {sorted(found)}; update the diagram layout.")
    on_disk = {p.name for p in (ROOT / "app" / "templates").glob("*.html")}
    drawn = set(COMMON).union(*PAGES.values())
    if on_disk != drawn:
        raise SystemExit(f"Templates changed: {sorted(on_disk ^ drawn)}")


def text(x, y, content, size=19, bold=False, colour=INK, anchor="middle"):
    """One line of SVG text."""
    weight = "700" if bold else "400"
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{colour}" '
            f'text-anchor="{anchor}">{escape(content)}</text>')


def rect(x, y, w, h, fill, stroke, width=2, radius=12, dash="none"):
    """One rounded rectangle."""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width}" stroke-dasharray="{dash}"/>')


def box(x, y, w, h, title, subtitle, lines, colour, columns=1, size=18):
    """A component: coloured title, file name and a list of its contents."""
    fill, accent = colour
    out = [rect(x, y, w, h, "#ffffff", accent), rect(x, y, w, 62, fill, accent),
           text(x + w / 2, y + 28, title, 22, True), text(x + w / 2, y + 51, subtitle, 17, colour=accent)]
    rows = max(1, -(-len(lines) // columns))
    for i, line in enumerate(lines):
        column, row = divmod(i, rows)
        out.append(text(x + w / columns * (column + 0.5), y + 91 + row * 27, line, size))
    return out


def arrow(points, both=False):
    """A straight or right-angled connector with an arrow head."""
    path = " ".join(f"{x},{y}" for x, y in points)
    start = ' marker-start="url(#head)"' if both else ""
    return (f'<polyline points="{path}" fill="none" stroke="{LINE}" stroke-width="3" '
            f'marker-end="url(#head)"{start}/>')


def tier(y, h, label, colour):
    """The shaded band behind one tier."""
    fill, accent = colour
    return [rect(20, y, 1160, h, fill, accent, 1.5, 18), text(44, y + 34, label, 22, True, accent, "start")]


def calls(module):
    """The public functions of a module, written as calls."""
    return [f"{name}()" for name in read(module)[0]]


def draw():
    """Return the whole diagram as SVG."""
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
           f'font-family="Arial, Helvetica, sans-serif">',
           '<defs><marker id="head" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" '
           f'markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{LINE}"/>'
           '</marker></defs>', rect(0, 0, WIDTH, HEIGHT, "#ffffff", "#ffffff", 0, 0)]

    # Tier 1: pages
    out += tier(14, 322, "Tier 1: Presentation (web browser: HTML, CSS, JavaScript, Bootstrap)", BLUE)
    for i, (title, pages) in enumerate(PAGES.items()):
        out += box(48 + i * 376, 64, 352, 186, title, "app/templates", pages, BLUE)
    half = len(COMMON) // 2
    out.append(text(600, 284, "Shared: " + ", ".join(COMMON[:half]) + ",", 17))
    out.append(text(600, 308, ", ".join(COMMON[half:]), 17))

    # Tier 2: application
    t2 = 396
    out += tier(t2, T2H, "Tier 2: Application (Python Flask on Render)", VIOLET)
    out.append(arrow([(600, 336), (600, t2 + 48)], both=True))
    out.append(text(618, 374, "HTTPS requests and HTML pages", 18, True, anchor="start"))

    routes_y = t2 + 54
    routes_h = 62 + 5 * 27 + 30
    out += box(90, routes_y, 1070, routes_h, "C4 Routes", "app/routes.py", calls("routes"), VIOLET, 5)
    routes_bottom = routes_y + routes_h

    group_y = routes_bottom + 70
    row1_y = group_y + 18
    row2_y = row1_y + 244 + 20
    group_h = (row2_y + 190 + 18) - group_y
    out.append(rect(70, group_y, 1102, group_h, "none", VIOLET[1], 2, 14, "9 7"))
    titles = {"auth": "C5 Authentication", "complaints": "C6 Complaints",
              "workflow": "C7 Assign and status", "dashboard": "C8 Dashboard",
              "support": "C14 Support", "profile": "C15 Profile", "notices": "C16 Notifications"}
    for i, module in enumerate(SERVICES):
        x = 84 + i * 272
        out += box(x, row1_y, 258, 244, titles[module], f"app/{module}.py", calls(module), VIOLET)
        out.append(arrow([(x + 129, routes_bottom), (x + 129, row1_y - 2)]))
    for i, module in enumerate(EXTRA):
        x = 220 + i * 272  # centred under the gaps between the boxes above
        out += box(x, row2_y, 258, 190, titles[module], f"app/{module}.py", calls(module), VIOLET)
        out.append(arrow([(x + 129, routes_bottom), (x + 129, row2_y - 2)]))

    top = group_y + group_h
    shared_y = top + 44
    shared_h = 62 + 30 + 8 * 27
    out.append(arrow([(90, routes_y + routes_h // 2), (45, routes_y + routes_h // 2),
                      (45, shared_y + 106), (88, shared_y + 106)]))
    out.append(arrow([(310, top), (310, shared_y - 2)]))
    out.append(arrow([(865, top), (865, shared_y - 2)]))
    out.append(text(588, top + 30, "services use both (C16 only data)", 18, True))

    out += box(90, shared_y, 440, shared_h, "C9 Validation", "app/validation.py", calls("validation"), VIOLET)
    out += box(570, shared_y, 590, shared_h, "C10 Data access", "app/data.py", [], VIOLET)
    names = calls("data")
    columns = 3
    rows = -(-len(names) // columns)
    for i, name in enumerate(names):
        column, row = divmod(i, rows)
        out.append(text(570 + 590 / columns * (column + 0.5), shared_y + 88 + row * 24, name, 16))

    # Tier 3: data
    t3 = t2 + T2H + 54
    out += tier(t3, 380, "Tier 3: Data (PostgreSQL on Supabase)", GREEN)
    out.append(arrow([(600, t2 + T2H - 28), (600, t3 - 2)]))
    out.append(text(618, t3 - 22, "Parameterised SQL over SSL (from C10 only)", 18, True, anchor="start"))
    tables = [("C11 users", ["user_id, email", "password_hash, role"]),
              ("C12 complaints", ["student_id, assigned_to", "status, priority, other_detail"]),
              ("C13 status_history", ["complaint_id, changed_by", "new_status, staff_comment"]),
              ("C17 contact_messages", ["user_id, email, topic", "message, status"]),
              ("C18 user_profiles", ["degree, programme, semester", "student_number, phone, photo"]),
              ("C19 notifications", ["user_id, complaint_id", "message, is_read"])]
    for i, (title, columns) in enumerate(tables):
        out += box(48 + (i % 3) * 376, t3 + 64 + (i // 3) * 154, 352, 138, title, "database/schema.sql", columns, GREEN)
    return "".join(out) + "</svg>"


MONO = "DejaVu Sans Mono, Consolas, monospace"
SHOWN = {  # the functions printed in the short diagram; each one must exist in the code
    "routes": ["index", "register", "login", "logout", "submit_complaint", "my_complaints",
               "admin_complaints", "assign_complaint", "change_status", "dashboard", "my_profile", "contact"],
    "auth": ["register_user", "authenticate_user", "require_role", "delete_account"],
    "complaints": ["create_complaint", "list_student_complaints", "search_complaints"],
    "workflow": ["set_priority", "assign_technician", "update_status"],
    "dashboard": ["get_status_counts", "get_priority_counts"],
    "support": ["send_message", "list_messages", "set_status"],
    "profile": ["get_profile", "update_profile", "get_photo"],
    "notices": ["list_for", "unread_count", "mark_all_read"],
    "validation": ["validate_complaint", "validate_status", "validate_priority"],
    "data": ["get_connection", "insert_complaint", "fetch_complaints", "save_status_change"],
}


def plain_box(x, y, w, h, title, module=None, per_line=1, size=15, shown=None):
    """A black-and-white box: bold title and function names in monospace."""
    out = [rect(x, y, w, h, "#ffffff", "#000000", 2, 2), text(x + w / 2, y + 30, title, 20, True, "#000000")]
    names = shown if shown is not None else SHOWN.get(module, [])
    calls = [f"{n}()" for n in names]
    lines = [" ".join(calls[k:k + per_line]) for k in range(0, len(calls), per_line)]
    for n, line in enumerate(lines):
        out.append(f'<text x="{x + w / 2}" y="{y + 62 + n * 24}" font-size="{size}" fill="#000000" '
                   f'text-anchor="middle" font-family="{MONO}">{escape(line)}</text>')
    return out


def plain_frame(y, h, label):
    """The outline of one tier, with its heading."""
    return [rect(10, y, 1180, h, "#ffffff", "#000000", 2.5, 2), text(30, y + 34, label, 22, True, "#000000", "start")]


def draw_simple():
    """Return a black-and-white diagram with the components and a few functions each."""
    for module, names in SHOWN.items():
        missing = set(names) - set(read(module)[0])
        if missing:
            raise SystemExit(f"{module}.py has no {sorted(missing)}; update SHOWN in the diagram script.")
    width, height = 1200, 1255
    late = []
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'font-family="Arial, Helvetica, sans-serif">',
           '<defs><marker id="head" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" '
           'markerHeight="5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#000000"/>'
           '</marker></defs>', rect(0, 0, width, height, "#ffffff", "#ffffff", 0, 0)]

    def line(points, both=False):
        path = " ".join(f"{a},{b}" for a, b in points)
        start = ' marker-start="url(#head)"' if both else ""
        late.append(f'<polyline points="{path}" fill="none" stroke="#000000" stroke-width="2.5" '
                    f'marker-end="url(#head)"{start}/>')

    out += plain_frame(10, 160, "Tier 1: Presentation  |  web browser (HTML, CSS, JavaScript, Bootstrap)")
    pages = [("C1 Student pages", ["register.html, submit.html", "my_complaints.html"]),
             ("C2 Administrator pages", ["admin_list.html, assign.html", "dashboard.html"]),
             ("C3 Technician pages", ["assigned.html", "update_status.html"])]
    for k, (title, files) in enumerate(pages):
        x = 30 + k * 385
        out += plain_box(x, 62, 365, 100, title, shown=[])
        for n, f in enumerate(files):
            out.append(f'<text x="{x + 182}" y="{122 + n * 26}" font-size="15" text-anchor="middle" '
                       f'font-family="{MONO}">{escape(f)}</text>')
    line([(600, 170), (600, 240)], both=True)
    late.append(text(630, 212, "HTTPS request / response", 18, anchor="start", colour="#000000"))

    out += plain_frame(240, 730, "Tier 2: Application  |  Python Flask on Render")
    out += plain_box(30, 290, 1140, 116, "C4 Routes (controllers)", "routes", per_line=6)
    line([(600, 406), (600, 446)])
    out += [rect(30, 446, 1140, 340, "#ffffff", "#000000", 1.5, 2, "8 6"),
            text(46, 470, "Services", 17, True, "#000000", "start")]
    row1 = [("C5 Authentication", "auth"), ("C6 Complaint service", "complaints"),
            ("C7 Assignment, status", "workflow"), ("C8 Dashboard", "dashboard")]
    row2 = [("C14 Support", "support"), ("C15 Profile", "profile"), ("C16 Notifications", "notices")]
    for k, (title, module) in enumerate(row1):
        out += plain_box(46 + k * 278, 484, 262, 150, title, module, size=14)
    for k, (title, module) in enumerate(row2):
        out += plain_box(46 + k * 278, 648, 262, 126, title, module, size=14)
    line([(300, 786), (300, 830)])
    line([(900, 786), (900, 830)])
    out += plain_box(30, 830, 540, 110, "C9 Validation", "validation", per_line=2)
    out += plain_box(590, 830, 580, 110, "C10 Data access", "data", per_line=2)
    line([(880, 940), (880, 1040)], both=True)
    late.append(text(910, 1010, "Parameterised SQL (SSL)", 18, anchor="start", colour="#000000"))

    out += plain_frame(970, 270, "Tier 3: Data  |  PostgreSQL on Supabase")
    tables = ["C11 users", "C12 complaints", "C13 status_history",
              "C17 contact_messages", "C18 user_profiles", "C19 notifications"]
    for k, title in enumerate(tables):
        x, y = 30 + (k % 3) * 385, 1040 + (k // 3) * 96
        out += [rect(x, y, 365, 70, "#ffffff", "#000000", 2, 2), text(x + 182, y + 42, title, 20, colour="#000000")]
    return "".join(out + late) + "</svg>"


def render(svg, name, width, height):
    """Save one SVG drawing as a PNG in docs/images."""
    target = ROOT / "docs" / "images" / name
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=2)
        page.set_content(f'<body style="margin:0">{svg}</body>')
        page.screenshot(path=str(target))
        browser.close()
    print(target)


def main():
    """Write docs/images/architecture-v2.png and the shorter architecture-simple.png."""
    check_code()
    render(draw(), "architecture-v2.png", WIDTH, HEIGHT)
    render(draw_simple(), "architecture-simple.png", 1200, 1255)


if __name__ == "__main__":
    main()
