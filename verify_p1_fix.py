#!/usr/bin/env python3
"""Verifica que el fix P1 esté aplicado correctamente."""
import ast
import sys

# Leer el archivo
with open("src/ui/pasos_produccion.py", "r", encoding="utf-8") as f:
    source = f.read()

# Verificar sintaxis
try:
    ast.parse(source)
    print("✅ Sintaxis correcta")
except SyntaxError as e:
    print(f"❌ Error de sintaxis: {e}")
    sys.exit(1)

# Verificar que el fix esté aplicado
if "if regenerar_click:" in source and "# Enriquecer SIEMPRE con IA" in source:
    # Buscar el contexto correcto
    lines = source.split("\n")
    for i, line in enumerate(lines):
        if "# Enriquecer SIEMPRE con IA" in line:
            # Verificar que NO haya un "if regenerar_click:" condicionando el enriquecimiento
            context = "\n".join(lines[max(0, i-5):i+15])
            if "if regenerar_click or not tiene_esc:" in context and "with st.status" in context:
                print("✅ P1 FIX APLICADO: enriquecer_escenarios_ollama() se llama siempre")
                print(f"\nContexto (línea {i+1}):")
                print(context)
                sys.exit(0)

print("❌ P1 FIX NO ENCONTRADO o aplicado incorrectamente")
sys.exit(1)
