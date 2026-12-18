"""
Inicialización de Sentry para error tracking.
"""
import os
import sentry_sdk
from sentry_sdk.integrations.flask import FlaskIntegration
from sentry_sdk.integrations.logging import LoggingIntegration


def init_sentry(app=None):
    """
    Inicializa Sentry si SENTRY_DSN está configurado.
    
    Args:
        app: Flask app (opcional, para integración)
    """
    sentry_dsn = os.getenv("SENTRY_DSN")
    
    if not sentry_dsn:
        print("[INFO] Sentry no configurado (SENTRY_DSN vacío)")
        return False
    
    environment = os.getenv("SENTRY_ENVIRONMENT", "production")
    release = os.getenv("SENTRY_RELEASE", "tiktok-ai-kit@1.1.0")
    
    # Configuración de Sentry
    sentry_sdk.init(
        dsn=sentry_dsn,
        environment=environment,
        release=release,
        
        # Integrations
        integrations=[
            FlaskIntegration(
                transaction_style="url"  # Agrupar por ruta, no por parámetros
            ),
            LoggingIntegration(
                level=None,  # Capturar logs de WARNING hacia arriba
                event_level=None  # Enviar ERROR como eventos
            )
        ],
        
        # Performance monitoring (10% de requests)
        traces_sample_rate=0.1,
        
        # Filtrar datos sensibles
        send_default_pii=False,
        
        # Límite de eventos (evitar costos excesivos)
        max_breadcrumbs=50,
        
        # Excluir health checks del tracing
        ignore_errors=[
            KeyboardInterrupt,
        ],
        
        # Custom tags
        default_tags={
            "component": "api"
        }
    )
    
    print(f"[INFO] Sentry inicializado: {environment} @ {release}")
    return True


def capture_exception(error: Exception, context: dict = None):
    """
    Captura una excepción en Sentry con contexto adicional.
    
    Args:
        error: Excepción a reportar
        context: Dict con contexto adicional (user, request, etc.)
    """
    if context:
        with sentry_sdk.push_scope() as scope:
            for key, value in context.items():
                scope.set_context(key, value)
            sentry_sdk.capture_exception(error)
    else:
        sentry_sdk.capture_exception(error)


def capture_message(message: str, level: str = "info", context: dict = None):
    """
    Captura un mensaje en Sentry.
    
    Args:
        message: Mensaje a reportar
        level: Nivel (debug, info, warning, error, fatal)
        context: Dict con contexto adicional
    """
    if context:
        with sentry_sdk.push_scope() as scope:
            for key, value in context.items():
                scope.set_context(key, value)
            sentry_sdk.capture_message(message, level=level)
    else:
        sentry_sdk.capture_message(message, level=level)


def set_user(user_id: str, api_key_id: str = None):
    """
    Asocia un usuario a los eventos de Sentry.
    
    Args:
        user_id: ID del usuario
        api_key_id: ID de la API key (opcional)
    """
    sentry_sdk.set_user({
        "id": user_id,
        "api_key_id": api_key_id
    })


def add_breadcrumb(message: str, category: str = "action", level: str = "info", data: dict = None):
    """
    Agrega un breadcrumb para contexto de errores.
    
    Args:
        message: Descripción del breadcrumb
        category: Categoría (http, db, auth, etc.)
        level: Nivel (debug, info, warning, error)
        data: Datos adicionales
    """
    sentry_sdk.add_breadcrumb(
        message=message,
        category=category,
        level=level,
        data=data or {}
    )
