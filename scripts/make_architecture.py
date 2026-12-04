"""Reverse engineer the architecture diagram from the code in app/.

Components are the modules; arrows are their real imports; the names listed are
their public functions. Needs Graphviz (the ``dot`` command).
Run from the project root: python scripts/make_architecture.py
"""
import ast
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPONENTS = {
    "routes": "C4 Routes", "auth": "C5 Authentication", "complaints": "C6 Complaint service",
    "workflow": "C7 Assignment and status", "dashboard": "C8 Dashboard service",
    "validation": "C9 Validation", "data": "C10 Data access",
}
HELPERS = {"not_allowed", "not_found", "flash_all", "go_home"}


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
    return functions, sorted(used & set(COMPONENTS))


def node(name, title, lines):
    """One boxed component in Graphviz syntax."""
    body = "\\n".join(lines)
    return f'{name} [label="{title}\\n\\n{body}"];'


def wrap(names, per_line):
    """Group function names into short lines."""
    return ["  ".join(f"{n}()" for n in names[i:i + per_line]) for i in range(0, len(names), per_line)]


def main():
    """Write docs/images/architecture.png."""
    templates = sorted(p.name for p in (ROOT / "app" / "templates").glob("*.html"))
    pages = [t for t in templates if not t.startswith("_")]
    out = ['digraph civora {', 'rankdir=TB; nodesep=0.18; ranksep=0.45; dpi=200;',
           'node [shape=box, fontname="Helvetica", fontsize=11];',
           'edge [arrowsize=0.7]; graph [fontname="Helvetica", fontsize=12, labeljust=l];',
           'subgraph cluster_1 { label="Tier 1: Presentation (C1 to C3), browser: HTML, CSS, JavaScript, Bootstrap";',
           node("pages", "Templates and static files",
                ["  ".join(pages[i:i + 6]) for i in range(0, len(pages), 6)] + ["app.css  app.js  theme-init.js"]),
           '}', 'subgraph cluster_2 { label="Tier 2: Application, Python Flask on Render";']
    edges = ['pages -> routes [label=" HTTPS", fontsize=10, dir=both];']
    for module, title in COMPONENTS.items():
        functions, used = read(module)
        per_line = {"routes": 4, "data": 3}.get(module, 1)
        out.append(node(module, title, wrap(functions, per_line)))
        edges += [f"{module} -> {target};" for target in used]
    out += ['{rank=same; auth; complaints; workflow; dashboard;}', '}',
            'subgraph cluster_3 { label="Tier 3: Data, PostgreSQL on Supabase";',
            node("db", "C11 users     C12 complaints     C13 status_history", ["database/schema.sql"]), '}']
    edges.append('data -> db [label=" parameterised SQL over SSL", fontsize=10];')
    target = ROOT / "docs" / "images" / "architecture.png"
    subprocess.run(["dot", "-Tpng", "-o", str(target)], input="\n".join(out + edges + ["}"]),
                   text=True, check=True)
    print(target)


if __name__ == "__main__":
    main()
