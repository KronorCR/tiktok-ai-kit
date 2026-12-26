#!/usr/bin/env python3
"""Verifica que el fix P4 esté aplicado correctamente."""
import ast
import sys

# Verificar pasos_llm.py
print("Verificando src/pasos_llm.py...")
with open("src/pasos_llm.py", "r", encoding="utf-8") as f:
    source = f.read()

try:
    ast.parse(source)
    print("  ✅ Sintaxis correcta")
except SyntaxError as e:
    print(f"  ❌ Error de sintaxis: {e}")
    sys.exit(1)

# Verificar que se agregó el fix P4
checks = {
    "Mapa de especies construido": "especies_map" in source and "P4 FIX" in source,
    "Especie preservada en characters": '"especie": especie_final' in source,
    "Especie en fallback": "especie_o_tipo" in source and "P4 FIX" in source,
}

for check, result in checks.items():
    status = "✅" if result else "❌"
    print(f"  {status} {check}")

if all(checks.values()):
    print("\n✅ P4 FIX COMPLETAMENTE APLICADO")
    
    # Verificar que el mapa se usa correctamente
    if "especies_map.get(char_id" in source:
        print("  ✅ Mapa de especies se consulta correctamente")
    else:
        print("  ⚠️ Mapa creado pero no se usa")
        sys.exit(1)
    
    sys.exit(0)
else:
    print("\n❌ P4 FIX INCOMPLETO")
    sys.exit(1)
