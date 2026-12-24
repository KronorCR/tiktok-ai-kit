#!/usr/bin/env python3
"""
migrate_r2_to_turso.py
Script de migración masiva: todas las sesiones de R2 → Turso.

Uso:
    # Migrar todas las sesiones
    python migrate_r2_to_turso.py
    
    # Migrar solo las últimas N sesiones
    python migrate_r2_to_turso.py --limit 50
    
    # Dry-run (simular sin escribir)
    python migrate_r2_to_turso.py --dry-run
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent / "src"))

import storage as _store
from session_store_turso import guardar_sesion_proyecto, _init_sessions_schema

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"


def print_success(msg: str):
    print(f"{GREEN}✅ {msg}{RESET}")


def print_error(msg: str):
    print(f"{RED}❌ {msg}{RESET}")


def print_warning(msg: str):
    print(f"{YELLOW}⚠️  {msg}{RESET}")


def print_info(msg: str):
    print(f"{BLUE}ℹ️  {msg}{RESET}")


def print_header(msg: str):
    print(f"\n{BLUE}{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}{RESET}\n")


def listar_sesiones_r2() -> list[tuple[str, str]]:
    """Lista todas las sesiones en R2. Devuelve [(key, session_id), ...]."""
    if not _store.is_cloud_mode():
        print_error("R2 no está configurado (variables de entorno R2_* faltantes)")
        return []
    
    keys = [k for k in _store.list_files("sessions/") if k.endswith(".json") and not k.endswith(".json.tmp")]
    
    sesiones = []
    for key in keys:
        # Extraer session_id del nombre del archivo
        session_id = key.replace("sessions/", "").replace(".json", "")
        sesiones.append((key, session_id))
    
    return sesiones


def cargar_sesion_r2(key: str) -> dict:
    """Carga una sesión desde R2."""
    texto = _store.read_text(key)
    if not texto:
        raise ValueError(f"No se pudo leer {key} desde R2")
    
    datos = json.loads(texto)
    if not isinstance(datos, dict):
        raise ValueError(f"{key} no contiene un objeto JSON válido")
    
    return datos


def migrar_sesion(key: str, session_id: str, dry_run: bool = False) -> bool:
    """
    Migra una sesión de R2 a Turso.
    Devuelve True si tuvo éxito, False si falló.
    """
    try:
        # Cargar desde R2
        proyecto = cargar_sesion_r2(key)
        
        # Validar campos críticos
        if not proyecto.get("session_id"):
            print_warning(f"  {session_id}: falta session_id, usando {session_id} del filename")
            proyecto["session_id"] = session_id
        
        # Mostrar info
        nombre = proyecto.get("nombre_proyecto", "Sin nombre")
        modo = proyecto.get("modo", "sin modo")
        paso = proyecto.get("paso_actual", "inicio")
        
        if dry_run:
            print_info(f"  [DRY-RUN] {session_id}: '{nombre}' ({modo}, paso: {paso})")
            return True
        
        # Guardar en Turso
        guardar_sesion_proyecto(proyecto)
        
        print_success(f"  {session_id}: '{nombre}' ({modo}, paso: {paso})")
        return True
        
    except Exception as e:
        print_error(f"  {session_id}: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Migrar sesiones de R2 a Turso")
    parser.add_argument("--limit", type=int, help="Migrar solo las últimas N sesiones")
    parser.add_argument("--dry-run", action="store_true", help="Simular sin escribir en Turso")
    parser.add_argument("--force", action="store_true", help="Sobrescribir sesiones existentes en Turso")
    
    args = parser.parse_args()
    
    print(f"\n{BLUE}╔{'═'*58}╗")
    print(f"║  MIGRACIÓN R2 → TURSO                                    ║")
    print(f"║  Fecha: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC                            ║")
    if args.dry_run:
        print(f"║  MODO: DRY-RUN (simulación)                              ║")
    print(f"╚{'═'*58}╝{RESET}\n")
    
    # Inicializar schema en Turso
    if not args.dry_run:
        print_header("Inicializando schema en Turso")
        try:
            _init_sessions_schema()
            print_success("Schema inicializado correctamente")
        except Exception as e:
            print_error(f"No se pudo inicializar schema: {e}")
            return 1
    
    # Listar sesiones en R2
    print_header("Listando sesiones en R2")
    sesiones = listar_sesiones_r2()
    
    if not sesiones:
        print_warning("No se encontraron sesiones en R2")
        return 0
    
    print_info(f"Encontradas {len(sesiones)} sesiones en R2")
    
    # Aplicar límite si se especificó
    if args.limit:
        sesiones = sesiones[:args.limit]
        print_info(f"Limitando a las primeras {args.limit} sesiones")
    
    # Migrar sesiones
    print_header(f"Migrando {len(sesiones)} sesiones")
    
    exitosas = 0
    fallidas = 0
    
    for i, (key, session_id) in enumerate(sesiones, 1):
        # Mostrar progreso cada 10 sesiones
        if i % 10 == 0:
            print_info(f"Progreso: {i}/{len(sesiones)} ({exitosas} exitosas, {fallidas} fallidas)")
        
        if migrar_sesion(key, session_id, dry_run=args.dry_run):
            exitosas += 1
        else:
            fallidas += 1
    
    # Resumen final
    print_header("RESUMEN FINAL")
    
    total = len(sesiones)
    tasa_exito = (exitosas / total * 100) if total > 0 else 0
    
    print(f"Total sesiones: {total}")
    print_success(f"Exitosas: {exitosas} ({tasa_exito:.1f}%)")
    
    if fallidas > 0:
        print_error(f"Fallidas: {fallidas} ({fallidas/total*100:.1f}%)")
    else:
        print_info("Fallidas: 0")
    
    print(f"\n{BLUE}{'─'*60}{RESET}\n")
    
    if args.dry_run:
        print_warning("Esto fue una simulación (--dry-run). Ningún dato fue escrito en Turso.")
        print_info("Ejecutar sin --dry-run para aplicar la migración real.")
    elif exitosas == total:
        print_success("🎉 ¡Migración completada exitosamente!")
        print_info("Todas las sesiones fueron migradas de R2 a Turso.")
        print_info("R2 se mantiene como backup automático.")
    elif exitosas > 0:
        print_warning(f"⚠️  Migración parcial: {exitosas}/{total} sesiones migradas")
        print_info("Revisar errores arriba y reintentar las sesiones fallidas.")
    else:
        print_error("❌ Migración falló completamente")
        print_info("Revisar configuración de Turso (TURSO_DATABASE_URL, TURSO_AUTH_TOKEN)")
        return 1
    
    return 0 if fallidas == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
