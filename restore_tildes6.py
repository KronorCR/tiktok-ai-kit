"""restore_tildes6.py -- pasada final 6, últimas 15 líneas."""
from pathlib import Path

SRC = Path("src/app_v2.py")
text = SRC.read_text(encoding="utf-8")

pairs = [
    ("cr?alos",         "créalos"),
    ("pi?a",            "piña"),
    ("t?rminos",        "términos"),
    ("a?ade",           "añade"),
    ("Revisi?n",        "Revisión"),
    ("retenci?n",       "retención"),
    # HTML en widget (l7437)
    ("por parte, 8",    "por parte, 8"),  # ya bien, no hay ? ahí
    # Verificar la línea real
]

# Mira exactamente la línea 7437 y las otras
lines = text.splitlines(keepends=True)
for ln in [7437, 11741, 12865, 13569, 15625, 16285, 17005]:
    if ln <= len(lines):
        print(f"L{ln}: {repr(lines[ln-1].rstrip()[:120])}")

changed = 0
for old, new in sorted(pairs, key=lambda x: len(x[0]), reverse=True):
    if old in text:
        n = text.count(old)
        text = text.replace(old, new)
        changed += n

print(f"\nReemplazos aplicados: {changed}")

import ast
try:
    ast.parse(text)
    print("Sintaxis Python: OK")
except SyntaxError as e:
    print(f"ERROR: {e}")
    raise SystemExit(1)

SRC.write_text(text, encoding="utf-8")

import re
remaining = [(i+1, l.rstrip()) for i, l in enumerate(text.splitlines())
             if re.search(r'[a-záéíóúñ]\?[a-záéíóúñ]', l, re.IGNORECASE)]
print(f"\n? dentro de palabras: {len(remaining)} líneas restantes")
for ln2, c in remaining[:8]:
    print(f"  L{ln2}: {c[:100]}")
