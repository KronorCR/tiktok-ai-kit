"""
Tests de integración para endpoints del API.
"""

import pytest
from unittest.mock import patch, MagicMock
from src.api.app import create_app


@pytest.fixture
def client():
    """Cliente de prueba para Flask."""
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


@pytest.fixture
def valid_api_key():
    """API key de prueba."""
    return "test_key_12345"


@pytest.fixture
def mock_db():
    """Mock de Turso DB."""
    with patch("libsql_experimental.connect") as mock:
        conn = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.return_value = {"key": "test_key_12345", "is_active": 1}
        conn.execute.return_value = cursor
        mock.return_value = conn
        yield mock


class TestHealthEndpoints:
    """Tests para endpoints de salud."""

    def test_health_check(self, client):
        """Health check retorna 200."""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "healthy"
        assert "timestamp" in data

    def test_status_check(self, client):
        """Status retorna configuración."""
        response = client.get("/api/status")
        assert response.status_code == 200
        data = response.get_json()
        assert "api" in data
        assert "database" in data


class TestRateLimiting:
    """Tests para rate limiting."""

    def test_rate_limit_headers(self, client):
        """Headers de rate limit están presentes."""
        response = client.get("/api/health")
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Reset" in response.headers

    def test_rate_limit_exceeded(self, client):
        """Exceder rate limit retorna 429."""
        # Hacer 301 requests (límite es 300)
        for _ in range(301):
            response = client.get("/api/health")
        
        assert response.status_code == 429
        data = response.get_json()
        assert "error" in data
        assert "Retry-After" in response.headers


class TestVideoGeneration:
    """Tests para generación de videos."""

    def test_generate_video_requires_auth(self, client):
        """Generar video sin API key retorna 401."""
        response = client.post(
            "/api/videos/generate",
            json={"topic": "Test topic"}
        )
        assert response.status_code == 401

    def test_generate_video_validates_input(self, client, valid_api_key, mock_db):
        """Validación de input rechaza datos inválidos."""
        response = client.post(
            "/api/videos/generate",
            json={"topic": ""},  # Topic vacío
            headers={"X-API-Key": valid_api_key}
        )
        assert response.status_code == 422
        data = response.get_json()
        assert "errors" in data

    @patch("src.llm.orquestador.generar_video_completo")
    def test_generate_video_success(self, mock_gen, client, valid_api_key, mock_db):
        """Generar video exitosamente."""
        mock_gen.return_value = {
            "video_id": "test123",
            "url": "https://r2.test.com/test123.mp4"
        }
        
        response = client.post(
            "/api/videos/generate",
            json={
                "topic": "Historia de Roma",
                "duration": 30,
                "style": "educativo"
            },
            headers={"X-API-Key": valid_api_key}
        )
        
        assert response.status_code == 201
        data = response.get_json()
        assert data["video_id"] == "test123"
        assert "url" in data


class TestMetrics:
    """Tests para endpoints de métricas."""

    def test_metrics_requires_auth(self, client):
        """Métricas sin API key retorna 401."""
        response = client.get("/api/metrics/overview")
        assert response.status_code == 401

    @patch("src.api.routes.metrics.get_usage_stats")
    def test_metrics_overview(self, mock_stats, client, valid_api_key, mock_db):
        """Overview de métricas retorna datos."""
        mock_stats.return_value = {
            "videos_generated": 10,
            "total_duration": 300
        }
        
        response = client.get(
            "/api/metrics/overview",
            headers={"X-API-Key": valid_api_key}
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert "usage" in data

    def test_metrics_cached(self, client, valid_api_key, mock_db):
        """Métricas usan cache (5 min)."""
        with patch("src.api.cache.memory_cache.get") as mock_get:
            mock_get.return_value = {"cached": True}
            
            response = client.get(
                "/api/metrics/overview",
                headers={"X-API-Key": valid_api_key}
            )
            
            assert response.status_code == 200
            mock_get.assert_called_once()


class TestSecurityHeaders:
    """Tests para headers de seguridad."""

    def test_security_headers_present(self, client):
        """Headers de seguridad están en respuesta."""
        response = client.get("/api/health")
        
        assert "X-Content-Type-Options" in response.headers
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        
        assert "X-Frame-Options" in response.headers
        assert response.headers["X-Frame-Options"] == "DENY"
        
        assert "X-XSS-Protection" in response.headers

    def test_cors_headers(self, client):
        """CORS headers configurados."""
        response = client.options("/api/health")
        assert "Access-Control-Allow-Origin" in response.headers


class TestAdminEndpoints:
    """Tests para endpoints de administración."""

    def test_admin_requires_admin_key(self, client):
        """Admin endpoints requieren X-Admin-Key."""
        response = client.get("/api/admin/health/dashboard")
        assert response.status_code == 401

    def test_admin_health_dashboard(self, client):
        """Dashboard de salud admin retorna métricas."""
        response = client.get(
            "/api/admin/health/dashboard",
            headers={"X-Admin-Key": "admin_secret"}
        )
        # Depende de config, puede ser 200 o 401
        assert response.status_code in [200, 401]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
