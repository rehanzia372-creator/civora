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
SHARED = ["validation", "data"]
PAGES = {
    "C1 Student pages": ["register.html", "submit.html", "my_complaints.html"],
    "C2 Administrator pages": ["admin_list.html", "assign.html", "dashboard.html"],
    "C3 Technician pages": ["assigned.html", "update_status.html"],
}
COMMON = ["home.html", "login.html", "complaint.html", "error.html", "base.html", "_macros.html"]
WIDTH, HEIGHT = 1200, 1412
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
    return functions, used & {"routes", *SERVICES, *SHARED}


def check_code():
    """Stop if the code no longer matches the shape that is drawn."""
    expected = {"routes": {*SERVICES, "validation"}, "validation": set(), "data": set()}
    expected.update({service: set(SHARED) for service in SERVICES})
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

    out += tier(14, 252, "Tier 1: Presentation (web browser: HTML, CSS, JavaScript, Bootstrap)", BLUE)
    for i, (title, pages) in enumerate(PAGES.items()):
        out += box(48 + i * 376, 64, 352, 156, title, "app/templates", pages, BLUE)
    out.append(text(600, 248, "Shared: " + ", ".join(COMMON), 17))

    out += tier(330, 794, "Tier 2: Application (Python Flask on Render)", VIOLET)
    out.append(arrow([(600, 268), (600, 378)], both=True))
    out.append(text(618, 308, "HTTPS requests and HTML pages", 18, True, anchor="start"))

    out += box(90, 380, 1070, 168, "C4 Routes", "app/routes.py", calls("routes"), VIOLET, 5)

    out.append(rect(70, 606, 1102, 276, "none", VIOLET[1], 2, 14, "9 7"))
    titles = {"auth": "C5 Authentication", "complaints": "C6 Complaints",
              "workflow": "C7 Assign and status", "dashboard": "C8 Dashboard"}
    for i, module in enumerate(SERVICES):
        x = 84 + i * 272
        out += box(x, 622, 258, 244, titles[module], f"app/{module}.py", calls(module), VIOLET)
        out.append(arrow([(x + 129, 548), (x + 129, 620)]))

    out.append(arrow([(90, 465), (45, 465), (45, 1014), (88, 1014)]))
    out.append(arrow([(310, 882), (310, 918)]))
    out.append(arrow([(865, 882), (865, 918)]))
    out.append(text(588, 907, "every service uses both", 18, True))

    out += box(90, 920, 440, 188, "C9 Validation", "app/validation.py", calls("validation"), VIOLET)
    out += box(570, 920, 590, 188, "C10 Data access", "app/data.py", [], VIOLET)
    names = calls("data")
    rows = -(-len(names) // 3)
    for i, name in enumerate(names):
        column, row = divmod(i, rows)
        out.append(text(570 + 590 / 3 * (column + 0.5), 1006 + row * 23, name, 18))

    out += tier(1172, 226, "Tier 3: Data (PostgreSQL on Supabase)", GREEN)
    out.append(arrow([(600, 1124), (600, 1170)]))
    out.append(text(618, 1154, "Parameterised SQL over SSL (from C10 only)", 18, True, anchor="start"))
    tables = [("C11 users", ["user_id, email", "password_hash, role"]),
              ("C12 complaints", ["student_id, assigned_to", "status, priority"]),
              ("C13 status_history", ["complaint_id, changed_by", "new_status, staff_comment"])]
    for i, (title, columns) in enumerate(tables):
        out += box(48 + i * 376, 1234, 352, 142, title, "database/schema.sql", columns, GREEN)
    return "".join(out) + "</svg>"


def main():
    """Write docs/images/architecture-v2.png."""
    check_code()
    target = ROOT / "docs" / "images" / "architecture-v2.png"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=2)
        page.set_content(f'<body style="margin:0">{draw()}</body>')
        page.screenshot(path=str(target))
        browser.close()
    print(target)


if __name__ == "__main__":
    main()
