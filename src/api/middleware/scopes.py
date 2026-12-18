"""
Sistema de scopes para control granular de permisos.
"""
from functools import wraps
from flask import request, jsonify, g
import json
from typing import List, Optional


# Scopes disponibles
SCOPES = {
    # Videos
    "videos:read": "Listar y consultar videos",
    "videos:write": "Generar nuevos videos",
    "videos:delete": "Eliminar videos",
    
    # Métricas
    "metrics:read": "Consultar métricas de uso",
    
    # Admin
    "admin:health": "Ver dashboard de salud",
    "admin:logs": "Ver logs del sistema",
    "admin:keys": "Gestionar API keys",
    "admin:*": "Acceso admin completo",
    
    # Wildcard
    "videos:*": "Acceso completo a videos",
    "*": "Acceso completo a todo"
}


def parse_scopes(scopes_json: str) -> List[str]:
    """
    Parsea scopes desde JSON string.
    
    Args:
        scopes_json: JSON array de scopes, ej: '["videos:read", "metrics:read"]'
    
    Returns:
        Lista de scopes
    """
    try:
        if not scopes_json:
            return []
        scopes = json.loads(scopes_json)
        return scopes if isinstance(scopes, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


def has_scope(user_scopes: List[str], required_scope: str) -> bool:
    """
    Verifica si el usuario tiene el scope requerido.
    
    Args:
        user_scopes: Scopes del usuario
        required_scope: Scope requerido (ej: "videos:write")
    
    Returns:
        True si tiene permiso
    
    Lógica:
        - "*" da acceso a todo
        - "videos:*" da acceso a videos:read, videos:write, videos:delete
        - "admin:*" da acceso a todos los admin:*
    """
    if not required_scope:
        return True
    
    # Acceso total
    if "*" in user_scopes:
        return True
    
    # Scope exacto
    if required_scope in user_scopes:
        return True
    
    # Wildcard por recurso (ej: "videos:*" incluye "videos:read")
    resource, action = required_scope.split(":", 1) if ":" in required_scope else (required_scope, "*")
    wildcard_scope = f"{resource}:*"
    
    if wildcard_scope in user_scopes:
        return True
    
    return False


def require_scope(scope: str):
    """
    Decorador que valida que la API key tenga el scope requerido.
    
    Uso:
        @app.route("/api/videos/generate")
        @require_api_key
        @require_scope("videos:write")
        def generate_video():
            ...
    
    Args:
        scope: Scope requerido (ej: "videos:write")
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Obtener scopes del request (agregados por require_api_key)
            if not hasattr(g, "api_key_scopes"):
                return jsonify({
                    "error": "Forbidden",
                    "message": "API key sin scopes configurados",
                    "status": 403
                }), 403
            
            user_scopes = g.api_key_scopes
            
            # Validar scope
            if not has_scope(user_scopes, scope):
                return jsonify({
                    "error": "Forbidden",
                    "message": f"Scope requerido: {scope}",
                    "required_scope": scope,
                    "your_scopes": user_scopes,
                    "status": 403
                }), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def require_any_scope(*scopes: str):
    """
    Decorador que valida que la API key tenga AL MENOS UNO de los scopes.
    
    Uso:
        @require_any_scope("videos:read", "admin:*")
        def list_videos():
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(g, "api_key_scopes"):
                return jsonify({
                    "error": "Forbidden",
                    "message": "API key sin scopes configurados",
                    "status": 403
                }), 403
            
            user_scopes = g.api_key_scopes
            
            # Validar que tenga al menos uno
            has_any = any(has_scope(user_scopes, s) for s in scopes)
            
            if not has_any:
                return jsonify({
                    "error": "Forbidden",
                    "message": f"Requiere uno de estos scopes: {', '.join(scopes)}",
                    "required_scopes": list(scopes),
                    "your_scopes": user_scopes,
                    "status": 403
                }), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def require_all_scopes(*scopes: str):
    """
    Decorador que valida que la API key tenga TODOS los scopes.
    
    Uso:
        @require_all_scopes("videos:write", "metrics:read")
        def complex_operation():
            ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(g, "api_key_scopes"):
                return jsonify({
                    "error": "Forbidden",
                    "message": "API key sin scopes configurados",
                    "status": 403
                }), 403
            
            user_scopes = g.api_key_scopes
            
            # Validar que tenga todos
            missing = [s for s in scopes if not has_scope(user_scopes, s)]
            
            if missing:
                return jsonify({
                    "error": "Forbidden",
                    "message": f"Faltan scopes: {', '.join(missing)}",
                    "required_scopes": list(scopes),
                    "missing_scopes": missing,
                    "your_scopes": user_scopes,
                    "status": 403
                }), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def get_scopes_for_key(api_key: str, conn) -> Optional[List[str]]:
    """
    Obtiene los scopes de una API key desde la BD.
    
    Args:
        api_key: La API key
        conn: Conexión a BD
    
    Returns:
        Lista de scopes o None si la key no existe
    """
    try:
        row = conn.execute(
            "SELECT scopes FROM api_keys WHERE key = ? AND is_active = 1",
            (api_key,)
        ).fetchone()
        
        if not row:
            return None
        
        return parse_scopes(row[0])
    except Exception:
        return None
