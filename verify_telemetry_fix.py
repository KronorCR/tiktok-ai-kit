"""
verify_telemetry_fix.py

Script de verificación rápida para confirmar que registrar_evento()
acepta todas las formas de llamada sin TypeError.

Ejecutar desde Railway con:
    python verify_telemetry_fix.py
"""
import sys
from pathlib import Path

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from telemetry import registrar_evento


def test_registrar_evento():
    """Prueba todas las formas de llamada a registrar_evento()."""
    
    print("=" * 60)
    print("VERIFICACIÓN DE TELEMETRY FIX")
    print("=" * 60)
    print()
    
    tests = [
        {
            "nombre": "Sin argumentos",
            "llamada": lambda: registrar_evento()
        },
        {
            "nombre": "Solo evento y proyecto_id",
            "llamada": lambda: registrar_evento("test_evento", "test_proyecto")
        },
        {
            "nombre": "Con paso y accion (kwargs)",
            "llamada": lambda: registrar_evento(
                paso="test_paso",
                accion="test_accion"
            )
        },
        {
            "nombre": "Evento, proyecto_id, detalles y kwargs",
            "llamada": lambda: registrar_evento(
                "test_evento",
                "test_proyecto",
                {"clave": "valor"},
                paso="test_paso",
                accion="test_accion"
            )
        },
        {
            "nombre": "Solo paso (como en desglose)",
            "llamada": lambda: registrar_evento(
                paso="generar_desglose_ollama",
                accion="validar_cambios"
            )
        }
    ]
    
    errores = []
    
    for i, test in enumerate(tests, 1):
        try:
            test["llamada"]()
            print(f"✓ Test {i}/{len(tests)}: {test['nombre']}")
        except Exception as e:
            error_msg = f"✗ Test {i}/{len(tests)}: {test['nombre']}\n  Error: {type(e).__name__}: {e}"
            print(error_msg)
            errores.append(error_msg)
    
    print()
    print("=" * 60)
    
    if errores:
        print(f"RESULTADO: {len(errores)} ERRORES DETECTADOS")
        print("=" * 60)
        for err in errores:
            print(err)
        return False
    else:
        print(f"RESULTADO: TODOS LOS TESTS PASARON ({len(tests)}/{len(tests)})")
        print("=" * 60)
        print()
        print("✓ registrar_evento() acepta todas las formas de llamada")
        print("✓ El fix está desplegado correctamente")
        return True


if __name__ == "__main__":
    exito = test_registrar_evento()
    sys.exit(0 if exito else 1)
