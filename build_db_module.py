"""
build_db_module.py
Extrae las funciones de DB/sesión de app_v2.py y crea src/db.py.
Estrategia: copia los rangos de línea exactos y agrega los imports necesarios.
"""
import ast
from pathlib import Path

SRC = Path("src/app_v2.py")
OUT = Path("src/db.py")

src = SRC.read_text(encoding="utf-8")
lines = src.splitlines()
tree = ast.parse(src)

DB_FUNCS = {
    "crear_proyecto_nuevo", "_guardar_sesion_sqlite", "guardar_sesion_proyecto",
    "cargar_sesion_proyecto", "listar_sesiones_guardadas", "_sincronizar_pasos_completos",
    "cargar_catalogo_estilos", "guardar_archivo_subido", "_guardar_upload_si_cambia",
    "listar_videos_disponibles",
}

# Extrae rangos
ranges = []
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name in DB_FUNCS:
        ranges.append((node.lineno, node.end_lineno, node.name))
ranges.sort()

# Extrae el bloque de constantes que las funciones necesitan (SESSIONS_DIR, DB_PATH, etc.)
# Busca las líneas de constantes entre L1200-L1272
const_start, const_end = None, None
for i, line in enumerate(lines, 1):
    if "SESSIONS_DIR" in line and "=" in line and const_start is None:
        const_start = i
    if "DB_PATH" in line and "=" in line:
        const_end = i + 2
        break

# Construye el archivo
header = '''"""
src/db.py
Gestión de sesiones, SQLite y catálogo de estilos.
Extraído de app_v2.py para separar lógica de UI.

Uso:
    from db import crear_proyecto_nuevo, guardar_sesion_proyecto, cargar_sesion_proyecto
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

'''

# Extrae las constantes necesarias del archivo original
constants_block = ""
if const_start and const_end:
    for i in range(const_start - 1, min(const_end, len(lines))):
        if lines[i].strip():
            constants_block += lines[i] + "\n"
    constants_block += "\n"

# Extrae el cuerpo de cada función (con líneas en blanco dobles limpiadas)
func_blocks = []
for start, end, name in ranges:
    block_lines = []
    for i in range(start - 1, end):
        block_lines.append(lines[i])
    # Elimina líneas en blanco consecutivas (dobles -> una)
    cleaned = []
    prev_blank = False
    for line in block_lines:
        is_blank = not line.strip()
        if is_blank and prev_blank:
            continue
        cleaned.append(line)
        prev_blank = is_blank
    func_blocks.append("\n".join(cleaned))

content = header + constants_block + "\n\n".join(func_blocks) + "\n"

OUT.write_text(content, encoding="utf-8")
print(f"Creado: {OUT}  ({len(content.splitlines())} líneas)")
print(f"Funciones exportadas: {[n for _, _, n in ranges]}")

# Verifica sintaxis
import ast as ast2
try:
    ast2.parse(content)
    print("Sintaxis: OK")
except SyntaxError as e:
    print(f"ERROR de sintaxis: {e}")
