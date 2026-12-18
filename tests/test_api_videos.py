"""
Tests para endpoints de generación de videos (Fase 9).
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from api.app import create_app
from db_cloud import get_conn

@pytest.fixture
def client():
    """Cliente de pruebas Flask."""
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

@pytest.fixture
def api_key(tmp_path):
    """Crear API key de prueba."""
    # Inicializar schema
    from init_api_schema import init_api_schema
    init_api_schema()
    
    # Crear key
    test_key = "tiktok_test_key_123456"
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO api_keys (key, name, is_active) VALUES (?, ?, ?)",
            (test_key, "Test Key", True)
        )
        conn.commit()
    finally:
        conn.close()
    
    yield test_key
    
    # Limpiar
    conn = get_conn()
    try:
        conn.execute("DELETE FROM api_keys WHERE key = ?", (test_key,))
        conn.execute("DELETE FROM video_jobs WHERE api_key_id IN (SELECT id FROM api_keys WHERE key = ?)", (test_key,))
        conn.commit()
    finally:
        conn.close()

def test_generate_video_sin_auth(client):
    """POST /api/videos/generate sin API key debe responder 401."""
    response = client.post("/api/videos/generate", json={
        "mode": "nueva_historia",
        "prompt": "Una historia de prueba"
    })
    assert response.status_code == 401
    
    data = response.get_json()
    assert data["error"] == "Unauthorized"

def test_generate_video_con_auth(client, api_key):
    """POST /api/videos/generate con API key válida debe crear job."""
    headers = {"Authorization": f"Bearer {api_key}"}
    
    response = client.post("/api/videos/generate", json={
        "mode": "nueva_historia",
        "prompt": "Una historia sobre un gato",
        "language": "es"
    }, headers=headers)
    
    assert response.status_code == 202  # Accepted
    
    data = response.get_json()
    assert "job_id" in data
    assert data["status"] == "pending"
    assert "created_at" in data

def test_generate_video_sin_prompt(client, api_key):
    """POST /api/videos/generate modo nueva_historia sin prompt debe fallar."""
    headers = {"Authorization": f"Bearer {api_key}"}
    
    response = client.post("/api/videos/generate", json={
        "mode": "nueva_historia",
        "language": "es"
        # Falta prompt
    }, headers=headers)
    
    assert response.status_code == 400
    
    data = response.get_json()
    assert data["error"] == "Bad Request"

def test_get_video_status(client, api_key):
    """GET /api/videos/{id} debe devolver estado del job."""
    headers = {"Authorization": f"Bearer {api_key}"}
    
    # Crear job primero
    response = client.post("/api/videos/generate", json={
        "mode": "nueva_historia",
        "prompt": "Test",
        "language": "es"
    }, headers=headers)
    
    job_id = response.get_json()["job_id"]
    
    # Consultar estado
    response = client.get(f"/api/videos/{job_id}", headers=headers)
    assert response.status_code == 200
    
    data = response.get_json()
    assert data["job_id"] == job_id
    assert data["status"] == "pending"
    assert data["mode"] == "nueva_historia"

def test_get_video_status_not_found(client, api_key):
    """GET /api/videos/{id} con ID inexistente debe responder 404."""
    headers = {"Authorization": f"Bearer {api_key}"}
    
    response = client.get("/api/videos/00000000-0000-0000-0000-000000000000", headers=headers)
    assert response.status_code == 404
