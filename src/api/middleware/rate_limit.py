"""
Rate limiting middleware.
Limita requests por IP y por API key.
"""

from functools import wraps
from flask import request, jsonify
from datetime import datetime, timedelta, timezone
from collections import defaultdict
import threading

# Rate limit storage (en memoria)
# Format: {identifier: [(timestamp, count), ...]}
_rate_limits = defaultdict(list)
_lock = threading.Lock()

# Límites
RATE_LIMIT_IP = 100  # requests por hora por IP
RATE_LIMIT_API_KEY = 1000  # requests por hora por API key


def _clean_old_entries(entries, window_seconds=3600):
    """Elimina entradas más viejas que la ventana de tiempo."""
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=window_seconds)
    return [entry for entry in entries if entry[0] > cutoff]


def _check_rate_limit(identifier, limit, window_seconds=3600):
    """
    Verifica si el identificador ha excedido el límite.

    Returns:
        (allowed: bool, remaining: int, reset_at: datetime)
    """
    with _lock:
        # Limpiar entradas viejas
        _rate_limits[identifier] = _clean_old_entries(
            _rate_limits[identifier], window_seconds
        )

        # Contar requests en la ventana
        current_count = len(_rate_limits[identifier])

        if current_count >= limit:
            # Límite excedido
            oldest_entry = (
                _rate_limits[identifier][0][0]
                if _rate_limits[identifier]
                else datetime.now(timezone.utc)
            )
            reset_at = oldest_entry + timedelta(seconds=window_seconds)
            return False, 0, reset_at

        # Registrar nuevo request
        _rate_limits[identifier].append((datetime.now(timezone.utc), 1))
        remaining = limit - (current_count + 1)
        reset_at = datetime.now(timezone.utc) + timedelta(seconds=window_seconds)

        return True, remaining, reset_at


def rate_limit_by_ip(limit=RATE_LIMIT_IP):
    """
    Decorator para limitar requests por IP.

    Uso:
        @rate_limit_by_ip()
        def mi_endpoint():
            pass
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Obtener IP del cliente
            ip = request.headers.get("X-Forwarded-For", request.remote_addr)
            if ip:
                ip = ip.split(",")[0].strip()

            identifier = f"ip:{ip}"
            allowed, remaining, reset_at = _check_rate_limit(identifier, limit)

            if not allowed:
                return (
                    jsonify(
                        {
                            "error": "Too Many Requests",
                            "message": f"Límite de {limit} requests por hora excedido para tu IP",
                            "status": 429,
                            "retry_after": int(
                                (reset_at - datetime.now(timezone.utc)).total_seconds()
                            ),
                        }
                    ),
                    429,
                    {
                        "X-RateLimit-Limit": str(limit),
                        "X-RateLimit-Remaining": "0",
                        "X-RateLimit-Reset": str(int(reset_at.timestamp())),
                        "Retry-After": str(
                            int((reset_at - datetime.now(timezone.utc)).total_seconds())
                        ),
                    },
                )

            # Agregar headers de rate limit
            response = f(*args, **kwargs)

            # Si la respuesta es una tupla (body, status), agregar headers
            if isinstance(response, tuple):
                body, status = response[0], response[1]
                headers = response[2] if len(response) > 2 else {}
            else:
                body, status, headers = response, 200, {}

            headers.update(
                {
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": str(remaining),
                    "X-RateLimit-Reset": str(int(reset_at.timestamp())),
                }
            )

            return body, status, headers

        return decorated_function

    return decorator


def rate_limit_by_api_key(limit=RATE_LIMIT_API_KEY):
    """
    Decorator para limitar requests por API key.
    Debe usarse DESPUÉS de @require_api_key.

    Uso:
        @require_api_key
        @rate_limit_by_api_key()
        def mi_endpoint():
            # request.api_key_id está disponible
            pass
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Obtener API key ID del request (seteado por require_api_key)
            if not hasattr(request, "api_key_id"):
                return (
                    jsonify(
                        {
                            "error": "Internal Server Error",
                            "message": "rate_limit_by_api_key debe usarse después de require_api_key",
                            "status": 500,
                        }
                    ),
                    500,
                )

            identifier = f"key:{request.api_key_id}"
            allowed, remaining, reset_at = _check_rate_limit(identifier, limit)

            if not allowed:
                return (
                    jsonify(
                        {
                            "error": "Too Many Requests",
                            "message": f"Límite de {limit} requests por hora excedido para tu API key",
                            "status": 429,
                            "retry_after": int(
                                (reset_at - datetime.now(timezone.utc)).total_seconds()
                            ),
                        }
                    ),
                    429,
                    {
                        "X-RateLimit-Limit": str(limit),
                        "X-RateLimit-Remaining": "0",
                        "X-RateLimit-Reset": str(int(reset_at.timestamp())),
                        "Retry-After": str(
                            int((reset_at - datetime.now(timezone.utc)).total_seconds())
                        ),
                    },
                )

            # Agregar headers de rate limit
            response = f(*args, **kwargs)

            # Si la respuesta es una tupla (body, status), agregar headers
            if isinstance(response, tuple):
                body, status = response[0], response[1]
                headers = response[2] if len(response) > 2 else {}
            else:
                body, status, headers = response, 200, {}

            headers.update(
                {
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": str(remaining),
                    "X-RateLimit-Reset": str(int(reset_at.timestamp())),
                }
            )

            return body, status, headers

        return decorated_function

    return decorator


def clear_rate_limits():
    """Limpia todos los rate limits (útil para tests)."""
    with _lock:
        _rate_limits.clear()
