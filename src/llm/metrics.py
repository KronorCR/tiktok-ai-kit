"""
Captura automática de métricas en cada llamada LLM.
Se integra en orchestrator.py para registrar todas las operaciones.
"""
from datetime import datetime
import json
from typing import Optional
from src.llm.types import LLMResponse
from src.db_cloud import get_conn as get_db_connection

def registrar_metrica(
    step_name: str,
    provider: str,
    response: Optional[LLMResponse],
    success: bool,
    error_type: Optional[str] = None,
    proyecto_id: Optional[str] = None,
    session_id: Optional[str] = None
):
    """
    Registra métricas de una llamada LLM en Turso.
    
    Args:
        step_name: Nombre del paso (historia, desglose, etc.)
        provider: Proveedor usado (gemini, deepseek, cohere)
        response: LLMResponse si exitosa, None si error
        success: True si la llamada funcionó
        error_type: Tipo de error si falló (rate_limit, auth_error, etc.)
        proyecto_id: ID del proyecto asociado
        session_id: ID de sesión de Streamlit
    """
    try:
        db = get_db_connection()
        
        timestamp = datetime.utcnow().isoformat()
        
        if response:
            tokens_in = response.tokens_in or 0
            tokens_out = response.tokens_out or 0
            latency_ms = int(response.latency_ms) if response.latency_ms else 0
            model = response.model
        else:
            tokens_in = 0
            tokens_out = 0
            latency_ms = 0
            model = None
        
        db.execute("""
            INSERT INTO provider_metrics (
                timestamp, step_name, provider, model,
                tokens_in, tokens_out, latency_ms,
                success, error_type, proyecto_id, session_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            timestamp, step_name, provider, model,
            tokens_in, tokens_out, latency_ms,
            1 if success else 0, error_type, proyecto_id, session_id
        ))
        
        db.commit()
    except Exception as e:
        # No fallar la llamada principal si falla el registro
        print(f"[WARN] Error registrando métrica: {e}")


def obtener_metricas_periodo(dias: int = 30) -> dict:
    """
    Obtiene métricas agregadas de los últimos N días.
    
    Returns:
        {
            'total_calls': 342,
            'total_tokens': 1_234_567,
            'avg_latency_ms': 2300,
            'success_rate': 0.98,
            'by_provider': [...],
            'by_step': [...],
            'by_day': [...]
        }
    """
    db = get_db_connection()
    
    # Total general
    total = db.execute(f"""
        SELECT 
            COUNT(*) as total_calls,
            SUM(tokens_in + tokens_out) as total_tokens,
            AVG(latency_ms) as avg_latency,
            AVG(success) as success_rate
        FROM provider_metrics
        WHERE timestamp > datetime('now', '-{dias} days')
    """).fetchone()
    
    # Por provider
    by_provider = db.execute(f"""
        SELECT 
            provider,
            COUNT(*) as calls,
            SUM(tokens_in + tokens_out) as tokens,
            AVG(latency_ms) as avg_latency_ms,
            AVG(success) as success_rate,
            SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as errors
        FROM provider_metrics
        WHERE timestamp > datetime('now', '-{dias} days')
        GROUP BY provider
        ORDER BY calls DESC
    """).fetchall()
    
    # Por paso
    by_step = db.execute(f"""
        SELECT 
            step_name,
            COUNT(*) as calls,
            SUM(tokens_in + tokens_out) as tokens,
            AVG(latency_ms) as avg_latency_ms,
            provider as most_used_provider
        FROM provider_metrics
        WHERE timestamp > datetime('now', '-{dias} days')
        GROUP BY step_name, provider
        ORDER BY step_name, calls DESC
    """).fetchall()
    
    # Por día (últimos N)
    by_day = db.execute(f"""
        SELECT 
            DATE(timestamp) as day,
            COUNT(*) as calls,
            SUM(tokens_in + tokens_out) as tokens
        FROM provider_metrics
        WHERE timestamp > datetime('now', '-{dias} days')
        GROUP BY DATE(timestamp)
        ORDER BY day DESC
    """).fetchall()
    
    return {
        'total_calls': total['total_calls'] or 0,
        'total_tokens': total['total_tokens'] or 0,
        'avg_latency_ms': int(total['avg_latency'] or 0),
        'success_rate': total['success_rate'] or 0.0,
        'by_provider': [dict(row) for row in by_provider],
        'by_step': [dict(row) for row in by_step],
        'by_day': [dict(row) for row in by_day]
    }
