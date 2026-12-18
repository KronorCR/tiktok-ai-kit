"""
Middleware para agregar Request-ID único a cada request.
Útil para tracing y correlación de logs.
"""
import uuid
from flask import request, g
from functools import wraps


def generate_request_id():
    """Genera un ID único para el request."""
    return str(uuid.uuid4())


def request_id_middleware(app):
    """
    Middleware que agrega Request-ID a cada request.
    
    - Lee X-Request-ID del header si existe
    - Genera uno nuevo si no existe
    - Lo guarda en flask.g para acceso en la app
    - Lo incluye en response headers
    """
    @app.before_request
    def before_request():
        # Obtener Request-ID del header o generar uno nuevo
        request_id = request.headers.get("X-Request-ID", generate_request_id())
        
        # Guardar en g para acceso en toda la app
        g.request_id = request_id
        
        # Agregar a Sentry breadcrumb si está configurado
        try:
            from src.api.monitoring.sentry_init import add_breadcrumb
            add_breadcrumb(
                message=f"Request started: {request.method} {request.path}",
                category="http",
                data={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.path,
                    "ip": request.remote_addr
                }
            )
        except ImportError:
            pass
    
    @app.after_request
    def after_request(response):
        # Agregar Request-ID al response header
        if hasattr(g, "request_id"):
            response.headers["X-Request-ID"] = g.request_id
        
        return response


def get_request_id() -> str:
    """
    Obtiene el Request-ID del request actual.
    
    Returns:
        Request-ID o "unknown" si no hay request activo
    """
    return getattr(g, "request_id", "unknown")


def with_request_id(func):
    """
    Decorador que inyecta request_id como argumento.
    
    Uso:
        @with_request_id
        def mi_funcion(request_id):
            print(f"Request: {request_id}")
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        kwargs["request_id"] = get_request_id()
        return func(*args, **kwargs)
    return wrapper
