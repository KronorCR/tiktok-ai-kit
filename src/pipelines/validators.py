"""
Validadores reutilizables para pipelines.
Fase 5 - A5: Funciones de validación compartidas.

Functions:
    - validate_modo: Verifica que modo sea válido
    - validate_estilo: Verifica que estilo esté configurado
    - validate_historia: Verifica que historia esté completa
    - validate_breakdown: Verifica que breakdown exista
    - validate_video_referencia: Verifica que video de referencia exista
"""
from typing import Any

from constants import MODOS_INFO


def validate_modo(proyecto: dict[str, Any]) -> bool:
    """
    Valida que el modo del proyecto sea válido.
    
    Args:
        proyecto: Diccionario con estado del proyecto
    
    Returns:
        True si modo es válido, False en caso contrario
    
    Example:
        >>> validate_modo({"modo": "nueva_historia"})
        True
        >>> validate_modo({"modo": "invalido"})
        False
    """
    modo = proyecto.get("modo")
    return modo in MODOS_INFO


def validate_estilo(proyecto: dict[str, Any]) -> bool:
    """
    Valida que el estilo esté configurado correctamente.
    
    Args:
        proyecto: Diccionario con estado del proyecto
    
    Returns:
        True si estilo es válido, False en caso contrario
    
    Validation Rules:
        - estilo_id debe existir
        - Si estilo_id == "estilo_propio", estilo_custom_imagen debe existir
    
    Example:
        >>> validate_estilo({"estilo_id": "minimalista"})
        True
        >>> validate_estilo({"estilo_id": "estilo_propio", "estilo_custom_imagen": "path.jpg"})
        True
        >>> validate_estilo({"estilo_id": "estilo_propio"})
        False
    """
    estilo_id = proyecto.get("estilo_id")
    
    if not estilo_id:
        return False
    
    # Si es estilo propio, debe tener imagen custom
    if estilo_id == "estilo_propio":
        return bool(proyecto.get("estilo_custom_imagen"))
    
    return True


def validate_historia(proyecto: dict[str, Any]) -> bool:
    """
    Valida que la historia elegida esté completa.
    
    Args:
        proyecto: Diccionario con estado del proyecto
    
    Returns:
        True si historia es válida, False en caso contrario
    
    Validation Rules:
        - version_elegida debe existir
        - version_elegida debe tener sinopsis y titulo
    
    Example:
        >>> validate_historia({
        ...     "version_elegida": {
        ...         "sinopsis": "...",
        ...         "titulo": "Mi Historia"
        ...     }
        ... })
        True
    """
    elegida = proyecto.get("version_elegida")
    
    if not isinstance(elegida, dict):
        return False
    
    return bool(elegida.get("sinopsis")) and bool(elegida.get("titulo"))


def validate_breakdown(proyecto: dict[str, Any]) -> bool:
    """
    Valida que el desglose (breakdown) exista.
    
    Args:
        proyecto: Diccionario con estado del proyecto
    
    Returns:
        True si breakdown existe, False en caso contrario
    
    Example:
        >>> validate_breakdown({"breakdown": {"planos": [...]}})
        True
        >>> validate_breakdown({})
        False
    """
    breakdown = proyecto.get("breakdown")
    return isinstance(breakdown, dict) and len(breakdown) > 0


def validate_video_referencia(proyecto: dict[str, Any]) -> bool:
    """
    Valida que video de referencia exista (para remake/segunda_parte).
    
    Args:
        proyecto: Diccionario con estado del proyecto
    
    Returns:
        True si video_referencia existe y es válido, False en caso contrario
    
    Example:
        >>> validate_video_referencia({"video_referencia": "path/to/video.mp4"})
        True
        >>> validate_video_referencia({})
        False
    """
    video_ref = proyecto.get("video_referencia")
    return isinstance(video_ref, str) and len(video_ref) > 0


def validate_ficha(proyecto: dict[str, Any]) -> bool:
    """
    Valida que la ficha maestra exista y tenga estructura mínima.
    
    Args:
        proyecto: Diccionario con estado del proyecto
    
    Returns:
        True si ficha es válida, False en caso contrario
    
    Validation Rules:
        - ficha debe existir
        - ficha debe ser dict
        - ficha debe tener keys esenciales
    
    Example:
        >>> validate_ficha({
        ...     "ficha": {
        ...         "duracion_s": 60,
        ...         "personajes": [...],
        ...         "planos": [...]
        ...     }
        ... })
        True
    """
    ficha = proyecto.get("ficha")
    
    if not isinstance(ficha, dict):
        return False
    
    # Verificar keys esenciales
    required_keys = ["duracion_s", "personajes", "planos"]
    return all(key in ficha for key in required_keys)


def validate_idea(proyecto: dict[str, Any]) -> bool:
    """
    Valida que la idea inicial esté presente (para nueva_historia).
    
    Args:
        proyecto: Diccionario con estado del proyecto
    
    Returns:
        True si idea existe y no está vacía, False en caso contrario
    
    Example:
        >>> validate_idea({"idea": "Un gato que viaja en el tiempo"})
        True
        >>> validate_idea({"idea": ""})
        False
    """
    idea = proyecto.get("idea")
    return isinstance(idea, str) and len(idea.strip()) > 0
