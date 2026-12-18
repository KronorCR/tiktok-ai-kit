"""
Endpoints para gestión de API keys.
"""
from flask import Blueprint, request, jsonify
from src.api.middleware.auth import require_api_key
from src.api.middleware.rate_limit import rate_limit_by_api_key
from src.db_cloud import get_conn
from datetime import datetime, timezone, timedelta
import secrets
import json

keys_bp = Blueprint("keys", __name__)


def generate_api_key() -> str:
    """Genera una API key segura."""
    return f"tiktok_{secrets.token_urlsafe(32)}"


@keys_bp.route("/keys/rotate", methods=["POST"])
@require_api_key
@rate_limit_by_api_key(limit=10)  # Máximo 10 rotaciones por hora
def rotate_key():
    """
    POST /api/keys/rotate
    
    Rota la API key actual generando una nueva.
    La key vieja queda inactiva inmediatamente.
    
    Requiere scope: admin:keys o ser el dueño de la key
    
    Response:
        {
            "old_key": "tiktok_xxx...",
            "new_key": "tiktok_yyy...",
            "message": "Key rotada exitosamente",
            "expires_at": "2026-12-18T03:00:00Z"
        }
    """
    from flask import g
    from src.api.middleware.scopes import has_scope
    
    # Solo admin:keys o admin:* pueden rotar
    if not has_scope(getattr(g, "api_key_scopes", []), "admin:keys"):
        return jsonify({
            "error": "Forbidden",
            "message": "Scope requerido: admin:keys",
            "status": 403
        }), 403
    
    try:
        conn = get_conn()
        try:
            # Obtener key actual
            old_key_id = request.api_key_id
            old_row = conn.execute(
                "SELECT key, name, scopes, rate_limit_override, metadata FROM api_keys WHERE id = ?",
                (old_key_id,)
            ).fetchone()
            
            if not old_row:
                return jsonify({
                    "error": "Not Found",
                    "message": "Key actual no encontrada",
                    "status": 404
                }), 404
            
            old_key, name, scopes, rate_limits, metadata = old_row
            
            # Generar nueva key
            new_key = generate_api_key()
            now = datetime.now(timezone.utc).isoformat() + "Z"
            
            # Insertar nueva key con mismos scopes
            conn.execute(
                """
                INSERT INTO api_keys 
                (key, name, scopes, rate_limit_override, metadata, is_active, created_at, last_rotated_at)
                VALUES (?, ?, ?, ?, ?, 1, ?, ?)
                """,
                (new_key, name, scopes, rate_limits, metadata, now, now)
            )
            
            # Desactivar key vieja
            conn.execute(
                "UPDATE api_keys SET is_active = 0, last_rotated_at = ? WHERE id = ?",
                (now, old_key_id)
            )
            
            conn.commit()
            
            return jsonify({
                "old_key": old_key[:20] + "..." if len(old_key) > 20 else old_key,
                "new_key": new_key,
                "message": "Key rotada exitosamente. Actualiza tu aplicación con la nueva key.",
                "rotated_at": now,
                "scopes": json.loads(scopes) if scopes else []
            }), 200
            
        finally:
            conn.close()
            
    except Exception as e:
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e),
            "status": 500
        }), 500


@keys_bp.route("/keys/info", methods=["GET"])
@require_api_key
def get_key_info():
    """
    GET /api/keys/info
    
    Obtiene información de la API key actual.
    
    Response:
        {
            "id": 123,
            "name": "Mobile App",
            "scopes": ["videos:read", "videos:write"],
            "rate_limits": {"videos:generate": 100},
            "created_at": "2026-01-01T00:00:00Z",
            "last_used_at": "2026-12-18T03:00:00Z",
            "requests_count": 1234,
            "expires_at": null,
            "is_active": true
        }
    """
    try:
        conn = get_conn()
        try:
            row = conn.execute(
                """
                SELECT id, name, scopes, rate_limit_override, metadata,
                       created_at, last_used_at, last_rotated_at, expires_at,
                       requests_count, is_active
                FROM api_keys WHERE id = ?
                """,
                (request.api_key_id,)
            ).fetchone()
            
            if not row:
                return jsonify({
                    "error": "Not Found",
                    "message": "Key no encontrada",
                    "status": 404
                }), 404
            
            (key_id, name, scopes, rate_limits, metadata,
             created_at, last_used_at, last_rotated_at, expires_at,
             requests_count, is_active) = row
            
            return jsonify({
                "id": key_id,
                "name": name,
                "scopes": json.loads(scopes) if scopes else [],
                "rate_limits": json.loads(rate_limits) if rate_limits else {},
                "metadata": json.loads(metadata) if metadata else {},
                "created_at": created_at,
                "last_used_at": last_used_at,
                "last_rotated_at": last_rotated_at,
                "expires_at": expires_at,
                "requests_count": requests_count,
                "is_active": bool(is_active),
                "needs_rotation": self._needs_rotation(last_rotated_at)
            })
            
        finally:
            conn.close()
            
    except Exception as e:
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e),
            "status": 500
        }), 500


def _needs_rotation(last_rotated_at: str) -> bool:
    """
    Determina si la key necesita rotación (> 90 días).
    
    Args:
        last_rotated_at: ISO timestamp
    
    Returns:
        True si necesita rotación
    """
    if not last_rotated_at:
        return False
    
    try:
        last_rotated = datetime.fromisoformat(last_rotated_at.replace("Z", "+00:00"))
        days_since = (datetime.now(timezone.utc) - last_rotated).days
        return days_since > 90
    except (ValueError, AttributeError):
        return False
