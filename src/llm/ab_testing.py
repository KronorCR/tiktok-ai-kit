"""
Framework para tests A/B de cadenas de fallback.
Compara 2 configuraciones diferentes en paralelo.
"""
import json
from datetime import datetime
import hashlib
from typing import List, Optional
from src.db_cloud import get_conn as get_db_connection
from src.llm import orchestrator
from src.llm.types import LLMRequest
from src.llm.config import CHAINS

def crear_test_ab(
    test_name: str,
    step_name: str,
    chain_a: List[str],
    chain_b: List[str],
    prompt: str,
    num_runs: int = 5
) -> int:
    """
    Crea un test A/B entre dos cadenas de fallback.
    
    Args:
        test_name: Nombre descriptivo del test
        step_name: Paso a evaluar (historia, desglose, etc.)
        chain_a: Primera cadena a comparar
        chain_b: Segunda cadena a comparar
        prompt: Prompt de prueba (mismo para ambas)
        num_runs: Número de ejecuciones por cadena
    
    Returns:
        ID del test creado
    """
    db = get_db_connection()
    
    prompt_hash = hashlib.md5(prompt.encode()).hexdigest()
    
    result = db.execute("""
        INSERT INTO ab_tests (
            created_at, test_name, step_name, 
            chain_a, chain_b, prompt_hash, num_runs
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().isoformat(),
        test_name,
        step_name,
        json.dumps(chain_a),
        json.dumps(chain_b),
        prompt_hash,
        num_runs
    ))
    
    db.commit()
    return result.lastrowid


def ejecutar_test_ab(
    test_id: int,
    request: LLMRequest,
    ficha: Optional[dict] = None
) -> dict:
    """
    Ejecuta un test A/B y determina ganador.
    
    Args:
        test_id: ID del test a ejecutar
        request: LLMRequest base (con system, prompt, json_schema)
        ficha: Ficha opcional para validación
    
    Returns:
        {
            'winner': 'chain_a' | 'chain_b' | 'tie',
            'chain_a_metrics': {...},
            'chain_b_metrics': {...},
            'reasoning': "..."
        }
    """
    db = get_db_connection()
    
    # Cargar test
    test = db.execute("SELECT * FROM ab_tests WHERE id = ?", (test_id,)).fetchone()
    if not test:
        raise ValueError(f"Test {test_id} no encontrado")
    
    chain_a = json.loads(test['chain_a'])
    chain_b = json.loads(test['chain_b'])
    step_name = test['step_name']
    num_runs = test['num_runs']
    
    # Ejecutar cadena A
    results_a = []
    for _ in range(num_runs):
        # Temporalmente modificar CHAINS
        original_chain = CHAINS.get(step_name, []).copy()
        CHAINS[step_name] = chain_a
        
        try:
            response = orchestrator.call(
                step_name=step_name,
                request=request,
                ficha=ficha
            )
            
            results_a.append({
                'success': True,
                'latency_ms': response.latency_ms,
                'tokens': response.tokens_in + response.tokens_out,
                'provider': response.provider
            })
        except Exception as e:
            results_a.append({
                'success': False,
                'error': str(e)
            })
        finally:
            CHAINS[step_name] = original_chain
    
    # Ejecutar cadena B
    results_b = []
    for _ in range(num_runs):
        original_chain = CHAINS.get(step_name, []).copy()
        CHAINS[step_name] = chain_b
        
        try:
            response = orchestrator.call(
                step_name=step_name,
                request=request,
                ficha=ficha
            )
            
            results_b.append({
                'success': True,
                'latency_ms': response.latency_ms,
                'tokens': response.tokens_in + response.tokens_out,
                'provider': response.provider
            })
        except Exception as e:
            results_b.append({
                'success': False,
                'error': str(e)
            })
        finally:
            CHAINS[step_name] = original_chain
    
    # Calcular métricas
    metrics_a = _calculate_metrics(results_a)
    metrics_b = _calculate_metrics(results_b)
    
    # Determinar ganador
    winner = _determine_winner(metrics_a, metrics_b)
    
    # Guardar resultado
    db.execute("""
        UPDATE ab_tests
        SET winner = ?,
            metrics_a = ?,
            metrics_b = ?,
            completed = 1
        WHERE id = ?
    """, (
        winner,
        json.dumps(metrics_a),
        json.dumps(metrics_b),
        test_id
    ))
    db.commit()
    
    return {
        'winner': winner,
        'chain_a_metrics': metrics_a,
        'chain_b_metrics': metrics_b,
        'reasoning': _explain_winner(winner, metrics_a, metrics_b)
    }


def _calculate_metrics(results: List[dict]) -> dict:
    """Calcula métricas agregadas de un conjunto de resultados"""
    successful = [r for r in results if r.get('success')]
    
    if not successful:
        return {
            'success_rate': 0.0,
            'avg_latency_ms': 0,
            'avg_tokens': 0,
            'total_runs': len(results),
            'providers_used': []
        }
    
    return {
        'success_rate': len(successful) / len(results),
        'avg_latency_ms': sum(r['latency_ms'] for r in successful) / len(successful),
        'avg_tokens': sum(r['tokens'] for r in successful) / len(successful),
        'total_runs': len(results),
        'providers_used': list(set(r['provider'] for r in successful))
    }


def _determine_winner(metrics_a: dict, metrics_b: dict) -> str:
    """
    Determina ganador basado en:
    1. Success rate (mínimo 50%)
    2. Latencia (más rápido gana)
    3. Tokens (menos es mejor en caso de empate)
    """
    # Si una falla mucho, pierde
    if metrics_a['success_rate'] < 0.5:
        return 'chain_b'
    if metrics_b['success_rate'] < 0.5:
        return 'chain_a'
    
    # Si ambas funcionan, comparar latencia
    latency_diff = abs(metrics_a['avg_latency_ms'] - metrics_b['avg_latency_ms'])
    
    if latency_diff > 500:  # Diferencia significativa (>500ms)
        return 'chain_a' if metrics_a['avg_latency_ms'] < metrics_b['avg_latency_ms'] else 'chain_b'
    
    # Empate en latencia, comparar tokens
    if metrics_a['avg_tokens'] < metrics_b['avg_tokens']:
        return 'chain_a'
    elif metrics_b['avg_tokens'] < metrics_a['avg_tokens']:
        return 'chain_b'
    
    return 'tie'


def _explain_winner(winner: str, metrics_a: dict, metrics_b: dict) -> str:
    """Genera explicación del resultado"""
    if winner == 'chain_a':
        return (
            f"Cadena A gana: {metrics_a['success_rate']*100:.0f}% éxito, "
            f"{metrics_a['avg_latency_ms']:.0f}ms latencia vs "
            f"{metrics_b['avg_latency_ms']:.0f}ms de Cadena B"
        )
    elif winner == 'chain_b':
        return (
            f"Cadena B gana: {metrics_b['success_rate']*100:.0f}% éxito, "
            f"{metrics_b['avg_latency_ms']:.0f}ms latencia vs "
            f"{metrics_a['avg_latency_ms']:.0f}ms de Cadena A"
        )
    else:
        return f"Empate: ambas cadenas tienen rendimiento similar"


def listar_tests_ab(limit: int = 20) -> list:
    """
    Lista tests A/B recientes con sus resultados.
    
    Returns:
        Lista de dicts con info de cada test
    """
    db = get_db_connection()
    
    tests = db.execute("""
        SELECT 
            id,
            created_at,
            test_name,
            step_name,
            chain_a,
            chain_b,
            num_runs,
            winner,
            metrics_a,
            metrics_b,
            completed
        FROM ab_tests
        ORDER BY created_at DESC
        LIMIT ?
    """, (limit,)).fetchall()
    
    return [dict(row) for row in tests]


def obtener_test_ab(test_id: int) -> Optional[dict]:
    """Obtiene detalles de un test específico"""
    db = get_db_connection()
    
    test = db.execute("""
        SELECT * FROM ab_tests WHERE id = ?
    """, (test_id,)).fetchone()
    
    return dict(test) if test else None
