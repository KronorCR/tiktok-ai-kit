"""
Tests para sistema de métricas (Fase 8).
"""
import pytest
from datetime import datetime, timedelta
from llm.metrics import registrar_metrica, obtener_metricas_periodo
from llm.types import LLMResponse
from db_cloud import get_conn as get_db_connection


@pytest.fixture(scope="module", autouse=True)
def crear_tablas_metricas():
    """Crea tablas de métricas antes de los tests"""
    db = get_db_connection()
    
    # Crear tablas si no existen
    db.execute("""
        CREATE TABLE IF NOT EXISTS provider_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            step_name TEXT NOT NULL,
            provider TEXT NOT NULL,
            model TEXT,
            tokens_in INTEGER,
            tokens_out INTEGER,
            latency_ms INTEGER,
            success INTEGER,
            error_type TEXT,
            proyecto_id TEXT,
            session_id TEXT
        )
    """)
    db.commit()
    yield
    # No borrar las tablas al finalizar (otras suites pueden usarlas)


@pytest.fixture
def limpiar_metricas():
    """Limpia métricas de test antes y después"""
    db = get_db_connection()
    db.execute("DELETE FROM provider_metrics WHERE session_id = 'test_session'")
    db.commit()
    yield
    db.execute("DELETE FROM provider_metrics WHERE session_id = 'test_session'")
    db.commit()


def test_registrar_metrica_inserta_turso(limpiar_metricas):
    """Verificar que métricas se guardan en Turso"""
    response = LLMResponse(
        text='{"titulo": "Test"}',
        parsed_json={"titulo": "Test"},
        provider="gemini",
        model="gemini-2.0-flash",
        tokens_in=100,
        tokens_out=200,
        latency_ms=1500
    )
    
    registrar_metrica(
        step_name="historia",
        provider="gemini",
        response=response,
        success=True,
        session_id="test_session"
    )
    
    db = get_db_connection()
    result = db.execute("""
        SELECT * FROM provider_metrics 
        WHERE step_name = 'historia' 
        AND provider = 'gemini' 
        AND session_id = 'test_session'
        ORDER BY timestamp DESC 
        LIMIT 1
    """).fetchone()
    
    assert result is not None
    assert result['tokens_in'] == 100
    assert result['tokens_out'] == 200
    assert result['success'] == 1
    assert result['model'] == "gemini-2.0-flash"


def test_registrar_metrica_error(limpiar_metricas):
    """Verificar registro de errores"""
    registrar_metrica(
        step_name="desglose",
        provider="deepseek",
        response=None,
        success=False,
        error_type="RateLimitError",
        session_id="test_session"
    )
    
    db = get_db_connection()
    result = db.execute("""
        SELECT * FROM provider_metrics 
        WHERE session_id = 'test_session'
        AND success = 0
        ORDER BY timestamp DESC 
        LIMIT 1
    """).fetchone()
    
    assert result is not None
    assert result['error_type'] == "RateLimitError"
    assert result['tokens_in'] == 0
    assert result['tokens_out'] == 0


def test_obtener_metricas_periodo_estructura():
    """Verificar estructura de métricas agregadas"""
    metrics = obtener_metricas_periodo(dias=7)
    
    assert 'total_calls' in metrics
    assert 'total_tokens' in metrics
    assert 'avg_latency_ms' in metrics
    assert 'success_rate' in metrics
    assert 'by_provider' in metrics
    assert 'by_step' in metrics
    assert 'by_day' in metrics
    
    assert isinstance(metrics['by_provider'], list)
    assert isinstance(metrics['by_step'], list)
    assert isinstance(metrics['by_day'], list)


def test_registrar_metrica_no_falla_sin_tokens(limpiar_metricas):
    """Verificar que funciona con response sin tokens"""
    response = LLMResponse(
        text="{}",
        parsed_json={},
        provider="cohere",
        model="command-r",
        tokens_in=None,
        tokens_out=None,
        latency_ms=None
    )
    
    # No debe lanzar excepción
    registrar_metrica(
        step_name="titulos",
        provider="cohere",
        response=response,
        success=True,
        session_id="test_session"
    )
    
    db = get_db_connection()
    result = db.execute("""
        SELECT * FROM provider_metrics 
        WHERE session_id = 'test_session'
        ORDER BY timestamp DESC 
        LIMIT 1
    """).fetchone()
    
    assert result is not None
    assert result['tokens_in'] == 0
    assert result['tokens_out'] == 0
    assert result['latency_ms'] == 0
