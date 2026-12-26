#!/usr/bin/env python3
"""Busca las validaciones de duración y diálogo en el código."""
import re

# Buscar en pasos_llm.py
with open("src/pasos_llm.py", "r", encoding="utf-8") as f:
    content = f.read()

# Buscar patrones de validación
patterns = [
    r"suma.*duracion.*objetivo",
    r"duración.*menor.*objetivo",
    r"diálogo.*excede.*máximo",
    r"palabras.*excede",
    r"duration.*<.*objetivo",
]

for pattern in patterns:
    matches = re.finditer(pattern, content, re.IGNORECASE)
    for match in matches:
        start = max(0, match.start() - 200)
        end = min(len(content), match.end() + 200)
        context = content[start:end]
        line_num = content[:match.start()].count("\n") + 1
        print(f"\n=== Línea {line_num} ===")
        print(f"Patrón: {pattern}")
        print(f"Contexto:\n{context}\n")
        print("="*60)
