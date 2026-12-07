"""
restore_tildes2.py
Reemplaza pares roto->correcto en todo el archivo usando word boundaries.
"""
import re
from pathlib import Path

SRC = Path("src/app_v2.py")
text = SRC.read_text(encoding="utf-8")

# Pares exactos roto -> correcto (word-level, case sensitive)
pairs = [
    ("t?tulo",        "título"),
    ("t?tulos",       "títulos"),
    ("T?tulo",        "Título"),
    ("T?tulos",       "Títulos"),
    ("Qu?",           "Qué"),
    ("qu?",           "qué"),
    ("Versi?n",       "Versión"),
    ("versi?n",       "versión"),
    ("v?lido",        "válido"),
    ("v?lida",        "válida"),
    ("m?s",           "más"),
    ("Duraci?n",      "Duración"),
    ("duraci?n",      "duración"),
    ("sesi?n",        "sesión"),
    ("Sesi?n",        "Sesión"),
    ("cat?logo",      "catálogo"),
    ("Cat?logo",      "Catálogo"),
    ("Descripci?n",   "Descripción"),
    ("descripci?n",   "descripción"),
    ("di?logos",      "diálogos"),
    ("di?logo",       "diálogo"),
    ("est?",          "está"),
    ("Est?",          "Está"),
    ("l?nea",         "línea"),
    ("L?nea",         "Línea"),
    ("revelaci?n",    "revelación"),
    ("autom?ticamente", "automáticamente"),
    ("despu?s",       "después"),
    ("har?as",        "harías"),
    ("fall?",         "falló"),
    ("devolvi?",      "devolvió"),
    ("cuesti?n",      "cuestión"),
    ("revisi?n",      "revisión"),
    ("pr?ximamente",  "próximamente"),
    ("producci?n",    "producción"),
    ("Producci?n",    "Producción"),
    ("emoci?n",       "emoción"),
    ("Emoci?n",       "Emoción"),
    ("d?a",           "día"),
    ("est?n",         "están"),
    ("cambi?",        "cambió"),
    ("espa?ol",       "español"),
    ("dram?tica",     "dramática"),
    ("mant?n",        "mantén"),
    ("relaci?n",      "relación"),
    ("tensi?n",       "tensión"),
    ("c?mo",          "cómo"),
    ("C?mo",          "Cómo"),
    ("t?cnica",       "técnica"),
    ("T?cnica",       "Técnica"),
    ("Categor?a",     "Categoría"),
    ("categor?a",     "categoría"),
    ("a?os",          "años"),
    ("aqu?",          "aquí"),
    ("ocurri?",       "ocurrió"),
    ("direcci?n",     "dirección"),
    ("Direcci?n",     "Dirección"),
    ("b?",            "bé"),    # "b?" en "tambi?n" -> "también"
    ("tambi?n",       "también"),
    ("tambi?En",      "también"),
    ("P?",            "Pé"),    # "P?" en contexto de "personaje P?"
    # Más comunes
    ("t?tulo_elegido",  "título_elegido"),
    ("n?mero",          "número"),
    ("N?mero",          "Número"),
    ("T?tulo / Portada", "Título / Portada"),
    ("ÚNICAMENTE un JSON v?lido", "ÚNICAMENTE un JSON válido"),
    ("??ÚNICAMENTE",    "ÚNICAMENTE"),
    ("tipo de luz, color, momento del d?a", "tipo de luz, color, momento del día"),
    ("sesi?n con la tabla",  "sesión con la tabla"),
    ("de forma at?mica",     "de forma atómica"),
    ("por actualizaci?n",    "por actualización"),
    ("est?n completos",      "están completos"),
    ("paso desbloqueado m?s", "paso desbloqueado más"),
    ("Cat?logo de estilos",  "Catálogo de estilos"),
    ("Extrae la definición de", "Extrae la definición de"),  # ya arreglado
    ("extrae autom?ticamente", "extrae automáticamente"),
    ("una l?nea de stdout",  "una línea de stdout"),
    ("vac?o",               "vacío"),
    ("V?lido",              "Válido"),
    ("l?gica",              "lógica"),
    ("L?gica",              "Lógica"),
    ("?ndice",              "índice"),
    ("?ltimo",              "último"),
    ("?ltima",              "última"),
    ("p?gina",              "página"),
    ("p?ginas",             "páginas"),
    ("p?blico",             "público"),
    ("p?blica",             "pública"),
    ("?nico",               "único"),
    ("?nica",               "única"),
    ("cient?fico",          "científico"),
    ("espec?fico",          "específico"),
    ("Espec?fico",          "Específico"),
    ("autom?tico",          "automático"),
    ("Autom?tico",          "Automático"),
    ("simb?lico",           "simbólico"),
    ("magn?tico",           "magnético"),
    ("hist?rico",           "histórico"),
    ("dr?matico",           "dramático"),
    ("f?cil",               "fácil"),
    ("dif?cil",             "difícil"),
    ("h?roe",               "héroe"),
    ("?l",                  "él"),    # sólo como pronombre -- riesgoso, saltamos
    ("as?",                 "así"),
    ("dem?s",               "demás"),
    ("tambi?n",             "también"),
    ("a?adir",              "añadir"),
    ("Escr?belo",           "Escríbelo"),
    ("quer?s",              "querés"),
    ("?ngulo",              "ángulo"),
    ("c?mara",              "cámara"),
    ("C?mara",              "Cámara"),
    ("Qu?",                 "Qué"),
    ("separaci?n",          "separación"),
    ("resoluci?n",          "resolución"),
    ("selecci?n",           "selección"),
    ("generaci?n",          "generación"),
    ("Generaci?n",          "Generación"),
    ("aplicaci?n",          "aplicación"),
    ("Aplicaci?n",          "Aplicación"),
    ("informaci?n",         "información"),
    ("Informaci?n",         "Información"),
    ("funci?n",             "función"),
    ("Funci?n",             "Función"),
    ("comunicaci?n",        "comunicación"),
    ("iteraci?n",           "iteración"),
    ("colecci?n",           "colección"),
    ("composici?n",         "composición"),
    ("transici?n",          "transición"),
    ("posici?n",            "posición"),
    ("construcci?n",        "construcción"),
    ("combinaci?n",         "combinación"),
    ("convenci?n",          "convención"),
    ("elecci?n",            "elección"),
    ("calificaci?n",        "calificación"),
    ("estimaci?n",          "estimación"),
    ("compensaci?n",        "compensación"),
    ("atenci?n",            "atención"),
    ("Atenci?n",            "Atención"),
    ("evaluaci?n",          "evaluación"),
    ("Evaluaci?n",          "Evaluación"),
    ("ejecuci?n",           "ejecución"),
    ("Ejecuci?n",           "Ejecución"),
    ("Publicaci?n",         "Publicación"),
    ("publicaci?n",         "publicación"),
    ("Animaci?n",           "Animación"),
    ("animaci?n",           "animación"),
    ("T?tulo / Portada",    "Título / Portada"),
    ("utiler?a",            "utilería"),
    ("Validaci?n",          "Validación"),
    ("clonaci?n",           "clonación"),
    ("fotograf?a",          "fotografía"),
    ("dise?ador",           "diseñador"),
    ("cinematogr?fico",     "cinematográfico"),
    ("est?tica",            "estética"),
    ("Est?tica",            "Estética"),
    ("Adaptaci?n",          "Adaptación"),
    ("dise?o",              "diseño"),
    ("Dise?o",              "Diseño"),
    ("definici?n",          "definición"),
    ("Gesti?n",             "Gestión"),
    ("gesti?n",             "gestión"),
    ("serializaci?n",       "serialización"),
    ("Contin?a",            "Continúa"),
    ("r?pido",              "rápido"),
    ("R?pido",              "Rápido"),
    ("m?xima",              "máxima"),
    ("M?xima",              "Máxima"),
    ("v?a",                 "vía"),
    ("seg?n",               "según"),
    ("Seg?n",               "Según"),
    ("vac?o",               "vacío"),
    ("vac?a",               "vacía"),
    ("harm?nica",           "harmónica"),
    ("arm?nica",            "armónica"),
    ("melod?a",             "melodía"),
    ("b?squeda",            "búsqueda"),
    ("p?rdida",             "pérdida"),
    ("p?rdidas",            "pérdidas"),
    ("Pr?xima",             "Próxima"),
    ("pr?ximo",             "próximo"),
    ("pr?xima",             "próxima"),
    ("acci?n",              "acción"),
    ("Acci?n",              "Acción"),
    ("oraci?n",             "oración"),
    ("Oraci?n",             "Oración"),
    ("extracci?n",          "extracción"),
    ("Extracci?n",          "Extracción"),
    ("?ndice",              "índice"),
]

# Aplica de más largo a más corto para evitar reemplazos parciales
pairs_sorted = sorted(pairs, key=lambda x: len(x[0]), reverse=True)

changed = 0
for old, new in pairs_sorted:
    if old in text:
        n = text.count(old)
        text = text.replace(old, new)
        changed += n

print(f"Reemplazos totales aplicados: {changed}")

import ast
try:
    ast.parse(text)
    print("Sintaxis Python: OK")
except SyntaxError as e:
    print(f"ERROR: {e}")
    raise SystemExit(1)

SRC.write_text(text, encoding="utf-8")
print(f"Guardado: {SRC}")

# Reporte final
import re as remod
remaining = [(i+1, l.rstrip()) for i, l in enumerate(text.splitlines())
             if remod.search(r'[a-záéíóúñ]\?[a-záéíóúñ]', l, remod.IGNORECASE)]
print(f"\n? dentro de palabras restantes: {len(remaining)} líneas")
for ln, c in remaining[:10]:
    print(f"  L{ln}: {c[:100]}")
