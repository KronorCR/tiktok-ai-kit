"""
restore_emojis.py
Reemplaza los bloques de emojis perdidos (?????) con emojis correctos,
usando sustitución exacta de línea por línea para no tocar nada más.
"""
from pathlib import Path

SRC = Path("src/app_v2.py")
text = SRC.read_text(encoding="utf-8")

# Mapa: texto exacto roto -> texto corregido
# Ordenado de más específico a más genérico para evitar solapamientos
replacements = [
    # _CATEGORIA_PALETAS (paletas visuales)
    ('"Realistas": ("#1E293B", "#3B82F6", "????"),',
     '"Realistas": ("#1E293B", "#3B82F6", "🎬"),'),

    ('"Humanos animados": ("#312E81", "#EC4899", "????"),',
     '"Humanos animados": ("#312E81", "#EC4899", "🎭"),'),

    ('"Caricatura Pixar con cabeza de objeto": ("#7C2D12", "#F59E0B", "???????"),',
     '"Caricatura Pixar con cabeza de objeto": ("#7C2D12", "#F59E0B", "🎪"),'),

    ('"Fant?stico": ("#064E3B", "#10B981", "???????"),',
     '"Fantástico": ("#064E3B", "#10B981", "✨"),'),

    ('"Personalizado": ("#374151", "#8B5CF6", "?????????"),',
     '"Personalizado": ("#374151", "#8B5CF6", "🎨"),'),

    # _ESTILO_ICONOS (iconos por estilo)
    ('"original": "??????",',       '"original": "🎬",'),
    ('"pelicula_realista": "????",', '"pelicula_realista": "🎥",'),
    ('"hiperrealista": "??????",',   '"hiperrealista": "📸",'),
    ('"humano_pixar": "??????",',    '"humano_pixar": "🎭",'),
    ('"cartoon_exagerado": "??????",', '"cartoon_exagerado": "🎪",'),
    ('"cuento_de_hadas": "????",',   '"cuento_de_hadas": "🧚",'),
    ('"encanto": "?????",',          '"encanto": "🌺",'),
    ('"fruta_disney": "??????",',    '"fruta_disney": "🍎",'),
    ('"fruta_humana": "?????",',     '"fruta_humana": "🍊",'),
    ('"animales_marinos": "???????",', '"animales_marinos": "🐠",'),
    ('"piedra_preciosa": "??????",', '"piedra_preciosa": "💎",'),
    ('"glamour": "????",',           '"glamour": "✨",'),
    ('"bubble_tea": "??????",',      '"bubble_tea": "🧋",'),
    ('"cafe_gourmet": "??????",',    '"cafe_gourmet": "☕",'),
    ('"monstruos_tiernos": "??????",', '"monstruos_tiernos": "👾",'),
    ('"bebes_dragon": "?????",',     '"bebes_dragon": "🐉",'),
    ('"elementales": "??????",',     '"elementales": "🌊",'),
    ('"robots_vintage": "??????",',  '"robots_vintage": "🤖",'),
    ('"estilo_propio": "?????????",', '"estilo_propio": "🎨",'),

    # ESTILOS_NARRATIVOS (iconos por tipo de narrativa)
    # original = crear desde cero, remake = recrear, segunda_parte = continuar
    ('"original": {\n        "titulo": "Original",\n        "icono": "????",',
     '"original": {\n        "titulo": "Original",\n        "icono": "✍️",'),

    ('"remake": {\n        "titulo": "Remake",\n        "icono": "????",',
     '"remake": {\n        "titulo": "Remake",\n        "icono": "🎬",'),

    ('"segunda_parte": {\n        "titulo": "Segunda parte",\n        "icono": "???????",',
     '"segunda_parte": {\n        "titulo": "Segunda parte",\n        "icono": "▶️",'),

    # Variante sin saltos de linea (por si el archivo tiene CRLF)
    ('"icono": "????",\n        "descripcion": "Crea un guion original',
     '"icono": "✍️",\n        "descripcion": "Crea un guion original'),
    ('"icono": "????",\n        "descripcion": "Recrea un video existente',
     '"icono": "🎬",\n        "descripcion": "Recrea un video existente'),
    ('"icono": "???????",\n        "descripcion": "Contin',
     '"icono": "▶️",\n        "descripcion": "Contin'),

    # _SUBSTAGE_INFO: texto de progreso con emojis
    ('"Generando esqueleto????? (L2 ??????)"',
     '"Generando esqueleto ✍️ (L2 🔄)"'),

    ('"Personajes y utiler?a listos????? (L3a ??????)"',
     '"Personajes y utilería listos ✅ (L3a 🔄)"'),

    ('"Validaci?n anti-clonaci?n ok????? (L6 ??????)"',
     '"Validación anti-clonación ok ✅ (L6 🔄)"'),

    ('"T?tulos y portada generados????? (L7a ??????)"',
     '"Títulos y portada generados ✅ (L7a 🔄)"'),

    # Regex del substage
    ('r"\b(L2|L3a|L6|L7a)\s*[????????????]"',
     'r"\\b(L2|L3a|L6|L7a)\\s*[✅🔄]"'),

    # Icono default en varios lugares
    ('icono_cat = _CATEGORIA_PALETAS.get(categoria, ("#1F2937", "#3B82F6", "????")',
     'icono_cat = _CATEGORIA_PALETAS.get(categoria, ("#1F2937", "#3B82F6", "🎬")',),

    ('icono: str = "??????",',      'icono: str = "🎬",'),

    ('icono_estilo = _ESTILO_ICONOS.get(str(estilo_data.get("id") or ""), "??????")',
     'icono_estilo = _ESTILO_ICONOS.get(str(estilo_data.get("id") or ""), "🎨")',),

    ('_render_placeholder_visual(nombre_esc, estilo_data, icono="??????????", altura_px=19',
     '_render_placeholder_visual(nombre_esc, estilo_data, icono="🎬", altura_px=19',),

    ('estilo_icono = _ESTILO_ICONOS.get(str(proyecto.get("estilo_id") or ""), "????")',
     'estilo_icono = _ESTILO_ICONOS.get(str(proyecto.get("estilo_id") or ""), "🎨")',),

    # Tildes perdidas (? en medio de palabra española)
    ('Gesti?n de estado del proyecto y serializaci?n JSON / SQLite',
     'Gestión de estado del proyecto y serialización JSON / SQLite'),

    ('"accion": "qu? ocurre en este plano"',
     '"accion": "qué ocurre en este plano"'),

    ('"angulo": "?ngulo de c?mara (ej: frontal, picado, contrapicado)"',
     '"angulo": "ángulo de cámara (ej: frontal, picado, contrapicado)"'),

    ('"id": n?mero,',    '"id": número,'),

    ('Personajes y utiler?a',   'Personajes y utilería'),
    ('Validaci?n anti-clonaci?n', 'Validación anti-clonación'),
    ('T?tulos y portada',  'Títulos y portada'),
    ('Fant?stico',         'Fantástico'),

    # st.info con emojis perdidos
    ('st.info("?????? ?Cambiar fruta, rol o a?adir personaje? Escr?belo en la caja de correcciones al',
     'st.info("💡 ¿Cambiar fruta, rol o añadir personaje? Escríbelo en la caja de correcciones al',),
]

