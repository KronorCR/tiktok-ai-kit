"""
build_pipeline_module.py
Extrae funciones de pipeline/checkpoint/video de app_v2.py -> src/pipeline_utils.py
"""
import ast
from pathlib import Path

SRC = Path("src/app_v2.py")
OUT = Path("src/pipeline_utils.py")

src = SRC.read_text(encoding="utf-8")
lines = src.splitlines()
tree = ast.parse(src)

PIPELINE_FUNCS = {
    "parsear_linea_pipeline", "construir_comando_run",
    "_normalizar_personaje_checkpoint", "leer_checkpoint",
    "obtener_resultado_bd", "obtener_historial_runs",
    "_entorno_subproceso", "_formatear_mmss", "_parsear_mmss",
    "obtener_duracion_video_s", "obtener_o_extraer_frames",
    "asociar_encuadre_a_frame", "limpiar_y_parsear_json_gemini",
    "construir_ficha_desde_pipeline", "validar_paso_completo",
    "marcar_paso_completo", "paso_desbloqueado",
    "aplanar_estilos_regulares", "obtener_estilo_personalizado",
    "buscar_imagen_estilo", "listar_videos_disponibles",
    "_limpiar_claves_ui_sesion", "copiar_al_portapapeles",
    "_normalizar_version_dict",
}

ranges = []
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name in PIPELINE_FUNCS:
        ranges.append((node.lineno, node.end_lineno, node.name))
ranges.sort()
print(f"Funciones encontradas: {[n for _,_,n in ranges]}")

header = '''"""
src/pipeline_utils.py
Funciones de pipeline, checkpoint, video y validación de pasos.
Extraído de app_v2.py para separar lógica de UI.

Uso:
    from pipeline_utils import leer_checkpoint, obtener_resultado_bd, validar_paso_completo
"""
from __future__ import annotations

import html
import json
import os
import re
import sqlite3
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

'''

func_blocks = []
for start, end, name in ranges:
    block_lines = lines[start - 1:end]
    cleaned = []
    prev_blank = False
    for line in block_lines:
        is_blank = not line.strip()
        if is_blank and prev_blank:
            continue
        cleaned.append(line)
        prev_blank = is_blank
    func_blocks.append("\n".join(cleaned))

content = header + "\n\n".join(func_blocks) + "\n"
OUT.write_text(content, encoding="utf-8")
print(f"Creado: {OUT}  ({len(content.splitlines())} líneas)")

import ast as ast2
try:
    ast2.parse(content)
    print("Sintaxis: OK")
except SyntaxError as e:
    print(f"ERROR: {e}")
