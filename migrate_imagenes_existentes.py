"""
migrate_imagenes_existentes.py

Script de migración para recuperar imágenes de personajes/escenarios
que fueron guardadas ANTES del fix de persistencia (commit 323716b).

Escanea data/sessions/[session_id]/ y reconstruye imagenes_personaje
e imagenes_escenario basándose en archivos existentes.

Uso:
    python migrate_imagenes_existentes.py [session_id]
    
    # O para todas las sesiones:
    python migrate_imagenes_existentes.py --all
"""
import sys
import os
import re
from pathlib import Path

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from session_store import cargar_sesion_proyecto, guardar_sesion_proyecto
from constants import get_sessions_dir


def escanear_imagenes_sesion(session_id: str) -> dict:
    """Escanea el directorio de una sesión y encuentra todas las imágenes.
    
    Returns:
        {
            "personajes": {nombre: ruta, ...},
            "escenarios": {nombre: ruta, ...}
        }
    """
    sesion_dir = get_sessions_dir() / session_id
    
    if not sesion_dir.exists():
        print(f"⚠️  Directorio no encontrado: {sesion_dir}")
        return {"personajes": {}, "escenarios": {}}
    
    imagenes_pers = {}
    imagenes_esc = {}
    
    # Buscar archivos de imagen (jpg, jpeg, png, webp)
    extensiones = (".jpg", ".jpeg", ".png", ".webp")
    
    for archivo in sesion_dir.rglob("*"):
        if not archivo.is_file():
            continue
        
        if archivo.suffix.lower() not in extensiones:
            continue
        
        nombre_archivo = archivo.stem.lower()
        ruta_relativa = str(archivo.relative_to(Path.cwd()))
        
        # Detectar si es personaje o escenario
        if "personaje_" in nombre_archivo or "character_" in nombre_archivo:
            # Extraer nombre del personaje
            # Ej: personaje_frutimelón.jpg → Frutimelón
            # Ej: personaje_frutimelón_paste.png → Frutimelón
            match = re.search(r'personaje[_-]([a-zA-Z0-9áéíóúñ_-]+?)(?:_paste|_ref)?$', nombre_archivo, re.IGNORECASE)
            if match:
                nombre_key = match.group(1).replace("_", " ").replace("-", " ").title()
                imagenes_pers[nombre_key] = ruta_relativa
                print(f"  🎭 Personaje encontrado: {nombre_key} → {archivo.name}")
        
        elif "escenario_" in nombre_archivo or "scene_" in nombre_archivo:
            # Extraer nombre del escenario
            match = re.search(r'escenario[_-]([a-zA-Z0-9áéíóúñ_-]+?)(?:_paste|_ref)?$', nombre_archivo, re.IGNORECASE)
            if match:
                nombre_key = match.group(1).replace("_", " ").replace("-", " ").title()
                imagenes_esc[nombre_key] = ruta_relativa
                print(f"  🏞️  Escenario encontrado: {nombre_key} → {archivo.name}")
    
    return {
        "personajes": imagenes_pers,
        "escenarios": imagenes_esc
    }


