"""
Verificar si una sesión tiene múltiples partes en el breakdown.
"""
import sys
import os

# Agregar src al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from session_store import cargar_sesion_proyecto

# Intentar cargar tu sesión actual (reemplazar con ID real si es diferente)
# Primero, listar todas las sesiones para encontrar la correcta
from session_store import listar_sesiones_guardadas

print("=" * 70)
print("BUSCANDO SESIÓN 'hollywood-frutal'")
print("=" * 70)
print()

sesiones = listar_sesiones_guardadas()
sesion_frutal = None

for s in sesiones:
    estilo = s.get("estilo_id", "")
    if "hollywood" in estilo.lower() or "frutal" in estilo.lower():
        print(f"✓ Encontrada: {s.get('session_id')} - {estilo}")
        sesion_frutal = s
        break

if not sesion_frutal:
    print("❌ No se encontró sesión con 'hollywood-frutal'")
    print("\nSesiones disponibles:")
    for s in sesiones[:10]:
        print(f"  - {s.get('session_id')}: {s.get('estilo_id', 'sin estilo')}")
    sys.exit(1)

# Cargar sesión completa
sid = sesion_frutal["session_id"]
print()
print(f"Cargando sesión completa: {sid}")
print("-" * 70)

proyecto = cargar_sesion_proyecto(sid)

# Verificar breakdown
breakdown = proyecto.get("breakdown", {})
partes = breakdown.get("partes", [])
parte_activa = breakdown.get("parte_activa", 1)
scenes_raiz = breakdown.get("scenes", [])

print()
print("📊 ESTRUCTURA DEL BREAKDOWN:")
print("-" * 70)
print(f"  Escenas en nivel raíz: {len(scenes_raiz)}")
print(f"  Tiene campo 'partes': {'✓ SÍ' if partes else '✗ NO'}")
print(f"  Número de partes: {len(partes)}")
print(f"  Parte activa: {parte_activa}")
print()

if partes:
    print("📦 DETALLES DE LAS PARTES:")
    print("-" * 70)
    for i, parte in enumerate(partes, 1):
        num_escenas = len(parte.get("scenes", []))
        dur_total = sum(int(s.get("duration_sec", 0)) for s in parte.get("scenes", []))
        print(f"  Parte {i}:")
        print(f"    - Escenas: {num_escenas}")
        print(f"    - Duración: {dur_total}s")
        if i == parte_activa:
            print(f"    - Estado: ✅ ACTIVA")
        else:
            print(f"    - Estado: ⏸️ Pendiente")
        print()
else:
    print("ℹ️  Esta sesión NO tiene división en partes (flujo estándar de 1 parte).")
    print()

# Verificar si el botón debería aparecer
if len(partes) > 1 and parte_activa < len(partes):
    print("=" * 70)
    print("✅ RESULTADO: El botón 'Comenzar Parte 2' DEBERÍA aparecer")
    print("=" * 70)
    print()
    print(f"Parte actual: {parte_activa} de {len(partes)}")
    print(f"Parte siguiente: {parte_activa + 1}")
    print()
    parte_sig = partes[parte_activa]
    print(f"Parte {parte_activa + 1} tiene {len(parte_sig.get('scenes', []))} escenas pendientes")
elif len(partes) == 1:
    print("=" * 70)
    print("ℹ️  RESULTADO: Solo hay 1 parte, no se mostrará botón")
    print("=" * 70)
else:
    print("=" * 70)
    print("✓ RESULTADO: Todas las partes completadas o no hay partes definidas")
    print("=" * 70)

print()
print("🔗 Session ID:", sid)
print("🎨 Estilo:", proyecto.get("estilo_id"))
print("⏱️  Duración objetivo:", proyecto.get("duracion_s", 72), "s")
print("📍 Paso actual:", proyecto.get("paso_actual"))
