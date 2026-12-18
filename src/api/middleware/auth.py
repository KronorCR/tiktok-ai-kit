"""
Middleware de autenticación con API keys.
"""

from functools import wraps
from flask import request, jsonify
from src.db_cloud import get_conn
from datetime import datetime, timezone


def require_api_key(f):
    """
    Decorator para endpoints que requieren API key.

    Uso:
        @require_api_key
        def mi_endpoint():
            # api_key_id disponible en request.api_key_id
            pass
    """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Extraer API key del header Authorization
        auth_header = request.headers.get("Authorization")

        if not auth_header:
            return (
                jsonify(
                    {
                        "error": "Unauthorized",
                        "message": "API key requerida. Header: Authorization: Bearer <key>",
                        "status": 401,
                    }
                ),
                401,
            )

        # Formato esperado: "Bearer tiktok_XXXX"
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return (
                jsonify(
                    {
                        "error": "Unauthorized",
                        "message": "Formato inválido. Esperado: Authorization: Bearer <key>",
                        "status": 401,
                    }
                ),
                401,
            )

        api_key = parts[1]

        # Validar key en BD
        conn = get_conn()
        try:
            row = conn.execute(
                "SELECT id, name, is_active, scopes, expires_at FROM api_keys WHERE key = ?", (api_key,)
            ).fetchone()

            if not row:
                return (
                    jsonify(
                        {
                            "error": "Unauthorized",
                            "message": "API key inválida",
                            "status": 401,
                        }
                    ),
                    401,
                )

            key_id, name, is_active, scopes_json, expires_at = row

            if not is_active:
                return (
                    jsonify(
                        {
                            "error": "Forbidden",
                            "message": "API key desactivada",
                            "status": 403,
                        }
                    ),
                    403,
                )
            
            # Verificar expiración
            if expires_at:
                from datetime import datetime as dt
                expires = dt.fromisoformat(expires_at.replace("Z", "+00:00"))
                if dt.now(timezone.utc) > expires:
                    return (
                        jsonify(
                            {
                                "error": "Forbidden",
                                "message": f"API key expirada el {expires_at}",
                                "status": 403,
                            }
                        ),
                        403,
                    )
            
            # Parsear scopes y guardar en g
            from flask import g
            from src.api.middleware.scopes import parse_scopes
            g.api_key_scopes = parse_scopes(scopes_json)

            # Actualizar last_used_at y requests_count
            conn.execute(
                "UPDATE api_keys SET last_used_at = ?, requests_count = requests_count + 1 WHERE id = ?",
                (datetime.now(timezone.utc).isoformat() + "Z", key_id),
            )
            conn.commit()

            # Guardar key_id en request para uso posterior
            request.api_key_id = key_id
            request.api_key_name = name

        except Exception as e:
            return (
                jsonify(
                    {
                        "error": "Internal Server Error",
                        "message": f"Error validando API key: {str(e)}",
                        "status": 500,
                    }
                ),
                500,
            )
        finally:
            conn.close()

        return f(*args, **kwargs)

    return decorated_function
