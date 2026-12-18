"""
Endpoint de setup inicial (solo desarrollo).
"""
from flask import Blueprint, jsonify
from src.db_cloud import get_conn
import secrets

setup_bp = Blueprint("setup", __name__)


@setup_bp.route("/setup/init", methods=["POST"])
def init_setup():
    """
    POST /api/setup/init
    
    Crea las tablas y una API key inicial.
    Solo funciona si no hay keys existentes (seguridad).
    """
    conn = get_conn()
    
    try:
        # Verificar si ya hay keys
        existing = conn.execute("SELECT COUNT(*) FROM api_keys").fetchone()[0]
        
        if existing > 0:
            return jsonify({
                "error": "Setup ya completado",
                "message": f"Ya existen {existing} API keys. Usa /keys/rotate para generar nuevas.",
                "status": 403
            }), 403
        
        # Crear schema si no existe
        schema = """
        CREATE TABLE IF NOT EXISTS api_keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_used_at TIMESTAMP,
            requests_count INTEGER DEFAULT 0,
            is_active BOOLEAN DEFAULT TRUE,
            scopes TEXT DEFAULT 'videos:read,videos:write',
            expires_at TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS video_jobs (
            id TEXT PRIMARY KEY,
            api_key_id INTEGER,
            status TEXT NOT NULL,
            mode TEXT NOT NULL,
            request_data TEXT,
            result_path TEXT,
            error TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            FOREIGN KEY (api_key_id) REFERENCES api_keys(id)
        );
        """
        
        for statement in schema.split(";"):
            statement = statement.strip()
            if statement:
                conn.execute(statement)
        
        # Generar key inicial
        api_key = f"tiktok_{secrets.token_urlsafe(32)}"
        
        conn.execute(
            "INSERT INTO api_keys (key, name, scopes) VALUES (?, ?, ?)",
            (api_key, "Initial Setup Key", "videos:read,videos:write,admin:*")
        )
        conn.commit()
        
        return jsonify({
            "status": "success",
            "message": "Setup completado",
            "api_key": api_key,
            "warning": "Guarda esta key en lugar seguro. No se volverá a mostrar."
        }), 201
    
    except Exception as e:
        return jsonify({
            "error": "Setup failed",
            "message": str(e),
            "status": 500
        }), 500
    finally:
        conn.close()