def migrar_sesion(session_id: str, dry_run: bool = False) -> bool:
    """Migra una sesión: escanea imágenes y actualiza imagenes_personaje/escenario.
    
    Args:
        session_id: ID de la sesión a migrar
        dry_run: Si True, solo muestra qué haría sin guardar
    
    Returns:
        True si se aplicaron cambios (o se aplicarían en dry_run)
    """
    print(f"\n{'=' * 70}")
    print(f"MIGRANDO SESIÓN: {session_id}")
    print(f"{'=' * 70}\n")
    
    # 1. Cargar sesión actual
    proyecto = cargar_sesion_proyecto(session_id)
    if not proyecto:
        print(f"❌ No se pudo cargar la sesión {session_id}")
        return False
    
    print(f"✓ Sesión cargada: {proyecto.get('estilo_id', 'sin estilo')}")
    print(f"  Paso actual: {proyecto.get('paso_actual', 'inicio')}")
    
    # 2. Escanear imágenes en disco
    print(f"\n📂 Escaneando data/sessions/{session_id}/...")
    imagenes = escanear_imagenes_sesion(session_id)
    
    num_pers = len(imagenes["personajes"])
    num_esc = len(imagenes["escenarios"])
    
    if num_pers == 0 and num_esc == 0:
        print(f"\nℹ️  No se encontraron imágenes para migrar")
        return False
    
    # 3. Comparar con estado actual
    pers_actual = proyecto.get("imagenes_personaje", {})
    esc_actual = proyecto.get("imagenes_escenario", {})
    
    cambios_pers = {}
    for nombre, ruta in imagenes["personajes"].items():
        if nombre not in pers_actual or pers_actual.get(nombre) != ruta:
            cambios_pers[nombre] = ruta
    
    cambios_esc = {}
    for nombre, ruta in imagenes["escenarios"].items():
        if nombre not in esc_actual or esc_actual.get(nombre) != ruta:
            cambios_esc[nombre] = ruta
    
    if not cambios_pers and not cambios_esc:
        print(f"\n✓ Sesión ya tiene todas las imágenes sincronizadas")
        return False
    
    # 4. Mostrar cambios
    print(f"\n📊 CAMBIOS A APLICAR:")
    print(f"-" * 70)
    
    if cambios_pers:
        print(f"\n🎭 Personajes ({len(cambios_pers)} cambios):")
        for nombre, ruta in cambios_pers.items():
            print(f"  + {nombre} → {Path(ruta).name}")
    
    if cambios_esc:
        print(f"\n🏞️  Escenarios ({len(cambios_esc)} cambios):")
        for nombre, ruta in cambios_esc.items():
            print(f"  + {nombre} → {Path(ruta).name}")
    
    # 5. Aplicar cambios (si no es dry-run)
    if dry_run:
        print(f"\n⚠️  DRY RUN: No se guardaron cambios (usa --apply para aplicar)")
        return True
    
    # Actualizar proyecto
    proyecto.setdefault("imagenes_personaje", {}).update(cambios_pers)
    proyecto.setdefault("imagenes_escenario", {}).update(cambios_esc)
    
    # Guardar (esto activará el fix de sincronización a imagen_path)
    try:
        guardar_sesion_proyecto(proyecto)
        print(f"\n✅ Sesión actualizada correctamente")
        print(f"   - {len(cambios_pers)} personajes sincronizados")
        print(f"   - {len(cambios_esc)} escenarios sincronizados")
        return True
    except Exception as e:
        print(f"\n❌ Error al guardar: {e}")
        return False


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Migrar imágenes existentes a imagenes_personaje/escenario")
    parser.add_argument("session_id", nargs="?", help="ID de la sesión a migrar")
    parser.add_argument("--all", action="store_true", help="Migrar todas las sesiones")
    parser.add_argument("--apply", action="store_true", help="Aplicar cambios (por defecto solo muestra)")
    
    args = parser.parse_args()
    
    if not args.session_id and not args.all:
        parser.print_help()
        print("\nEjemplos:")
        print("  python migrate_imagenes_existentes.py abc123def456")
        print("  python migrate_imagenes_existentes.py abc123def456 --apply")
        print("  python migrate_imagenes_existentes.py --all --apply")
        sys.exit(1)
    
    dry_run = not args.apply
    
    if args.all:
        # Migrar todas las sesiones
        from session_store import listar_sesiones_guardadas
        
        print("=" * 70)
        print("MIGRACIÓN MASIVA DE IMÁGENES")
        print("=" * 70)
        
        sesiones = listar_sesiones_guardadas()
        print(f"\nEncontradas {len(sesiones)} sesiones")
        
        migradas = 0
        for s in sesiones:
            sid = s.get("session_id")
            if sid:
                if migrar_sesion(sid, dry_run=dry_run):
                    migradas += 1
        
        print(f"\n{'=' * 70}")
        print(f"RESUMEN: {migradas}/{len(sesiones)} sesiones con cambios")
        print(f"{'=' * 70}")
        
        if dry_run:
            print(f"\n⚠️  Para aplicar los cambios, ejecuta: python {sys.argv[0]} --all --apply")
    
    else:
        # Migrar una sesión específica
        migrar_sesion(args.session_id, dry_run=dry_run)
        
        if dry_run:
            print(f"\n⚠️  Para aplicar los cambios, ejecuta: python {sys.argv[0]} {args.session_id} --apply")


if __name__ == "__main__":
    main()
