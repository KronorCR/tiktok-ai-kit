"""
Tests de cache en memoria.
"""
import pytest
from src.api.cache import (
    get, set, delete, clear,
    cleanup_expired, get_stats,
    video_generation_key, historia_key
)

def setup_function():
    """Limpiar cache antes de cada test."""
    clear()

def test_cache_set_and_get():
    """Guardar y recuperar del cache."""
    set("test_key", {"data": "value"})
    result = get("test_key")
    
    assert result == {"data": "value"}

def test_cache_miss():
    """Key que no existe retorna None."""
    result = get("nonexistent")
    assert result is None

def test_cache_delete():
    """Eliminar una key del cache."""
    set("test_key", "value")
    assert get("test_key") == "value"
    
    deleted = delete("test_key")
    assert deleted is True
    assert get("test_key") is None

def test_cache_clear():
    """Limpiar todo el cache."""
    set("key1", "value1")
    set("key2", "value2")
    
    count = clear()
    assert count == 2
    assert get("key1") is None
    assert get("key2") is None

def test_cache_expiry():
    """Entradas expiradas no se retornan."""
    # TTL muy corto (0.0001 horas = 0.36 segundos)
    set("test_key", "value", ttl_hours=0.0001)
    
    # Inmediatamente debe existir
    assert get("test_key") == "value"
    
    # Después de 1 segundo debe expirar
    import time
    time.sleep(1)
    
    assert get("test_key") is None

def test_cache_keys_consistency():
    """Mismo input genera misma key."""
    key1 = video_generation_key("nueva_historia", "Un gato volador", "es")
    key2 = video_generation_key("nueva_historia", "Un gato volador", "es")
    
    assert key1 == key2

def test_cache_keys_different_inputs():
    """Inputs diferentes generan keys diferentes."""
    key1 = video_generation_key("nueva_historia", "Un gato", "es")
    key2 = video_generation_key("nueva_historia", "Un perro", "es")
    
    assert key1 != key2

def test_get_stats():
    """Obtener estadísticas del cache."""
    set("key1", "value1")
    set("key2", "value2")
    
    stats = get_stats()
    
    assert stats["total_entries"] == 2
    assert stats["expired_entries"] == 0
    assert stats["memory_estimate_kb"] > 0

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
