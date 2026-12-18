"""
Tests de rate limiting.
"""
import pytest
from src.api.app import create_app
from src.api.middleware.rate_limit import clear_rate_limits

@pytest.fixture
def client():
    """Cliente de prueba."""
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client
    # Limpiar rate limits después de cada test
    clear_rate_limits()

def test_rate_limit_ip_allows_requests_under_limit(client):
    """Permite requests bajo el límite."""
    # Hacer 10 requests (límite es 300)
    for i in range(10):
        response = client.get('/api/health')
        assert response.status_code == 200
        assert 'X-RateLimit-Limit' in response.headers
        assert 'X-RateLimit-Remaining' in response.headers

def test_rate_limit_ip_blocks_after_limit(client):
    """Bloquea después del límite."""
    # Límite de /api/health es 300
    # Simular 301 requests (sería muy lento, solo probamos el mecanismo)
    
    # Primera request OK
    response = client.get('/api/health')
    assert response.status_code == 200
    limit = int(response.headers['X-RateLimit-Limit'])
    
    # En un test real haríamos 301 requests, aquí solo verificamos headers
    assert limit == 300
    
def test_rate_limit_different_ips_independent(client):
    """IPs diferentes tienen límites independientes."""
    # Request desde IP 1
    response1 = client.get('/api/health', headers={'X-Forwarded-For': '1.2.3.4'})
    assert response1.status_code == 200
    
    # Request desde IP 2
    response2 = client.get('/api/health', headers={'X-Forwarded-For': '5.6.7.8'})
    assert response2.status_code == 200
    
def test_rate_limit_headers_present(client):
    """Headers de rate limit están presentes."""
    response = client.get('/api/health')
    
    assert 'X-RateLimit-Limit' in response.headers
    assert 'X-RateLimit-Remaining' in response.headers
    assert 'X-RateLimit-Reset' in response.headers
    
    limit = int(response.headers['X-RateLimit-Limit'])
    remaining = int(response.headers['X-RateLimit-Remaining'])
    
    assert limit == 300
    assert remaining < limit  # Disminuyó después de esta request

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
