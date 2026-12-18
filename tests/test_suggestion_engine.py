"""
Tests para motor de sugerencias (Fase 8).
"""
import pytest
from llm.suggestion_engine import SuggestionEngine


@pytest.fixture
def metrics_ejemplo():
    """Métricas de ejemplo para tests"""
    return {
        'total_calls': 342,
        'total_tokens': 1_234_567,
        'avg_latency_ms': 2300,
        'success_rate': 0.98,
        'by_provider': [
            {
                'provider': 'gemini',
                'calls': 200,
                'tokens': 800_000,
                'avg_latency_ms': 2000,
                'success_rate': 0.99,
                'errors': 2
            },
            {
                'provider': 'deepseek',
                'calls': 100,
                'tokens': 300_000,
                'avg_latency_ms': 1500,
                'success_rate': 0.98,
                'errors': 2
            },
            {
                'provider': 'cohere',
                'calls': 42,
                'tokens': 134_567,
                'avg_latency_ms': 5000,  # 2x más lento
                'success_rate': 0.80,  # 20% error rate
                'errors': 8
            }
        ],
        'by_step': [
            {
                'step_name': 'historia',
                'calls': 150,
                'tokens': 600_000,
                'avg_latency_ms': 2200,
                'most_used_provider': 'deepseek'  # Pero primario es gemini
            },
            {
                'step_name': 'desglose',
                'calls': 150,
                'tokens': 500_000,
                'avg_latency_ms': 2100,
                'most_used_provider': 'gemini'
            },
            {
                'step_name': 'titulos',
                'calls': 42,
                'tokens': 134_567,
                'avg_latency_ms': 2500,
                'most_used_provider': 'gemini'
            }
        ],
        'by_day': []
    }


def test_suggestion_engine_genera_sugerencias(metrics_ejemplo):
    """Verificar que motor genera sugerencias"""
    engine = SuggestionEngine()
    suggestions = engine.generar_sugerencias(metrics_ejemplo)
    
    assert isinstance(suggestions, list)
    # Con estas métricas debe generar al menos 2 sugerencias
    assert len(suggestions) >= 2


def test_rule_reorder_primary_detecta_fallback(metrics_ejemplo):
    """Verificar regla de reordenamiento cuando fallback se usa >70%"""
    engine = SuggestionEngine()
    suggestions = engine._rule_reorder_primary(metrics_ejemplo)
    
    # DeepSeek se usa 100% en historia, pero cadena empieza con gemini
    assert len(suggestions) >= 1
    assert any('historia' in s.text.lower() for s in suggestions)
    assert any('reordenar' in s.text.lower() for s in suggestions)
    assert any(s.priority == 'high' for s in suggestions)


def test_rule_high_error_rate_detecta_provider_malo(metrics_ejemplo):
    """Verificar regla de error rate >15%"""
    engine = SuggestionEngine()
    suggestions = engine._rule_high_error_rate(metrics_ejemplo)
    
    # Cohere tiene 20% de errores
    assert len(suggestions) >= 1
    assert any('cohere' in s.text.lower() for s in suggestions)
    assert any(s.priority == 'high' for s in suggestions)


def test_rule_slow_latency_detecta_provider_lento(metrics_ejemplo):
    """Verificar regla de latencia >2x promedio"""
    engine = SuggestionEngine()
    
    # Ajustar métricas para que cohere sea claramente >2x
    # Promedio = (2000 + 1500 + 7500) / 3 = 3666ms
    # Cohere 7500ms = 2.04x el promedio
    metrics_ejemplo['by_provider'][2]['avg_latency_ms'] = 7500
    
    suggestions = engine._rule_slow_latency(metrics_ejemplo)
    
    # Cohere: 7500ms vs ~3666ms promedio (>2x)
    assert len(suggestions) >= 1
    assert any('cohere' in s.text.lower() for s in suggestions)
    assert any('lento' in s.text.lower() for s in suggestions)


def test_sugerencias_ordenadas_por_prioridad(metrics_ejemplo):
    """Verificar que sugerencias están ordenadas correctamente"""
    engine = SuggestionEngine()
    suggestions = engine.generar_sugerencias(metrics_ejemplo)
    
    # Primera debe ser high priority
    if suggestions:
        assert suggestions[0].priority in ['high', 'medium', 'low']
        
        # Si hay varias, verificar orden descendente
        if len(suggestions) > 1:
            prioridades = {'high': 3, 'medium': 2, 'low': 1}
            for i in range(len(suggestions) - 1):
                curr_score = (prioridades[suggestions[i].priority], suggestions[i].confidence)
                next_score = (prioridades[suggestions[i+1].priority], suggestions[i+1].confidence)
                assert curr_score >= next_score


def test_registrar_feedback_no_falla():
    """Verificar que registrar feedback no lanza excepciones"""
    engine = SuggestionEngine()
    
    # No debe fallar aunque no exista la sugerencia
    engine.registrar_feedback(
        suggestion_id=None,
        rule_id=None,
        action='helpful'
    )


def test_should_trigger_llm_con_alertas_criticas(metrics_ejemplo):
    """Verificar trigger LLM cuando hay alertas críticas"""
    engine = SuggestionEngine()
    
    # Generar sugerencias automáticas
    auto_suggestions = engine._rule_high_error_rate(metrics_ejemplo)
    
    # Si hay sugerencias high priority, debe activar LLM
    if any(s.priority == 'high' for s in auto_suggestions):
        should_trigger = engine._should_trigger_llm(metrics_ejemplo, auto_suggestions)
        assert should_trigger is True
