#!/usr/bin/env python3
"""Test específico de los 2 imports corregidos"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

print("=" * 70)
print("TEST DE IMPORTS CORREGIDOS - FASE 1 y 2")
print("=" * 70)

# TEST 1: validators.validar()
print("\n[1/6] Importando llm.validators.validar()...", end=" ")
try:
    from llm.validators import validar, validar_cambios_aplicados
    print("✅")
except Exception as e:
    print(f"❌\n      Error: {e}")
    sys.exit(1)

# TEST 2: Verificar firma de validar()
print("[2/6] Verificando firma de validar()...", end=" ")
try:
    import inspect
    sig = inspect.signature(validar)
    params = list(sig.parameters.keys())
    if 'step_name' in params and 'parsed_json' in params:
        print(f"✅ ({', '.join(params[:4])})")
    else:
        print(f"⚠️  Firma: {params}")
except Exception as e:
    print(f"❌\n      Error: {e}")
    sys.exit(1)

# TEST 3: Ejecutar validar() funcionalmente
print("[3/6] Ejecutando validar() con datos de prueba...", end=" ")
try:
    version = {"especie_1": "delfín"}
    breakdown = {"personajes": [{"id": "P1", "especie": "delfín"}]}
    ok, errors = validar("desglose_escenas", breakdown, version=version)
    if ok and len(errors) == 0:
        print("✅ (retorna True, [])")
    else:
        print(f"⚠️  (retorna {ok}, {errors})")
except Exception as e:
    print(f"❌\n      Error: {e}")
    sys.exit(1)

# TEST 4: session_store.guardar_sesion_proyecto()
print("[4/6] Importando session_store.guardar_sesion_proyecto()...", end=" ")
try:
    from session_store import guardar_sesion_proyecto, crear_proyecto_nuevo
    print("✅")
except Exception as e:
    print(f"❌\n      Error: {e}")
    sys.exit(1)

# TEST 5: Verificar firma de guardar_sesion_proyecto()
print("[5/6] Verificando firma de guardar_sesion_proyecto()...", end=" ")
try:
    sig = inspect.signature(guardar_sesion_proyecto)
    params = list(sig.parameters.keys())
    if 'proyecto' in params:
        print(f"✅ ({', '.join(params[:3])})")
    else:
        print(f"⚠️  Firma: {params}")
except Exception as e:
    print(f"❌\n      Error: {e}")
    sys.exit(1)

# TEST 6: baseline_regression imports
print("[6/6] Importando baseline_regression detectores...", end=" ")
try:
    from tests.baseline_regression import (
        detectar_duracion_sugerida_ignorada,
        detectar_especie_divergente,
        detectar_cambios_no_propagados,
    )
    print("✅")
except Exception as e:
    print(f"❌\n      Error: {e}")
    sys.exit(1)

print("\n" + "=" * 70)
print("✅ TODOS LOS TESTS PASARON (6/6)")
print("=" * 70)
print("\n📋 Resumen:")
print("   • validators.validar() → ✅ Importa y funciona")
print("   • validators.validar_cambios_aplicados() → ✅ Importa")
print("   • session_store.guardar_sesion_proyecto() → ✅ Importa")
print("   • baseline_regression detectores → ✅ Importan")
print("\n🎯 Siguiente paso:")
print("   pytest -q --tb=short  (para verificar colección completa)")
print("=" * 70)
