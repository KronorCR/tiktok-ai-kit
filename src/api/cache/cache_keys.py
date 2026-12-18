"""
Helpers para generar cache keys consistentes.
"""
from .memory_cache import _make_cache_key

def video_generation_key(mode: str, prompt: str, language: str) -> str:
    """
    Key para generación de videos.
    
    Mismo prompt + mode + language = mismo video cacheado.
    """
    return _make_cache_key(
        "video_gen",
        mode=mode,
        prompt=prompt.strip().lower(),
        language=language
    )

def historia_key(prompt: str, language: str) -> str:
    """Key para historias generadas."""
    return _make_cache_key(
        "historia",
        prompt=prompt.strip().lower(),
        language=language
    )

def metrics_key(endpoint: str, days: int) -> str:
    """Key para métricas."""
    return _make_cache_key(
        "metrics",
        endpoint=endpoint,
        days=days
    )
