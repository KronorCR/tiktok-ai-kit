"""
Genera una nueva API key y la guarda en la base de datos.
Uso: python scripts/generate_api_key.py "Nombre del cliente"
"""
import sys
import secrets
from pathlib import Path

# Añadir src/ al path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from db_cloud import get_conn

def generate_api_key(name: str) -> str:
    """
    Genera una API key segura y la guarda en BD.
    
    Args:
        name: Nombre descriptivo (ej: "Bot de Telegram", "App Móvil iOS")
    
    Returns:
        La API key generada (formato: tiktok_XXXXXXXXXXXX)
    """
    # Generar key segura
    random_part = secrets.token_urlsafe(32)
    api_key = f"tiktok_{random_part}"
    
    # Guardar en BD
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO api_keys (key, name) VALUES (?, ?)",
            (api_key, name)
        )
        conn.commit()
        print(f"✅ API Key generada exitosamente:")
        print(f"   Nombre: {name}")
        print(f"   Key: {api_key}")
        print()
        print("🔒 Guarda esta key en lugar seguro. No se volverá a mostrar.")
        return api_key
    except Exception as e:
        print(f"❌ Error al guardar key: {e}")
        raise
    finally:
        conn.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python scripts/generate_api_key.py \"Nombre del cliente\"")
        print('Ejemplo: python scripts/generate_api_key.py "Bot de Telegram"')
        sys.exit(1)
    
    name = " ".join(sys.argv[1:])
    generate_api_key(name)
