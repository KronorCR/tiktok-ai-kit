#!/usr/bin/env python3
"""
Script para backup de base de datos Turso.
Genera un dump SQL que puede restaurarse localmente o en Turso.

Uso:
    python scripts/backup_database.py
    python scripts/backup_database.py --output backups/manual_backup.sql
"""
import sys
import os
from pathlib import Path
from datetime import datetime, timezone
import argparse

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from db_cloud import get_conn


def backup_database(output_path: Path):
    """
    Genera un backup completo de la BD en formato SQL.
    
    Args:
        output_path: Ruta donde guardar el backup
    """
    print(f"Iniciando backup de base de datos...")
    print(f"Destino: {output_path}")
    
    conn = get_conn()
    
    try:
        # Obtener lista de tablas
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        
        if not tables:
            print("⚠️  No hay tablas para respaldar")
            return
        
        table_names = [t[0] for t in tables]
        print(f"Tablas encontradas: {', '.join(table_names)}")
        
        # Generar dump SQL
        with open(output_path, 'w', encoding='utf-8') as f:
            # Header
            f.write(f"-- Backup de TikTok AI Kit\n")
            f.write(f"-- Fecha: {datetime.now(timezone.utc).isoformat()}Z\n")
            f.write(f"-- Tablas: {len(table_names)}\n")
            f.write(f"\n")
            f.write(f"-- Para restaurar: sqlite3 database.db < backup.sql\n")
            f.write(f"\n\n")
            
            f.write("PRAGMA foreign_keys=OFF;\n")
            f.write("BEGIN TRANSACTION;\n\n")
            
            # Dump de cada tabla
            for table_name in table_names:
                print(f"  Respaldando tabla: {table_name}")
                
                # Schema
                schema = conn.execute(
                    f"SELECT sql FROM sqlite_master WHERE type='table' AND name=?",
                    (table_name,)
                ).fetchone()[0]
                
                f.write(f"-- Tabla: {table_name}\n")
                f.write(f"DROP TABLE IF EXISTS {table_name};\n")
                f.write(f"{schema};\n\n")
                
                # Datos
                rows = conn.execute(f"SELECT * FROM {table_name}").fetchall()
                
                if rows:
                    # Obtener nombres de columnas
                    cursor = conn.execute(f"SELECT * FROM {table_name} LIMIT 0")
                    columns = [description[0] for description in cursor.description]
                    
                    for row in rows:
                        # Escapar valores
                        values = []
                        for val in row:
                            if val is None:
                                values.append("NULL")
                            elif isinstance(val, str):
                                # Escapar comillas simples
                                escaped = val.replace("'", "''")
                                values.append(f"'{escaped}'")
                            elif isinstance(val, (int, float)):
                                values.append(str(val))
                            else:
                                values.append(f"'{str(val)}'")
                        
                        f.write(f"INSERT INTO {table_name} VALUES ({', '.join(values)});\n")
                    
                    f.write(f"\n")
                    print(f"    ✓ {len(rows)} filas respaldadas")
                else:
                    print(f"    ⚠️  Tabla vacía")
            
            # Índices (si no están en el schema de las tablas)
            indexes = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL"
            ).fetchall()
            
            if indexes:
                f.write("\n-- Índices\n")
                for idx in indexes:
                    f.write(f"{idx[0]};\n")
            
            f.write("\nCOMMIT;\n")
            f.write("PRAGMA foreign_keys=ON;\n")
        
        # Verificar tamaño
        size_mb = output_path.stat().st_size / (1024 * 1024)
        
        print(f"\n✓ Backup completado exitosamente")
        print(f"  Archivo: {output_path}")
        print(f"  Tamaño: {size_mb:.2f} MB")
        print(f"  Tablas: {len(table_names)}")
        
    except Exception as e:
        print(f"\n✗ Error generando backup: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Backup de base de datos")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Ruta del archivo de salida (default: backups/backup_YYYYMMDD_HHMMSS.sql)"
    )
    parser.add_argument(
        "--keep",
        type=int,
        default=7,
        help="Días de backups antiguos a conservar (default: 7)"
    )
    
    args = parser.parse_args()
    
    # Crear directorio de backups
    backups_dir = Path(__file__).parent.parent / "backups"
    backups_dir.mkdir(exist_ok=True)
    
    # Generar nombre de archivo con timestamp
    if args.output:
        output_path = args.output
    else:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        output_path = backups_dir / f"backup_{timestamp}.sql"
    
    # Generar backup
    backup_database(output_path)
    
    # Limpiar backups antiguos
    if args.keep > 0:
        print(f"\nLimpiando backups antiguos (conservar últimos {args.keep} días)...")
        cutoff = datetime.now(timezone.utc).timestamp() - (args.keep * 86400)
        
        deleted = 0
        for backup_file in backups_dir.glob("backup_*.sql"):
            if backup_file.stat().st_mtime < cutoff:
                backup_file.unlink()
                deleted += 1
                print(f"  ✗ Eliminado: {backup_file.name}")
        
        if deleted == 0:
            print("  ✓ No hay backups antiguos para eliminar")
        else:
            print(f"  ✓ {deleted} backups eliminados")


if __name__ == "__main__":
    main()
