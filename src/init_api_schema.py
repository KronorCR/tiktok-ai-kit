"""
Inicializar schema de API REST en la base de datos.
Crea tablas: api_keys, video_jobs.
"""
import sys
from pathlib import Path

# Añadir raíz al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db_cloud import get_conn

def init_api_schema():
    """Aplicar schema de API a la BD."""
    conn = get_conn()
    
    # Leer schema SQL
    with open("sql/api_schema.sql", "r", encoding="utf-8") as f:
        schema_sql = f.read()
    
    # Ejecutar cada statement
    for statement in schema_sql.split(";"):
        statement = statement.strip()
        if statement and not statement.startswith("--"):
            try:
                conn.execute(statement)
            except Exception as e:
                # Tabla ya existe o error menor
                if "already exists" not in str(e):
                    print(f"⚠️  {e}")
    
    conn.commit()
    conn.close()
    print("✅ Schema de API inicializado correctamente")

if __name__ == "__main__":
    init_api_schema()
