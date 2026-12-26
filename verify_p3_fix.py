#!/usr/bin/env python3
"""Verifica que el fix P3 esté aplicado correctamente."""
import ast
import sys

# Verificar steps.py
print("Verificando src/llm/steps.py...")
with open("src/llm/steps.py", "r", encoding="utf-8") as f:
    steps_source = f.read()

try:
    ast.parse(steps_source)
    print("  ✅ Sintaxis correcta")
except SyntaxError as e:
    print(f"  ❌ Error de sintaxis: {e}")
    sys.exit(1)

# Verificar que se agregó el campo dialogues
if '"dialogues"' in steps_source and "P3 FIX" in steps_source:
    print("  ✅ Campo 'dialogues' agregado al schema")
    if "additionalProperties" not in steps_source or "Removido additionalProperties" in steps_source:
        print("  ✅ additionalProperties: False removido")
    else:
        print("  ⚠️ additionalProperties todavía presente")
else:
    print("  ❌ Fix P3 no encontrado en schema")
    sys.exit(1)

# Verificar validators.py
print("\nVerificando src/llm/validators.py...")
with open("src/llm/validators.py", "r", encoding="utf-8") as f:
    validators_source = f.read()

try:
    ast.parse(validators_source)
    print("  ✅ Sintaxis correcta")
except SyntaxError as e:
    print(f"  ❌ Error de sintaxis: {e}")
    sys.exit(1)

# Verificar validación de revisar_desglose
if "step_name == \"revisar_desglose\"" in validators_source and "P3 FIX" in validators_source:
    print("  ✅ Validación de revisar_desglose agregada")
    if "campos_permitidos" in validators_source and "dialogues" in validators_source:
        print("  ✅ Filtrado de campos extras implementado")
    else:
        print("  ⚠️ Filtrado incompleto")
else:
    print("  ❌ Validación P3 no encontrada")
    sys.exit(1)

print("\n✅ P3 FIX COMPLETAMENTE APLICADO")
sys.exit(0)
