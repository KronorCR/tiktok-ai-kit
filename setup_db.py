import sys
sys.path.insert(0, "C:\\ProyectoTikTok")

from src.db_cloud import get_conn

schema = open("sql/api_schema.sql").read()
conn = get_conn()

for statement in schema.split(";"):
    statement = statement.strip()
    if statement and not statement.startswith("--"):
        try:
            conn.execute(statement)
        except Exception as e:
            if "already exists" not in str(e):
                print(f"Error: {e}")

conn.commit()
print("✅ Schema creado/actualizado")
