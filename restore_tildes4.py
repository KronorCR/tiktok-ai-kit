"""restore_tildes4.py -- pasada final para los 34 restantes más complejos."""
import re
from pathlib import Path

SRC = Path("src/app_v2.py")
text = SRC.read_text(encoding="utf-8")

ARROW_R = "\u2192"  # →

pairs = [
    # De los 34 restantes
    ("p?rrafo",         "párrafo"),
    ("v?vido",          "vívido"),
    ("ID????NTICA",     "IDÉNTICA"),
    ("NTICA a la tesis indicada ??????? c?piala", "NTICA a la tesis indicada — cópiala"),
    ("c?piala",         "cópiala"),
    ("Instrucci?n",     "Instrucción"),
    ("instrucci?n",     "instrucción"),
    ("?Podr?n",         "¿Podrán"),
    ("Podr?n",          "Podrán"),
    ("situaci?n",       "situación"),
    ("Situaci?n",       "Situación"),
    ("?qu?",            "¿qué"),
    ("reanudaci?n",     "reanudación"),
    ("Reanudaci?n",     "Reanudación"),
    ("esp?a",           "espía"),
    ("Esp?a",           "Espía"),
    # Flags de idioma (emojis de banderas + nombre de idioma)
    ("Espa?ol",         "Español"),
    ("Ingl?s",          "Inglés"),
    ("Franc?s",         "Francés"),
    ("s?rieux",         "sérieux"),    # francés
    # Signos de interrogación de apertura (¿) como ?
    ("? ?Neta",         "🤔 ¡Neta"),
    ("? Bro",           "😂 Bro"),
    ("? T'es",          "😅 T'es"),
    # Resto de tildes simples
    ("p?blico",         "público"),
    ("p?blica",         "pública"),
    ("?nico",           "único"),
    ("?nica",           "única"),
    ("?ltimo",          "último"),
    ("?ltima",          "última"),
    ("?ndice",          "índice"),
    ("as?",             "así"),
    ("As?",             "Así"),
    ("dem?s",           "demás"),
    ("hab?a",           "había"),
    ("hab?an",          "habían"),
    ("deber?a",         "debería"),
    ("deber?an",        "deberían"),
    ("podr?a",          "podría"),
    ("podr?an",         "podrían"),
    ("estar?a",         "estaría"),
    ("ser?an",          "serían"),
    ("tendr?a",         "tendría"),
    ("tendr?an",        "tendrían"),
    ("habr?a",          "habría"),
    ("habr?an",         "habrían"),
    ("estar?an",        "estarían"),
    ("podr?",           "pudo"),    # cuidado -- podría ser "podrá" también
    ("podr?n",          "podrán"),
    ("Podr?a",          "Podría"),
    ("podr?a",          "podría"),
    ("ser?a",           "sería"),
    ("Ser?a",           "Sería"),
    ("habr?",           "habrá"),
    ("estar?",          "estará"),
    ("estar?n",         "estarán"),
    ("volver?",         "volverá"),
    ("volver?n",        "volverán"),
    ("surgir?",         "surgirá"),
    ("surgir?n",        "surgirán"),
    ("cambar?",         "cambiará"),
    ("cambiar?",        "cambiará"),
    ("cambiar?n",       "cambiarán"),
    ("llegar?",         "llegará"),
    ("llegar?n",        "llegarán"),
    ("ocurrir?",        "ocurrirá"),
    ("mostrar?",        "mostrará"),
    ("mostrar?n",       "mostrarán"),
    ("empezar?",        "empezará"),
    ("comenzar?",       "comenzará"),
    ("seguir?",         "seguirá"),
    ("continuar?",      "continuará"),
    ("ver?",            "verá"),
    ("ver?n",           "verán"),
    ("ir?",             "irá"),
    ("ir?n",            "irán"),
    ("har?",            "hará"),
    ("har?n",           "harán"),
    ("dar?",            "dará"),
    ("dar?n",           "darán"),
    ("decir?",          "dirá"),
    ("dir?",            "dirá"),
    ("dir?n",           "dirán"),
    ("saldr?",          "saldrá"),
    ("saldr?n",         "saldrán"),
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
for ln, c in remaining[:10]:
    print(f"  L{ln}: {c[:100]}")
