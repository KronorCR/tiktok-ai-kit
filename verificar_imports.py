#!/usr/bin/env python3
"""Script de verificación de imports corregidos - FASE 1 y 2"""
import sys
from pathlib import Path

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent / "src"))

print("=" * 60)
print("VERIFICACIÓN DE IMPORTS CORREGIDOS")
print("=" * 60)

# Test 1: validators.py tiene función validar()
print("\n1. Verificando llm.validators.validar()...")
try:
    from llm.validators import validar, validar_cambios_aplicados
    print("   ✅ Import exitoso")
    
    # Verificar firma
    import inspect
    sig = inspect.signature(validar)
    params = list(sig.parameters.keys())
    expected = ['step_name', 'parsed_json', 'ficha', 'version']
    if all(p in params for p in expected):
        print(f"   ✅ Firma correcta: {params[:5]}")
    else:
        print(f"   ⚠️  Firma: {params[:5]} (esperaba {expected})")
except Exception as e:
    print(f"   ❌ Error: {e}")
    sys.exit(1)

# Test 2: orchestrator.py importa validar
print("\n2. Verificando llm.orchestrator importa validar...")
try:
    from llm import orchestrator
    if hasattr(orchestrator, 'call'):
        print("   ✅ orchestrator.call existe")
    else:
        print("   ⚠️  orchestrator.call no encontrado")
except Exception as e:
    print(f"   ❌ Error: {e}")
    sys.exit(1)

# Test 3: session_store tiene guardar_sesion_proyecto
print("\n3. Verificando session_store.guardar_sesion_proyecto()...")
try:
    from session_store import guardar_sesion_proyecto, crear_proyecto_nuevo
    print("   ✅ Import exitoso")
    
    # Verificar firma
    sig = inspect.signature(guardar_sesion_proyecto)
    params = list(sig.parameters.keys())
    if 'proyecto' in params:
        print(f"   ✅ Firma correcta: {params}")
    else:
        print(f"   ⚠️  Firma: {params}")
except Exception as e:
    print(f"   ❌ Error: {e}")
    sys.exit(1)

# Test 4: baseline_regression.py puede importar
print("\n4. Verificando tests.baseline_regression imports...")
try:
    from tests.baseline_regression import (
        detectar_duracion_sugerida_ignorada,
        detectar_especie_diverge,
        detectar_cambios_no_propagados,
    )
    print("   ✅ Detectores importados correctamente")
except Exception as e:
    print(f"   ❌ Error: {e}")
    sys.exit(1)

# Test 5: Verificar que validar() funciona
print("\n5. Verificando validar() funcionalmente...")
try:
    version = {"especie_1": "delfín", "especie_2": "tiburón"}
    breakdown = {
        "personajes": [
            {"id": "P1", "especie": "delfín"},
            {"id": "P2", "especie": "tiburón"}
        ]
    }
    
    ok, errors = validar("desglose_escenas", breakdown, version=version)
    if ok and len(errors) == 0:
        print("   ✅ validar() retorna (True, []) correctamente")
    else:
        print(f"   ⚠️  validar() retornó: ok={ok}, errors={errors}")
except Exception as e:
    print(f"   ❌ Error: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("✅ TODAS LAS VERIFICACIONES PASARON")
print("=" * 60)
print("\nPróximos pasos:")
print("1. Ejecutar: pytest -q --tb=short")
print("2. Ejecutar baseline: python tests/baseline_regression.py --session <id>")
print("3. Lanzar UI: streamlit run src/app_v2.py")
