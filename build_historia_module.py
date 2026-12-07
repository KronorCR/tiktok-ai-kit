"""
build_historia_module.py
Extrae funciones de generación de historias -> src/historia.py
"""
import ast
from pathlib import Path

SRC = Path("src/app_v2.py")
OUT = Path("src/historia.py")

src = SRC.read_text(encoding="utf-8")
lines = src.splitlines()
tree = ast.parse(src)

HISTORIA_FUNCS = {
    "_ollama_chat_con_timeout", "_run",
    "_construir_prompt_3_versiones",
    "generar_3_versiones_ollama",
    "sintetizar_versiones_base_desde_ficha",
    "_build_version_item_schema",
    "ensamblar_prompt_escenario",
}

ranges = []
for node in ast.walk(tree):
    if isinstance(node, ast.FunctionDef) and node.name in HISTORIA_FUNCS:
        ranges.append((node.lineno, node.end_lineno, node.name))
ranges.sort()
print(f"Funciones encontradas: {[n for _,_,n in ranges]}")

header = '''"""
src/historia.py
Generación de versiones de historia (Ollama + orquestador LLM).
Extraído de app_v2.py para separar lógica de UI.

Uso:
    from historia import generar_3_versiones_ollama, sintetizar_versiones_base_desde_ficha
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any, Optional

import ollama

from llm import orchestrator as _orch
from llm.steps import build_historia_request as _build_hist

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

# Extrae también los schemas y constantes de historia que necesitan estas funciones
# SCHEMA_3_VERSIONES_GROQ, SCHEMA_3_VERSIONES_GEMINI, ESTILOS_NARRATIVOS
schema_lines = []
capture = False
for i, line in enumerate(lines, 1):
    if any(k in line for k in ["SCHEMA_3_VERSIONES", "ESTILOS_NARRATIVOS", "_build_version_item_schema"]):
        # Ya lo capturamos como función; busca solo los schemas de dict
        pass

content = header + "\n\n".join(func_blocks) + "\n"
OUT.write_text(content, encoding="utf-8")
print(f"Creado: {OUT}  ({len(content.splitlines())} líneas)")

import ast as ast2
try:
    ast2.parse(content)
    print("Sintaxis: OK")
except SyntaxError as e:
    print(f"ERROR: {e}")
