"""NFR08: the tiers stay separate. Also checks the planned function names exist."""
import ast
import importlib
import re
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parent.parent / "app"


def imports(module):
    tree = ast.parse((APP / f"{module}.py").read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.update([node.module, *(f"{node.module}.{a.name}" for a in node.names)])
    return names


def test_tc_n01_only_data_module_uses_the_database_driver():
    for path in APP.glob("*.py"):
        if path.stem != "data":
            assert not any(n.startswith("psycopg") for n in imports(path.stem)), path.name


def test_tc_n02_routes_do_not_reach_the_data_layer():
    assert "app.data" not in imports("routes")


@pytest.mark.parametrize("module", ["complaints", "workflow", "dashboard", "validation", "data"])
def test_tc_n03_lower_layers_do_not_depend_on_flask(module):
    assert not any(n.startswith("flask") or n == "app.routes" for n in imports(module))


@pytest.mark.parametrize("module, names", [
    ("routes", "register login logout submit_complaint my_complaints admin_complaints assign_complaint change_status dashboard"),
    ("auth", "register_user authenticate_user require_role"),
    ("complaints", "create_complaint list_student_complaints search_complaints"),
    ("workflow", "set_priority assign_technician update_status"),
    ("dashboard", "get_status_counts get_priority_counts"),
    ("validation", "validate_complaint validate_status validate_priority"),
    ("data", "get_connection insert_complaint fetch_complaints save_status_change"),
])
def test_tc_n04_functions_named_in_the_design_exist(module, names):
    loaded = importlib.import_module(f"app.{module}")
    assert all(callable(getattr(loaded, name)) for name in names.split())


def test_tc_n05_every_function_has_a_docstring():
    missing = [f"{p.name}:{n.name}" for p in APP.glob("*.py")
               for n in ast.walk(ast.parse(p.read_text(encoding="utf-8")))
               if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and not ast.get_docstring(n)]
    assert missing == []


def test_tc_n06_own_styles_do_not_redefine_bootstrap_heading_classes():
    """Regression: dashboard bar classes .h0 to .h10 once resized every .h3 heading."""
    css = (APP / "static" / "css" / "app.css").read_text(encoding="utf-8")
    assert not re.search(r"(^|[\s,}])\.h[1-6]\b", css)


def test_tc_n07_every_test_id_in_the_plan_has_a_test():
    """Traceability: docs/TEST_PLAN.md and the test files agree."""
    root = APP.parent
    plan = (root / "docs" / "TEST_PLAN.md").read_text(encoding="utf-8")
    planned = set()
    for prefix, first, last in re.findall(r"TC-([A-Z]+)(\d+)(?: to TC-[A-Z]+(\d+))?", plan):
        planned.update((prefix, n) for n in range(int(first), int(last or first) + 1))
    code = "".join(p.read_text(encoding="utf-8") for p in (root / "tests").rglob("test_*.py"))
    found = {(p.upper(), int(n)) for p, n in re.findall(r"[Tt][Cc][-_]([A-Za-z]+)(\d+)", code)}
    assert sorted(planned - found) == []
