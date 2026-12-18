"""
Cache en memoria con TTL.
Almacena historias generadas para evitar regenerar lo mismo.
"""
from datetime import datetime, timedelta
from typing import Any, Optional
import threading
import hashlib
import json

# Storage del cache
# Format: {key: (value, expiry_time)}
_cache = {}
_lock = threading.Lock()

DEFAULT_TTL_HOURS = 24

def _make_cache_key(prefix: str, **kwargs) -> str:
    """
    Genera una key de cache determinística.
    
    Args:
        prefix: Namespace del cache (ej: "historia", "video")
        **kwargs: Parámetros que definen el contenido único
    
    Returns:
        Hash SHA256 del contenido
    """
    # Serializar kwargs de forma determinística
    content = json.dumps(kwargs, sort_keys=True)
    hash_obj = hashlib.sha256(f"{prefix}:{content}".encode())
    return hash_obj.hexdigest()

def get(key: str) -> Optional[Any]:
    """
    Obtiene un valor del cache si existe y no ha expirado.
    
    Returns:
        El valor cacheado o None si no existe/expiró
    """
    with _lock:
        if key not in _cache:
            return None
        
        value, expiry = _cache[key]
        
        # Verificar si expiró
        if datetime.utcnow() > expiry:
            # Eliminar entrada expirada
            del _cache[key]
            return None
        
        return value

def set(key: str, value: Any, ttl_hours: int = DEFAULT_TTL_HOURS) -> None:
    """
    Guarda un valor en el cache con TTL.
    
    Args:
        key: Key del cache
        value: Valor a cachear (debe ser serializable)
        ttl_hours: Tiempo de vida en horas
    """
    with _lock:
        expiry = datetime.utcnow() + timedelta(hours=ttl_hours)
        _cache[key] = (value, expiry)

def delete(key: str) -> bool:
    """
    Elimina una key del cache.
    
    Returns:
        True si se eliminó, False si no existía
    """
    with _lock:
        if key in _cache:
            del _cache[key]
            return True
        return False

def clear() -> int:
    """
    Limpia todo el cache.
    
    Returns:
        Número de entradas eliminadas
    """
    with _lock:
        count = len(_cache)
        _cache.clear()
        return count

def cleanup_expired() -> int:
    """
    Elimina todas las entradas expiradas.
    Útil para liberar memoria periódicamente.
    
    Returns:
        Número de entradas eliminadas
    """
    with _lock:
        now = datetime.utcnow()
        expired_keys = [
            key for key, (_, expiry) in _cache.items()
            if now > expiry
        ]
        
        for key in expired_keys:
            del _cache[key]
        
        return len(expired_keys)

def get_stats() -> dict:
    """
    Obtiene estadísticas del cache.
    
    Returns:
        {
            "total_entries": int,
            "expired_entries": int,
            "memory_estimate_kb": float
        }
    """
    with _lock:
        now = datetime.utcnow()
        
        total = len(_cache)
        expired = sum(1 for _, (_, expiry) in _cache.items() if now > expiry)
        
        # Estimación simple de memoria (muy aproximada)
        memory_kb = sum(
            len(str(key)) + len(str(value))
            for key, (value, _) in _cache.items()
        ) / 1024.0
        
        return {
            "total_entries": total,
            "expired_entries": expired,
            "memory_estimate_kb": round(memory_kb, 2)
        }
