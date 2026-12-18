#!/usr/bin/env python3
"""
Script para aplicar migraciones de BD.
Uso: python scripts/apply_migrations.py
"""
import sys
import os
from pathlib import Path

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from db_cloud import get_conn


def apply_migration(conn, migration_file: Path):
    """Aplica una migración SQL."""
    print(f"Aplicando {migration_file.name}...")
    
    sql = migration_file.read_text(encoding="utf-8")
    
    # Ejecutar cada statement (separados por ;)
    statements = [s.strip() for s in sql.split(";") if s.strip()]
    
    for statement in statements:
        if statement:
            try:
                conn.execute(statement)
                print(f"  ✓ Ejecutado: {statement[:60]}...")
            except Exception as e:
                print(f"  ✗ Error: {e}")
                raise
    
    conn.commit()
    print(f"✓ {migration_file.name} aplicada exitosamente\n")


def main():
    migrations_dir = Path(__file__).parent.parent / "migrations"
    
    if not migrations_dir.exists():
        print(f"Error: No existe {migrations_dir}")
        return 1
    
    # Listar migraciones en orden
    migrations = sorted(migrations_dir.glob("*.sql"))
    
    if not migrations:
        print("No hay migraciones pendientes.")
        return 0
    
    print(f"Encontradas {len(migrations)} migraciones:\n")
    for m in migrations:
        print(f"  - {m.name}")
    print()
    
    # Confirmar
    resp = input("¿Aplicar estas migraciones? (y/N): ")
    if resp.lower() != "y":
        print("Cancelado.")
        return 0
    
    # Conectar a BD
    conn = get_conn()
    
    try:
        # Aplicar cada migración
        for migration_file in migrations:
            apply_migration(conn, migration_file)
        
        print("=" * 60)
        print("✓ Todas las migraciones aplicadas exitosamente")
        print("=" * 60)
        
        return 0
        
    except Exception as e:
        print(f"\n✗ Error aplicando migraciones: {e}")
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
