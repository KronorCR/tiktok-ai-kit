"""
Captura automática de métricas en cada llamada LLM.
Se integra en orchestrator.py para registrar todas las operaciones.
"""
from datetime import datetime
import json
from typing import Optional
from .types import LLMResponse
from db_cloud import get_conn as get_db_connection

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


def obtener_metricas_periodo(start_date: str, end_date: str) -> dict:
    """
    Obtiene métricas agregadas entre dos timestamps ISO-8601.
    
    Args:
        start_date: ISO-8601 timestamp (ej: "2025-01-12T00:00:00Z")
        end_date: ISO-8601 timestamp (ej: "2025-01-19T23:59:59Z")
    
    Returns:
        {
            'total_llamadas': 342,
            'llamadas_exitosas': 335,
            'llamadas_error': 7,
            'tokens_totales': 1_234_567,
            'tokens_entrada': 800_000,
            'tokens_salida': 434_567,
            'latencia_promedio_ms': 2300,
            'por_provider': {...},
            'por_paso': {...}
        }
    """
    db = get_db_connection()
    
    # Total general
    total = db.execute("""
        SELECT 
            COUNT(*) as total_calls,
            SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as success_calls,
            SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as error_calls,
            SUM(tokens_in) as tokens_in,
            SUM(tokens_out) as tokens_out,
            SUM(tokens_in + tokens_out) as total_tokens,
            AVG(latency_ms) as avg_latency
        FROM provider_metrics
        WHERE timestamp >= ? AND timestamp < ?
    """, (start_date, end_date)).fetchone()
    
    # Por provider
    by_provider_rows = db.execute("""
        SELECT 
            provider,
            COUNT(*) as calls,
            SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as success_calls,
            SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as error_calls,
            SUM(tokens_in) as tokens_in,
            SUM(tokens_out) as tokens_out,
            SUM(tokens_in + tokens_out) as tokens,
            AVG(latency_ms) as avg_latency_ms
        FROM provider_metrics
        WHERE timestamp >= ? AND timestamp < ?
        GROUP BY provider
        ORDER BY calls DESC
    """, (start_date, end_date)).fetchall()
    
    # Por paso
    by_step_rows = db.execute("""
        SELECT 
            step_name,
            COUNT(*) as calls,
            SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as success_calls,
            SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as error_calls,
            SUM(tokens_in) as tokens_in,
            SUM(tokens_out) as tokens_out,
            AVG(latency_ms) as avg_latency_ms
        FROM provider_metrics
        WHERE timestamp >= ? AND timestamp < ?
        GROUP BY step_name
        ORDER BY calls DESC
    """, (start_date, end_date)).fetchall()
    
    # Formatear por_provider como dict anidado
    por_provider = {}
    for row in by_provider_rows:
        provider = row['provider'] or 'unknown'
        por_provider[provider] = {
            'total_llamadas': row['calls'] or 0,
            'llamadas_exitosas': row['success_calls'] or 0,
            'llamadas_error': row['error_calls'] or 0,
            'tokens_entrada': row['tokens_in'] or 0,
            'tokens_salida': row['tokens_out'] or 0,
            'tokens_totales': row['tokens'] or 0,
            'latencia_promedio_ms': int(row['avg_latency_ms'] or 0)
        }
    
    # Formatear por_paso como dict anidado (con sub-providers)
    por_paso = {}
    for row in by_step_rows:
        step = row['step_name'] or 'unknown'
        
        # Obtener providers de este paso
        step_providers_rows = db.execute("""
            SELECT 
                provider,
                COUNT(*) as calls,
                SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as success_calls,
                SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as error_calls,
                SUM(tokens_in) as tokens_in,
                SUM(tokens_out) as tokens_out,
                AVG(latency_ms) as avg_latency_ms
            FROM provider_metrics
            WHERE timestamp >= ? AND timestamp < ? AND step_name = ?
            GROUP BY provider
            ORDER BY calls DESC
        """, (start_date, end_date, step)).fetchall()
        
        step_providers = {}
        for sp_row in step_providers_rows:
            sp_provider = sp_row['provider'] or 'unknown'
            step_providers[sp_provider] = {
                'total_llamadas': sp_row['calls'] or 0,
                'llamadas_exitosas': sp_row['success_calls'] or 0,
                'llamadas_error': sp_row['error_calls'] or 0,
                'tokens_entrada': sp_row['tokens_in'] or 0,
                'tokens_salida': sp_row['tokens_out'] or 0,
                'latencia_promedio_ms': int(sp_row['avg_latency_ms'] or 0)
            }
        
        por_paso[step] = {
            'total_llamadas': row['calls'] or 0,
            'llamadas_exitosas': row['success_calls'] or 0,
            'llamadas_error': row['error_calls'] or 0,
            'latencia_promedio_ms': int(row['avg_latency_ms'] or 0),
            'por_provider': step_providers
        }
    
    # Formatear por_provider como array para UI
    providers_array = []
    for provider, stats in por_provider.items():
        providers_array.append({
            'provider': provider,
            'total_requests': stats['total_llamadas'],
            'avg_latency_ms': stats['latencia_promedio_ms'],
            'success_rate': stats['llamadas_exitosas'] / stats['total_llamadas'] if stats['total_llamadas'] > 0 else 0,
            'total_tokens': stats['tokens_totales']
        })
    
    # Formatear por_paso como array para UI
    steps_array = []
    for step, stats in por_paso.items():
        steps_array.append({
            'step_name': step,
            'total_requests': stats['total_llamadas'],
            'avg_latency_ms': stats['latencia_promedio_ms'],
            'success_rate': stats['llamadas_exitosas'] / stats['total_llamadas'] if stats['total_llamadas'] > 0 else 0
        })
    
    # Calcular success_rate global
    total_calls = total['total_calls'] or 0
    success_calls = total['success_calls'] or 0
    success_rate = success_calls / total_calls if total_calls > 0 else 0
    
    # Response base (formato inglés - siempre presente)
    response = {
        'total_requests': total_calls,
        'success_rate': success_rate,
        'avg_latency_ms': int(total['avg_latency'] or 0),
        'total_tokens': total['total_tokens'] or 0,
        'total_tokens_in': total['tokens_in'] or 0,
        'total_tokens_out': total['tokens_out'] or 0,
        'providers': providers_array,
        'steps': steps_array,
    }
    
    # Feature flag: agregar formato español si está habilitado
    from llm import config
    if config.USE_LEGACY_METRICS_FORMAT:
        import warnings
        warnings.warn(
            "Keys de métricas en español (total_llamadas, por_provider, por_paso) "
            "están DEPRECATED. Cambiar a formato inglés. "
            "Desactivar con USE_LEGACY_METRICS_FORMAT=0 en .env",
            DeprecationWarning,
            stacklevel=2
        )
        response.update({
            'total_llamadas': total_calls,
            'llamadas_exitosas': success_calls,
            'llamadas_error': total['error_calls'] or 0,
            'tokens_entrada': total['tokens_in'] or 0,
            'tokens_salida': total['tokens_out'] or 0,
            'tokens_totales': total['total_tokens'] or 0,
            'latencia_promedio_ms': int(total['avg_latency'] or 0),
            'por_provider': por_provider,
            'por_paso': por_paso
        })
    
    return response
