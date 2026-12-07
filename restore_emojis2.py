"""
restore_emojis2.py -- Segunda pasada: iconos de _ESTILOS_NARRATIVOS, tildes y flechas.
"""
from pathlib import Path

SRC = Path("src/app_v2.py")
text = SRC.read_text(encoding="utf-8")

# Caracteres por nombre para legibilidad
PENCIL      = "\u270d\ufe0f"   # ✍️
CLAPPER     = "\U0001f3ac"     # 🎬
PLAY        = "\u25b6\ufe0f"   # ▶️
ARROW_R     = "\u2192"         # →
BULLET      = "\u2022"         # •
CHECK       = "\u2705"         # ✅
SPIN        = "\U0001f504"     # 🔄
FFFD        = "\ufffd"         # caracter de reemplazo

fixes = [
    # --- _ESTILOS_NARRATIVOS: 3 iconos por contexto de titulo ---
    (
        '"titulo": "Nueva historia",\n\n\n\n        "icono": "' + FFFD*4 + '",',
        f'"titulo": "Nueva historia",\n\n\n\n        "icono": "{PENCIL}",'
    ),
    (
        '"titulo": "Remake",\n\n\n\n        "icono": "' + FFFD*4 + '",',
        f'"titulo": "Remake",\n\n\n\n        "icono": "{CLAPPER}",'
    ),
    (
        '"titulo": "Segunda parte",\n\n\n\n        "icono": "' + FFFD*7 + '",',
        f'"titulo": "Segunda parte",\n\n\n\n        "icono": "{PLAY}",'
    ),

    # --- Regex substage ---
    (
        'r"\\b(L2|L3a|L6|L7a)\\s*[' + FFFD*12 + ']"',
        'r"\\b(L2|L3a|L6|L7a)\\s*[' + CHECK + SPIN + ']"'
    ),

    # --- Tildes sueltas (el ciclo cp1252 no las atrapó porque estaban en ASCII ?) ---
    ("definici\ufffd n de",       "definición de"),
    ("est\ufffd tica visual",     "estética visual"),
    ("dise\ufffd o ",             "diseño "),
    ("Adaptaci\ufffd n fiel",     "Adaptación fiel"),
    ("En est\ufffd tica",         "En estética"),
    ("quien ten\ufffd a el",      "quien tenía el"),
    ("cinematogr\ufffd fico 3D",  "cinematográfico 3D"),
    ("fotograf\ufffd a y dise\ufffd ador",  "fotografía y diseñador"),
    ("animaci\ufffd n 3D",        "animación 3D"),
    ("animaci\ufffd n experto",   "animación experto"),

    # Tildes simples sin espacio (el ? es U+003F ASCII)
    ("definici?n de",       "definición de"),
    ("est?tica visual",     "estética visual"),
    ("dise?o ",             "diseño "),
    ("Adaptaci?n fiel",     "Adaptación fiel"),
    ("En est?tica",         "En estética"),
    ("quien ten?a el",      "quien tenía el"),
    ("cinematogr?fico 3D",  "cinematográfico 3D"),
    ("fotograf?a y dise?ador", "fotografía y diseñador"),
    ("animaci?n 3D",        "animación 3D"),
    ("animaci?n experto",   "animación experto"),
    ("animaci?n {estilo_nombre}",   "animación {estilo_nombre}"),

    # Flechas perdidas como ?
    ("Adaptaci?n fiel \ufffd {estilo_nombre}",  f"Adaptación fiel {ARROW_R} {{estilo_nombre}}"),
    ("Giro del mecanismo \ufffd {estilo_nombre}", f"Giro del mecanismo {ARROW_R} {{estilo_nombre}}"),
    ("Cambio de regla \ufffd {estilo_nombre}",   f"Cambio de regla {ARROW_R} {{estilo_nombre}}"),
    ("Adaptaci?n fiel ? {estilo_nombre}",  f"Adaptación fiel {ARROW_R} {{estilo_nombre}}"),
    ("Giro del mecanismo ? {estilo_nombre}", f"Giro del mecanismo {ARROW_R} {{estilo_nombre}}"),
    ("Cambio de regla ? {estilo_nombre}",   f"Cambio de regla {ARROW_R} {{estilo_nombre}}"),

    # Bullet en caption (? entre modos)
    ('**{modo_titulo}** \ufffd Estilo visual:',  f'**{{modo_titulo}}** {BULLET} Estilo visual:'),
    ('**{modo_titulo}** ? Estilo visual:',  f'**{{modo_titulo}}** {BULLET} Estilo visual:'),

    # Icono default sin estilo
    ('proyecto.get("estilo_id") or "' + FFFD*7 + '"',  f'proyecto.get("estilo_id") or "{CLAPPER}"'),
    ('proyecto.get("estilo_id") or "' + FFFD*4 + '"',  f'proyecto.get("estilo_id") or "{CLAPPER}"'),
    ('proyecto.get("estilo_id") or "???????"',          f'proyecto.get("estilo_id") or "{CLAPPER}"'),
    ('proyecto.get("estilo_id") or "????"',             f'proyecto.get("estilo_id") or "{CLAPPER}"'),
]

changed = 0
not_found = []
for old, new in fixes:
    if old in text:
        text = text.replace(old, new, 1)
        changed += 1
    else:
        not_found.append(old)

print(f"Aplicados: {changed}/{len(fixes)}")
if not_found:
    print(f"No encontrados ({len(not_found)}):")
    for s in not_found:
        print(f"  {repr(s[:70])}")

import ast
try:
    ast.parse(text)
    print("Sintaxis Python: OK")
except SyntaxError as e:
    print(f"ERROR de sintaxis: {e}")
    raise SystemExit(1)

SRC.write_text(text, encoding="utf-8")
print(f"Guardado: {SRC}")

# Reporte final
import re
remaining = [(i+1, l.rstrip()) for i, l in enumerate(text.splitlines())
             if "\ufffd" in l or ("?" in l and re.search(r'[a-z]\?[a-z]', l))]
if remaining:
    print(f"\n? / FFFD restantes ({len(remaining)} lineas):")
    for ln, c in remaining[:15]:
        print(f"  L{ln}: {c[:100]}")
else:
    print("\nEncoding completamente limpio ✓")
