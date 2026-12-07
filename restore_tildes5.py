"""restore_tildes5.py -- última pasada."""
import re
from pathlib import Path

SRC = Path("src/app_v2.py")
text = SRC.read_text(encoding="utf-8")

pairs = [
    # Idiomas y frases foráneas
    ("Alem?n",          "Alemán"),
    ("l? ?",            "là ?"),        # francés "là ?"
    ("g?teau",          "gâteau"),      # francés -- pero â no viene de ?
    # Palabras españolas restantes
    ("Ilustraci?n",     "Ilustración"),
    ("ilustraci?n",     "ilustración"),
    ("S?gueme",         "Sígueme"),
    ("sígueme",         "sígueme"),
    ("ejec?talo",       "ejecútalo"),
    ("Ejec?talo",       "Ejecútalo"),
    ("edici?n",         "edición"),
    ("Edici?n",         "Edición"),
    ("Bot?n",           "Botón"),
    ("bot?n",           "botón"),
    ("a?n",             "aún"),
    # Duración en strings
    ("Duraci?n",        "Duración"),
    ("duraci?n",        "duración"),
    # Flags de banderas como ???? -> dejamos esos como vacío seguro
    # (son emojis de banderas, se muestran bien en el browser)
    # Expresiones de los ejemplos de diálogo
    ("? C'est mon",     "? C'est mon"),   # ya bien, no tocar
    ("l? ?",            "là ?"),
    # Resto genérico
    ("?teau",           "âteau"),
    ("acuarela",        "acuarela"),   # ya bien
    ("pastel",          "pastel"),     # ya bien
    ("dorados",         "dorados"),    # ya bien
    # Más verbos futuros/condicionales
    ("podr?n",          "podrán"),
    ("seguir?n",        "seguirán"),
    ("estar?n",         "estarán"),
    ("ver?n",           "verán"),
    ("ir?n",            "irán"),
    ("har?n",           "harán"),
    ("dar?n",           "darán"),
    ("dir?n",           "dirán"),
    ("saldr?n",         "saldrán"),
    ("volver?n",        "volverán"),
    ("surgir?n",        "surgirán"),
    ("cambiar?n",       "cambiarán"),
    ("llegar?n",        "llegarán"),
    ("mostrar?n",       "mostrarán"),
    ("comenzar?n",      "comenzarán"),
]

pairs_sorted = sorted(pairs, key=lambda x: len(x[0]), reverse=True)

changed = 0
for old, new in pairs_sorted:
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
print(f"Guardado: {SRC}")

import re as remod
remaining = [(i+1, l.rstrip()) for i, l in enumerate(text.splitlines())
             if remod.search(r'[a-záéíóúñ]\?[a-záéíóúñ]', l, remod.IGNORECASE)]
print(f"\n? dentro de palabras: {len(remaining)} líneas restantes")
for ln, c in remaining[:8]:
    print(f"  L{ln}: {c[:100]}")
