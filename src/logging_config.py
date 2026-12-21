"""
Configuración centralizada de logging estructurado.
Usar en app.py, app_v2.py, bot_telegram.py como primera línea.

Fase 4 - A3: Telemetría estructurada para Railway
"""
import logging
import os
import sys
from typing import Any

import structlog
from structlog.types import EventDict, Processor


def add_app_context(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    """Agrega contexto de aplicación a cada log."""
    event_dict["app"] = "tiktok-ai-kit"
    event_dict["environment"] = os.getenv("RAILWAY_ENVIRONMENT", "development")
    return event_dict


def setup_logging(service_name: str, level: str = "INFO") -> structlog.BoundLogger:
    """
    Configura logging estructurado para un servicio.
    
    Args:
        service_name: "api", "streamlit", "bot", "worker"
        level: "DEBUG", "INFO", "WARNING", "ERROR"
    
    Returns:
        Logger estructurado configurado para el servicio
    
    Example:
        >>> from logging_config import setup_logging
        >>> logger = setup_logging("api", level="INFO")
        >>> logger.info("server_started", port=8080)
    """
    # Detectar entorno
    is_production = os.getenv("RAILWAY_ENVIRONMENT") is not None
    
    # Procesadores para desarrollo (con colores y formato legible)
    dev_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        add_app_context,
        structlog.dev.ConsoleRenderer()
    ]
    
    # Procesadores para producción (JSON parseable por Railway)
    prod_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        add_app_context,
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer()
    ]
    
    structlog.configure(
        processors=prod_processors if is_production else dev_processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelName(level)
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Configurar stdlib logging para redirigir a structlog
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.getLevelName(level),
    )
    
    # Logger inicial
    logger = structlog.get_logger(service=service_name)
    logger.info("logging_configured", service=service_name, level=level, production=is_production)
    return logger


def get_logger(name: str) -> structlog.BoundLogger:
    """
    Obtiene logger estructurado para un módulo.
    
    Args:
        name: Usualmente __name__ del módulo
    
    Returns:
        Logger estructurado con contexto del módulo
    
    Example:
        >>> from logging_config import get_logger
        >>> logger = get_logger(__name__)
        >>> logger.info("user_action", action="video_created", user_id=123)
    """
    return structlog.get_logger(module=name)
