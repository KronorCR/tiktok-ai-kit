"""
Tests para endpoints de health check (Fase 9).
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from api.app import create_app

@pytest.fixture
def client():
    """Cliente de pruebas Flask."""
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

def test_health_check(client):
    """GET /api/health debe responder 200 con status ok."""
    response = client.get("/api/health")
    assert response.status_code == 200
    
    data = response.get_json()
    assert data["status"] == "ok"
    assert "timestamp" in data
    assert "version" in data

def test_system_status(client):
    """GET /api/status debe responder con métricas del sistema."""
    response = client.get("/api/status")
    assert response.status_code == 200
    
    data = response.get_json()
    assert data["status"] == "ok"
    assert "system" in data
    assert "services" in data
    
    # Verificar métricas del sistema
    system = data["system"]
    assert "cpu_percent" in system
    assert "memory" in system
    assert "disk" in system
    
    # Verificar servicios
    services = data["services"]
    assert "database" in services
    assert "llm_providers" in services

def test_404_not_found(client):
    """Endpoint inexistente debe responder 404."""
    response = client.get("/api/nonexistent")
    assert response.status_code == 404
    
    data = response.get_json()
    assert data["error"] == "Not Found"
    assert data["status"] == 404
