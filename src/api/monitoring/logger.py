"""
Logger estructurado para la API.
Registra eventos, errores y métricas en formato JSON.
"""
import logging
import json
from datetime import datetime, timezone
from typing import Any, Optional
from pathlib import Path

# Directorio de logs
LOGS_DIR = Path("logs")
LOGS_DIR.mkdir(exist_ok=True)

# Logger principal
logger = logging.getLogger("tiktok_api")
logger.setLevel(logging.INFO)

# Handler para archivo JSON
class JSONFormatter(logging.Formatter):
    """Formatea logs como JSON."""
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        
        # Agregar info extra si existe
        if hasattr(record, 'extra'):
            log_data.update(record.extra)
        
        # Agregar exception si existe
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_data)

# Handler para archivo
file_handler = logging.FileHandler(LOGS_DIR / "api.log")
file_handler.setFormatter(JSONFormatter())
logger.addHandler(file_handler)

# Handler para consola (desarrollo)
console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
))
logger.addHandler(console_handler)

def log_request(endpoint: str, method: str, status_code: int, 
                duration_ms: float, **extra):
    """
    Registra un request HTTP.
    
    Args:
        endpoint: Ruta del endpoint
        method: HTTP method
        status_code: Código de respuesta
        duration_ms: Duración en milisegundos
        **extra: Datos adicionales (api_key_id, ip, etc)
    """
    logger.info(
        f"{method} {endpoint} {status_code} - {duration_ms:.2f}ms",
        extra={
            "event": "http_request",
            "endpoint": endpoint,
            "method": method,
            "status_code": status_code,
            "duration_ms": duration_ms,
            **extra
        }
    )

def log_error(message: str, error: Exception, **extra):
    """
    Registra un error.
    
    Args:
        message: Descripción del error
        error: Excepción capturada
        **extra: Contexto adicional
    """
    logger.error(
        message,
        exc_info=error,
        extra={
            "event": "error",
            "error_type": type(error).__name__,
            **extra
        }
    )

def log_cache_hit(key: str, **extra):
    """Registra un cache hit."""
    logger.debug(
        f"Cache hit: {key}",
        extra={
            "event": "cache_hit",
            "cache_key": key,
            **extra
        }
    )

def log_cache_miss(key: str, **extra):
    """Registra un cache miss."""
    logger.debug(
        f"Cache miss: {key}",
        extra={
            "event": "cache_miss",
            "cache_key": key,
            **extra
        }
    )

def log_rate_limit_exceeded(identifier: str, limit: int, **extra):
    """Registra cuando se excede rate limit."""
    logger.warning(
        f"Rate limit exceeded: {identifier} (limit: {limit})",
        extra={
            "event": "rate_limit_exceeded",
            "identifier": identifier,
            "limit": limit,
            **extra
        }
    )
