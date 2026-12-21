"""
Middleware para agregar request_id único a cada petición HTTP.
Fase 4 - A3: Request tracing para debugging en Railway.
"""
import time
import uuid
from flask import Flask, g, request
import structlog


def setup_request_tracing(app: Flask) -> None:
    """
    Configura middleware de tracing para la aplicación Flask.
    
    - Genera request_id único (o usa header X-Request-ID del cliente)
    - Bind a contexto de structlog (disponible en todos los logs del request)
    - Log de inicio y fin de cada request con métricas
    
    Args:
        app: Aplicación Flask
    
    Example:
        >>> from api.middleware.request_id import setup_request_tracing
        >>> app = Flask(__name__)
        >>> setup_request_tracing(app)
    """
    
    @app.before_request
    def add_request_id():
        """Genera request_id único y lo agrega al contexto de Flask y structlog."""
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        g.request_id = request_id
        g.request_start_time = time.time()
        
        # Bind a contexto de structlog (disponible en todos los logs del request)
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=request.path,
            ip=request.remote_addr,
            user_agent=request.headers.get("User-Agent", "unknown")[:100]  # Truncar UA
        )
        
        # Log de inicio de request
        logger = structlog.get_logger()
        logger.info(
            "request_started",
            content_length=request.content_length,
            content_type=request.content_type
        )
    
    @app.after_request
    def log_request(response):
        """Log de cada request con métricas de timing."""
        # Calcular latencia
        latency_ms = int((time.time() - g.get("request_start_time", time.time())) * 1000)
        
        logger = structlog.get_logger()
        logger.info(
            "request_completed",
            status_code=response.status_code,
            content_length=response.content_length,
            latency_ms=latency_ms
        )
        
        # Agregar header de request_id a la respuesta
        response.headers["X-Request-ID"] = g.get("request_id", "unknown")
        
        return response
    
    @app.errorhandler(Exception)
    def log_exception(error):
        """Log de excepciones no capturadas."""
        logger = structlog.get_logger()
        logger.error(
            "request_exception",
            error_type=type(error).__name__,
            error_msg=str(error),
            exc_info=True
        )
        # Re-raise para que Flask maneje el error normalmente
        raise
