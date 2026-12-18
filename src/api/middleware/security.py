"""
Middleware de seguridad adicional.
Input sanitization, SQL injection prevention, XSS protection.
"""

from functools import wraps
from flask import request, jsonify
import re
import html

# Patrones sospechosos
SQL_INJECTION_PATTERNS = [
    r"(\bOR\b.*=.*)",
    r"(\bUNION\b.*\bSELECT\b)",
    r"(--\s*$)",
    r"(/\*.*\*/)",
    r"(\bDROP\b.*\bTABLE\b)",
    r"(\bEXEC\b.*\()",
]

XSS_PATTERNS = [
    r"<script[^>]*>.*?</script>",
    r"javascript:",
    r"onerror\s*=",
    r"onload\s*=",
]


def sanitize_string(text: str, max_length: int = 10000) -> str:
    """
    Sanitiza un string de input.

    Args:
        text: String a sanitizar
        max_length: Longitud máxima permitida

    Returns:
        String sanitizado

    Raises:
        ValueError: Si se detecta contenido malicioso
    """
    if not text:
        return text

    # Límite de longitud
    if len(text) > max_length:
        raise ValueError(f"Input demasiado largo (max: {max_length})")

    # Detectar SQL injection
    for pattern in SQL_INJECTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            raise ValueError("Input contiene patrón SQL sospechoso")

    # Detectar XSS
    for pattern in XSS_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            raise ValueError("Input contiene patrón XSS sospechoso")

    # Escapar HTML
    return html.escape(text)


def validate_input(fields: dict):
    """
    Decorator para validar inputs de un endpoint.

    Uso:
        @validate_input({
            'prompt': {'required': True, 'max_length': 1000},
            'mode': {'required': True, 'allowed': ['nueva_historia', 'remake']}
        })
        def mi_endpoint():
            # Aquí los inputs ya están validados
            pass
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                data = request.get_json() if request.is_json else {}
            except Exception:
                return (
                    jsonify(
                        {
                            "error": "Bad Request",
                            "message": "JSON inválido",
                            "status": 400,
                        }
                    ),
                    400,
                )

            # Validar cada campo
            for field_name, rules in fields.items():
                value = data.get(field_name)

                # Required
                if rules.get("required") and not value:
                    return (
                        jsonify(
                            {
                                "error": "Bad Request",
                                "message": f"Campo '{field_name}' es requerido",
                                "status": 400,
                            }
                        ),
                        400,
                    )

                if value:
                    # Type
                    expected_type = rules.get("type", str)
                    if not isinstance(value, expected_type):
                        return (
                            jsonify(
                                {
                                    "error": "Bad Request",
                                    "message": f"Campo '{field_name}' debe ser tipo {expected_type.__name__}",
                                    "status": 400,
                                }
                            ),
                            400,
                        )

                    # String validation
                    if isinstance(value, str):
                        try:
                            # Sanitize
                            max_len = rules.get("max_length", 10000)
                            sanitized = sanitize_string(value, max_len)
                            data[field_name] = sanitized
                        except ValueError as e:
                            return (
                                jsonify(
                                    {
                                        "error": "Bad Request",
                                        "message": f"Campo '{field_name}' inválido: {str(e)}",
                                        "status": 400,
                                    }
                                ),
                                400,
                            )

                    # Allowed values
                    if "allowed" in rules:
                        if value not in rules["allowed"]:
                            return (
                                jsonify(
                                    {
                                        "error": "Bad Request",
                                        "message": f"Campo '{field_name}' debe ser uno de: {rules['allowed']}",
                                        "status": 400,
                                    }
                                ),
                                400,
                            )

            # Guardar data sanitizada en request
            request.sanitized_data = data

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def cors_headers():
    """
    Agrega headers de seguridad CORS apropiados.

    Headers:
        X-Content-Type-Options: nosniff
        X-Frame-Options: DENY
        X-XSS-Protection: 1; mode=block
        Strict-Transport-Security: max-age=31536000
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            response = f(*args, **kwargs)

            # Si es tupla (body, status), convertir a Response
            if isinstance(response, tuple):
                from flask import make_response

                response = make_response(*response)

            # Agregar security headers
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["X-XSS-Protection"] = "1; mode=block"

            # HSTS solo en HTTPS
            if request.is_secure:
                response.headers["Strict-Transport-Security"] = (
                    "max-age=31536000; includeSubDomains"
                )

            return response

        return decorated_function

    return decorator