changed = 0
for old, new in replacements:
    if old in text:
        text = text.replace(old, new, 1)
        changed += 1
    else:
        # Puede que el ? sea U+003F (ASCII) o U+FFFD -- intenta con FFFD
        old_fffd = old.replace("?", "\ufffd")
        if old_fffd in text:
            text = text.replace(old_fffd, new, 1)
            changed += 1
        else:
            print(f"  NO ENCONTRADO: {repr(old[:60])}")

print(f"Reemplazos aplicados: {changed}/{len(replacements)}")

# Verifica sintaxis
import ast
try:
    ast.parse(text)
    print("Sintaxis Python: OK")
except SyntaxError as e:
    print(f"ERROR de sintaxis: {e}")
    raise SystemExit(1)

SRC.write_text(text, encoding="utf-8")
print(f"Guardado: {SRC}")

# Reporte de ? restantes en contexto de emoji
import re
remaining = [(i+1, l.rstrip()) for i, l in enumerate(text.splitlines())
             if "?" in l and any(k in l for k in ["icono", "emoji", "fruta_", "Paleta", "estilo_", "SUBSTAGE"])]
if remaining:
    print(f"\n? restantes en contexto emoji ({len(remaining)}):")
    for ln, c in remaining:
        print(f"  L{ln}: {c[:100]}")
else:
    print("\nNo quedan ? en contexto de emoji ✓")
