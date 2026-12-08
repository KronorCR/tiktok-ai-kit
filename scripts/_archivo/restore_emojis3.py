"""
restore_emojis3.py -- Tercera pasada: reemplaza los ? (ASCII 0x3F) que quedaron.
Trabaja línea por línea con contexto.
"""
from pathlib import Path
import re

SRC = Path("src/app_v2.py")
lines = SRC.read_text(encoding="utf-8").splitlines(keepends=True)

PENCIL  = "\u270d\ufe0f"   # ✍️
CLAPPER = "\U0001f3ac"     # 🎬
PLAY    = "\u25b6\ufe0f"   # ▶️
ARROW_R = "\u2192"         # →
BULLET  = "\u2022"         # •
CHECK   = "\u2705"         # ✅
SPIN    = "\U0001f504"     # 🔄

# ----- Reemplazos por número de línea conocido -----
line_fixes = {
    393: '        "icono": "' + PENCIL + '",\n',    # Nueva historia
    417: '        "icono": "' + CLAPPER + '",\n',   # Remake
    441: '        "icono": "' + PLAY + '",\n',      # Segunda parte
    777: '_RE_SUBSTAGE = re.compile(r"\\b(L2|L3a|L6|L7a)\\s*[' + CHECK + SPIN + ']")\n',
}

for ln, new_line in line_fixes.items():
    lines[ln - 1] = new_line

# ----- Reemplazos globales por patrón (tildes en palabras españolas) -----
# Solo reemplaza dentro de strings y comentarios, no en identificadores Python
word_fixes = [
    # Palabras con tilde perdida como ?
    (r'seg\?n\b',          'según'),
    (r'Ejecuci\?n',        'Ejecución'),
    (r'v\?a\b',            'vía'),
    (r'r\?pido',           'rápido'),
    (r'm\?xima',           'máxima'),
    (r'Animaci\?n',        'Animación'),
    (r'Publicaci\?n',      'Publicación'),
    (r'Contin\?a',         'Continúa'),
    (r'fotograf\?a',       'fotografía'),
    (r'NICAMENTE',         'ÚNICAMENTE'),   # ??NICAMENTE -> ÚNICAMENTE
    (r'\?\?NICAMENTE',     'ÚNICAMENTE'),
    (r'c\?digo',           'código'),
    (r'n\?mero',           'número'),
    (r'oraci\?n',          'oración'),
    (r'acci\?n',           'acción'),
    (r'descripci\?n',      'descripción'),
    (r'f\?sica',           'física'),
    (r'expresi\?n',        'expresión'),
    (r'iluminaci\?n',      'iluminación'),
    (r'extracci\?n',       'extracción'),
    (r'cre\?ditos',        'créditos'),
    (r'gesti\?n',          'gestión'),
    (r'Gesti\?n',          'Gestión'),
    (r'serializaci\?n',    'serialización'),
    (r'definici\?n',       'definición'),
    (r'est\?tica',         'estética'),
    (r'Est\?tica',         'Estética'),
    (r'dise\?o',           'diseño'),
    (r'Dise\?o',           'Diseño'),
    (r'Adaptaci\?n',       'Adaptación'),
    (r'En est\?tica',      'En estética'),
    (r'quien ten\?a',      'quien tenía'),
    (r'cinematogr\?fico',  'cinematográfico'),
    (r'animaci\?n',        'animación'),
    (r'Animaci\?n',        'Animación'),
    (r'B1 \(r\?pido\)',    'B1 (rápido)'),
    (r'falla r\?pido',     'falla rápido'),
    (r'Publicaci\?n',      'Publicación'),
    (r'utiler\?a',         'utilería'),
    (r'Validaci\?n',       'Validación'),
    (r'clonaci\?n',        'clonación'),
    (r'T\?tulos',          'Títulos'),
    (r'generados\?',       'generados '),
    (r'listos\?',          'listos '),
    (r'ok\?',              'ok '),
    (r'esqueleto\?',       'esqueleto '),
    (r'(?<!\w)\?Cambiar',  '¿Cambiar'),
    (r'a\?adir',           'añadir'),
    (r'Escr\?belo',        'Escríbelo'),
    (r'(?<!\w)\?ngulo',    'ángulo'),
    (r'c\?mara',           'cámara'),
    (r'separaci\?n',       'separación'),
    (r'resoluci\?n',       'resolución'),
    (r'selecci\?n',        'selección'),
    (r'generaci\?n',       'generación'),
    (r'aplicaci\?n',       'aplicación'),
    (r'informaci\?n',      'información'),
    (r'plantilla \(si quer\?s',  'plantilla (si querés'),
    (r'funci\?n',          'función'),
    (r'comunicaci\?n',     'comunicación'),
    (r'iteraci\?n',        'iteración'),
    (r'versi\?n',          'versión'),
    (r'colecci\?n',        'colección'),
    (r'composici\?n',      'composición'),
    (r'transici\?n',       'transición'),
    (r'posici\?n',         'posición'),
    (r'construcci\?n',     'construcción'),
    (r'combinaci\?n',      'combinación'),
    (r'convenci\?n',       'convención'),
    (r'elecci\?n',         'elección'),
    (r'calificaci\?n',     'calificación'),
    (r'estimaci\?n',       'estimación'),
    (r'compensaci\?n',     'compensación'),
    (r'atenci\?n',         'atención'),
    (r'evaluaci\?n',       'evaluación'),
    (r'ejecuci\?n',        'ejecución'),
    # Flecha como ?
    (r' \? (el |la |un |una |\{)',   ' \u2192 \\1'),
]

text = "".join(lines)
for pattern, replacement in word_fixes:
    text = re.sub(pattern, replacement, text)

# Verifica sintaxis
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
remaining = [(i+1, l.rstrip()) for i, l in enumerate(text.splitlines())
             if re.search(r'[a-záéíóúñ]\?[a-záéíóúñ]', l, re.IGNORECASE)]
print(f"\n? dentro de palabras restantes: {len(remaining)} lineas")
for ln, c in remaining[:15]:
    print(f"  L{ln}: {c[:100]}")
