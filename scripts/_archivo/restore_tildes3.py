"""restore_tildes3.py -- pasada final para los 46 restantes."""
import re
from pathlib import Path

SRC = Path("src/app_v2.py")
text = SRC.read_text(encoding="utf-8")

ARROW_R = "\u2192"  # →

pairs = [
    ("le?do",           "leído"),
    ("le?da",           "leída"),
    ("m?x",             "máx"),
    ("extra?do",        "extraído"),
    ("ra?z",            "raíz"),
    ("Unificaci?n",     "Unificación"),
    ("unificaci?n",     "unificación"),
    ("super?",          "superó"),
    ("l?mite",          "límite"),
    ("ni?o",            "niño"),
    ("ni?a",            "niña"),
    ("c?ncer",          "cáncer"),
    ("ser?a",           "sería"),
    ("Ser?a",           "Sería"),
    ("peque?o",         "pequeño"),
    ("peque?a",         "pequeña"),
    ("tatuadas que lo apoyan ??????? misma",
     "tatuadas que lo apoyan — misma"),
    ("misma condici?n",   "misma condición"),
    ("Mant?n",           "Mantén"),
    ("condici?n diferente", "condición diferente"),
    # Flechas como ??????? en f-strings de historia
    ("Cambio de regla ??????? el mismo",    f"Cambio de regla {ARROW_R} el mismo"),
    ("condici?n",       "condición"),
    ("Condici?n",       "Condición"),
    # Otros ?
    ("fotogr?ficos",    "fotográficos"),
    ("fotograma",       "fotograma"),   # no tiene tilde, ya bien
    ("descripci?n",     "descripción"),
    ("f?cil",           "fácil"),
    ("Dif?cil",         "Difícil"),
    ("dif?cil",         "difícil"),
    ("caracter?stica",  "característica"),
    ("caracter?sticas", "características"),
    ("Caracter?stica",  "Característica"),
    ("autom?tico",      "automático"),
    ("est?tico",        "estático"),
    ("Est?tico",        "Estático"),
    ("hist?rico",       "histórico"),
    ("simb?lico",       "simbólico"),
    ("simb?lica",       "simbólica"),
    ("cient?fico",      "científico"),
    ("espec?fico",      "específico"),
    ("Espec?fico",      "Específico"),
    ("cr?tico",         "crítico"),
    ("Cr?tico",         "Crítico"),
    ("din?mico",        "dinámico"),
    ("din?mica",        "dinámica"),
    ("ic?nico",         "icónico"),
    ("ic?nica",         "icónica"),
    ("m?nimo",          "mínimo"),
    ("m?nima",          "mínima"),
    ("M?nimo",          "Mínimo"),
    ("M?nima",          "Mínima"),
    ("m?ximo",          "máximo"),
    ("m?xima",          "máxima"),
    ("M?ximo",          "Máximo"),
    ("M?xima",          "Máxima"),
    ("h?roe",           "héroe"),
    ("h?roes",          "héroes"),
    ("fant?stico",      "fantástico"),
    ("Fant?stico",      "Fantástico"),
    ("dram?tico",       "dramático"),
    ("dram?tica",       "dramática"),
    ("energ?a",         "energía"),
    ("Energ?a",         "Energía"),
    ("melod?a",         "melodía"),
    ("Melod?a",         "Melodía"),
    ("armon?a",         "armonía"),
    ("alegr?a",         "alegría"),
    ("Alegr?a",         "Alegría"),
    ("mirada f?ja",     "mirada fija"),  # fija no tiene tilde
    ("b?squeda",        "búsqueda"),
    ("f?sico",          "físico"),
    ("f?sica",          "física"),
    ("?poca",           "época"),
    ("?pico",           "épico"),
    ("?pica",           "épica"),
    ("?ndice",          "índice"),
    ("l?gico",          "lógico"),
    ("l?gica",          "lógica"),
    ("cr?tica",         "crítica"),
    ("din?micamente",   "dinámicamente"),
    ("aut?ntico",       "auténtico"),
    ("aut?ntica",       "auténtica"),
    ("autom?ticamente", "automáticamente"),
    ("tem?tico",        "temático"),
    ("tem?tica",        "temática"),
    ("cr?ticas",        "críticas"),
    ("est?ticas",       "estéticas"),
    ("cin?matico",      "cinematico"),
    ("gr?fico",         "gráfico"),
    ("gr?fica",         "gráfica"),
    ("Gr?fico",         "Gráfico"),
    ("Gr?fica",         "Gráfica"),
    ("org?nico",        "orgánico"),
    ("org?nica",        "orgánica"),
    ("ant?gono",        "antógono"),  # err -- no existe
    # Verbos irregulares pasados
    ("ocurri?",         "ocurrió"),
    ("surgir?",         "surgirá"),
    ("volver?",         "volverá"),
    ("decidi?",         "decidió"),
    ("eligi?",          "eligió"),
    ("consigui?",       "consiguió"),
    ("obtuvo",          "obtuvo"),   # ya bien
    ("envi?",           "envió"),
    ("recibi?",         "recibió"),
    ("complet?",        "completó"),
    ("ejecut?",         "ejecutó"),
    ("guard?",          "guardó"),
    ("fall?",           "falló"),
    ("inici?",          "inició"),
    ("termin?",         "terminó"),
    ("genero",          "generó"),
    ("gener?",          "generó"),
    ("encontr?",        "encontró"),
    ("cre?",            "creó"),
    ("actualiz?",       "actualizó"),
    # Misc
    ("?",               "¿"),   # NO -- demasiado agresivo, saltamos
]

# Quita el último par (demasiado agresivo)
pairs = [(o, n) for o, n in pairs if o != "?"]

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
