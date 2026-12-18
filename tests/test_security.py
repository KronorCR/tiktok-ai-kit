"""
Tests de middleware de seguridad.
"""
import pytest
from src.api.middleware.security import sanitize_string

def test_sanitize_string_normal():
    """String normal pasa sin cambios (excepto escape HTML)."""
    result = sanitize_string("Una historia sobre gatos")
    assert result == "Una historia sobre gatos"

def test_sanitize_string_html_escape():
    """HTML tags son escapados."""
    result = sanitize_string("<p>Texto</p>")
    assert "&lt;p&gt;" in result
    assert "&lt;/p&gt;" in result

def test_sanitize_string_sql_injection():
    """Detecta SQL injection."""
    with pytest.raises(ValueError, match="SQL"):
        sanitize_string("' OR 1=1 --")

def test_sanitize_string_xss():
    """Detecta XSS."""
    with pytest.raises(ValueError, match="XSS"):
        sanitize_string("<script>alert('xss')</script>")

def test_sanitize_string_max_length():
    """Respeta límite de longitud."""
    with pytest.raises(ValueError, match="demasiado largo"):
        sanitize_string("A" * 11000, max_length=10000)

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
