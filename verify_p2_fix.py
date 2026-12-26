#!/usr/bin/env python3
"""Verifica que el fix P2 esté aplicado correctamente."""
import ast
import sys

# Leer el archivo
with open("src/llm/validators.py", "r", encoding="utf-8") as f:
    source = f.read()

# Verificar sintaxis
try:
    ast.parse(source)
    print("✅ Sintaxis correcta")
except SyntaxError as e:
    print(f"❌ Error de sintaxis: {e}")
    sys.exit(1)

# Verificar que el fix esté aplicado
if "FASE 9 (P2 fix)" in source and "duracion_total < objetivo_s * 0.5" in source:
    print("✅ P2 FIX APLICADO: Validaciones relajadas")
    
    # Verificar las tres mejoras
    checks = {
        "Duración relajada (50% umbral)": "duracion_total < objetivo_s * 0.5" in source,
        "Diálogo WARNING en vez de ERROR": "se puede truncar" in source or "Se truncará" in source,
        "IDs automáticos": "Generado ID automático" in source,
    }
    
    for check, result in checks.items():
        status = "✅" if result else "❌"
        print(f"  {status} {check}")
    
    if all(checks.values()):
        print("\n✅ TODAS LAS MEJORAS P2 APLICADAS")
        sys.exit(0)
    else:
        print("\n⚠️ ALGUNAS MEJORAS P2 FALTAN")
        sys.exit(1)

print("❌ P2 FIX NO ENCONTRADO o aplicado incorrectamente")
sys.exit(1)
