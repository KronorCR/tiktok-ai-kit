"""Borra funciones duplicadas de app_v2.py usando AST (por nombre, nivel módulo)."""
import ast
import sys
from pathlib import Path

NOMBRES = set(sys.argv[1].split(","))

p = Path("app_v2.py")
src = p.read_text(encoding="utf-8")
tree = ast.parse(src)
lines = src.splitlines(keepends=True)

spans = []
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name in NOMBRES:
        start = node.lineno - 1
        # decoradores: node.decorator_list[0].lineno si hay
        if node.decorator_list:
            start = node.decorator_list[0].lineno - 1
        end = node.end_lineno  # 1-based inclusive
        spans.append((start, end, node.name))

if not spans:
    print("nada que borrar:", sorted(NOMBRES))
    sys.exit(0)

borrar = set()
for start, end, name in spans:
    for i in range(start, end):
        borrar.add(i)

out = [l for i, l in enumerate(lines) if i not in borrar]
p.write_text("".join(out), encoding="utf-8")
print(f"borradas {len(spans)} funciones: {[n for _,_,n in spans]}")
