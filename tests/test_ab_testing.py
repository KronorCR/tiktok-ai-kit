"""
Tests para framework A/B testing (Fase 8).
"""
import pytest
from llm.ab_testing import (
    crear_test_ab,
    _calculate_metrics,
    _determine_winner,
    listar_tests_ab
)
from db_cloud import get_conn as get_db_connection


@pytest.fixture(scope="module", autouse=True)
def crear_tablas_ab():
    """Crea tablas de A/B testing antes de los tests"""
    db = get_db_connection()
    
    # Crear tabla si no existe
    db.execute("""
        CREATE TABLE IF NOT EXISTS ab_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            test_name TEXT NOT NULL,
            step_name TEXT NOT NULL,
            chain_a TEXT,
            chain_b TEXT,
            prompt_hash TEXT,
            num_runs INTEGER DEFAULT 5,
            winner TEXT,
            metrics_a TEXT,
            metrics_b TEXT,
            completed INTEGER DEFAULT 0
        )
    """)
    db.commit()
    yield


@pytest.fixture
def limpiar_tests():
    """Limpia tests de prueba antes y después"""
    db = get_db_connection()
    db.execute("DELETE FROM ab_tests WHERE test_name LIKE 'TEST_%'")
    db.commit()
    yield
    db.execute("DELETE FROM ab_tests WHERE test_name LIKE 'TEST_%'")
    db.commit()


def test_crear_test_ab_inserta_bd(limpiar_tests):
    """Verificar que crear test guarda en BD"""
    test_id = crear_test_ab(
        test_name="TEST_Historia_Gemini_vs_DeepSeek",
        step_name="historia",
        chain_a=["gemini", "cohere"],
        chain_b=["deepseek", "gemini"],
        prompt="Genera una historia de suspenso...",
        num_runs=3
    )
    
    assert test_id is not None
    assert test_id > 0
    
    db = get_db_connection()
    test = db.execute("SELECT * FROM ab_tests WHERE id = ?", (test_id,)).fetchone()
    
    assert test is not None
    assert test['test_name'] == "TEST_Historia_Gemini_vs_DeepSeek"
    assert test['step_name'] == "historia"
    assert test['num_runs'] == 3
    assert test['completed'] == 0


def test_calculate_metrics_success():
    """Verificar cálculo de métricas con resultados exitosos"""
    results = [
        {'success': True, 'latency_ms': 2000, 'tokens': 1500, 'provider': 'gemini'},
        {'success': True, 'latency_ms': 2200, 'tokens': 1600, 'provider': 'gemini'},
        {'success': True, 'latency_ms': 1800, 'tokens': 1400, 'provider': 'deepseek'},
    ]
    
    metrics = _calculate_metrics(results)
    
    assert metrics['success_rate'] == 1.0
    assert metrics['avg_latency_ms'] == 2000
    assert metrics['avg_tokens'] == 1500
    assert metrics['total_runs'] == 3
    assert 'gemini' in metrics['providers_used']


def test_calculate_metrics_con_errores():
    """Verificar cálculo cuando hay errores"""
    results = [
        {'success': True, 'latency_ms': 2000, 'tokens': 1500, 'provider': 'gemini'},
        {'success': False, 'error': 'RateLimitError'},
        {'success': True, 'latency_ms': 2200, 'tokens': 1600, 'provider': 'gemini'},
    ]
    
    metrics = _calculate_metrics(results)
    
    assert metrics['success_rate'] == pytest.approx(0.666, rel=0.01)
    assert metrics['avg_latency_ms'] == 2100
    assert metrics['total_runs'] == 3


def test_calculate_metrics_todos_fallos():
    """Verificar cálculo cuando todos fallan"""
    results = [
        {'success': False, 'error': 'Error 1'},
        {'success': False, 'error': 'Error 2'},
    ]
    
    metrics = _calculate_metrics(results)
    
    assert metrics['success_rate'] == 0.0
    assert metrics['avg_latency_ms'] == 0
    assert metrics['avg_tokens'] == 0
    assert metrics['providers_used'] == []


def test_determine_winner_por_success_rate():
    """Ganador determinado por success rate"""
    metrics_a = {
        'success_rate': 0.3,
        'avg_latency_ms': 2000,
        'avg_tokens': 1500
    }
    metrics_b = {
        'success_rate': 0.98,
        'avg_latency_ms': 2500,
        'avg_tokens': 1500
    }
    
    winner = _determine_winner(metrics_a, metrics_b)
    assert winner == 'chain_b'  # B tiene mejor success rate


def test_determine_winner_por_latencia():
    """Ganador determinado por latencia cuando ambos tienen buen success rate"""
    metrics_a = {
        'success_rate': 0.98,
        'avg_latency_ms': 2000,
        'avg_tokens': 1500
    }
    metrics_b = {
        'success_rate': 0.95,
        'avg_latency_ms': 3000,  # >500ms más lento
        'avg_tokens': 1500
    }
    
    winner = _determine_winner(metrics_a, metrics_b)
    assert winner == 'chain_a'  # A es más rápido


def test_determine_winner_empate():
    """Empate cuando diferencias no son significativas"""
    metrics_a = {
        'success_rate': 0.98,
        'avg_latency_ms': 2000,
        'avg_tokens': 1500
    }
    metrics_b = {
        'success_rate': 0.97,
        'avg_latency_ms': 2100,  # <500ms diferencia
        'avg_tokens': 1500
    }
    
    winner = _determine_winner(metrics_a, metrics_b)
    assert winner == 'tie'


def test_listar_tests_ab_devuelve_lista():
    """Verificar que listar tests devuelve lista"""
    tests = listar_tests_ab(limit=5)
    
    assert isinstance(tests, list)
    # Puede estar vacía si no hay tests
