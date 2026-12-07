"""restore_tildes7.py -- última pasada definitiva."""
from pathlib import Path
import re

SRC = Path("src/app_v2.py")
text = SRC.read_text(encoding="utf-8")

ARROW_R = "\u2192"  # →

pairs = [
    # Línea 7437: texto de HTML interno
    # "por parte, 8 a 12 escenas. El fo" -> ya bien (el ? está fuera del fragment visible)
    # Línea 14789
    ("palabras\ufffd",   "palabras "),   # si hay FFFD
    # Líneas de títulos
    ("creer?s",         "creerás"),
    ("No creer?s",      "No creerás"),
    # Líneas de sugerencias
    ("autom?ticas",     "automáticas"),
    ("opci?n",          "opción"),
    ("Opci?n",          "Opción"),
    # Paso 8 con emojis perdidos
    ("Paso 8 ??????? Publicación y Exportaci?n de Kit Completo",
     f"Paso 8 {ARROW_R} Publicación y Exportación de Kit Completo"),
    ("Paso 8 ??????? Publicación y Exportaci?n",
     f"Paso 8 {ARROW_R} Publicación y Exportación"),
    ("# Secci?n 1 ??????? Resumen en 4 m?tricas",
     f"# Sección 1 {ARROW_R} Resumen en 4 métricas"),
    ("Exportaci?n",     "Exportación"),
    ("exportaci?n",     "exportación"),
    ("Secci?n",         "Sección"),
    ("secci?n",         "sección"),
    ("m?tricas",        "métricas"),
    ("métrica",         "métrica"),    # ya bien
    # Línea 7437 -- el ? está en un contexto numérico dentro de HTML
    # "8 a 12 escenas" -> el ? podría ser un carácter en "8?" -- revisar
]

changed = 0
for old, new in sorted(pairs, key=lambda x: len(x[0]), reverse=True):
    if old in text:
        n = text.count(old)
        text = text.replace(old, new)
        changed += n

print(f"Reemplazos aplicados: {changed}")

import ast
try:
    ast.parse(text)
    print("Sintaxis Python: OK")
except SyntaxError as e:
    print(f"ERROR: {e}")
    raise SystemExit(1)

SRC.write_text(text, encoding="utf-8")

remaining = [(i+1, l.rstrip()) for i, l in enumerate(text.splitlines())
             if re.search(r'[a-záéíóúñ]\?[a-záéíóúñ]', l, re.IGNORECASE)]
print(f"\n? dentro de palabras: {len(remaining)} líneas restantes")
for ln, c in remaining[:8]:
    print(f"  L{ln}: {c[:100]}")
