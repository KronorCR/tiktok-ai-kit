"""
Test de ejemplo usando fixtures de aislamiento.
Demuestra cómo usar db_isolated y mock_llm_call.

Fase 4 - A6: Aislamiento de tests
"""
import pytest


def test_db_isolated_crea_tablas(db_isolated):
    """Test verifica que db_isolated crea schema correctamente."""
    import sqlite3
    
    conn = sqlite3.connect(str(db_isolated))
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    conn.close()
    
    # Verificar que tablas principales existen
    assert "proyectos" in tables, "Tabla proyectos debe existir"
    assert "estilos" in tables, "Tabla estilos debe existir"


def test_db_isolated_no_comparte_estado(db_isolated):
    """Test verifica que cada test tiene su propia BD aislada."""
    import sqlite3
    
    conn = sqlite3.connect(str(db_isolated))
    
    # Insertar registro de prueba
    conn.execute("""
        INSERT INTO proyectos (tipo_historia, duracion_s, idioma)
        VALUES ('nueva_historia', 60, 'es-419')
    """)
    conn.commit()
    
    # Verificar que se insertó
    cursor = conn.execute("SELECT COUNT(*) FROM proyectos")
    count = cursor.fetchone()[0]
    conn.close()
    
    assert count == 1, "Debe haber exactamente 1 proyecto"


def test_mock_llm_call_usa_golden_files(mock_llm_call):
    """Test verifica que mock_llm_call devuelve respuestas mockeadas."""
    from llm.orchestrator import call
    from llm.types import LLMRequest
    
    request = LLMRequest(prompt="Test prompt", max_tokens=100)
    response = call("test_step", request)
    
    # Verificar que respuesta es mockeada
    assert response.provider == "mocked"
    assert response.model == "test-model"
    assert "result" in response.parsed_json
    
    # Verificar que contador se incrementó
    assert mock_llm_call["count"] == 1


def test_mock_llm_call_no_gasta_cuota(mock_llm_call):
    """Test verifica que múltiples llamadas no gastan cuota real."""
    from llm.orchestrator import call
    from llm.types import LLMRequest
    
    # Hacer 10 llamadas
    for i in range(10):
        request = LLMRequest(prompt=f"Test {i}", max_tokens=100)
        response = call(f"step_{i}", request)
        
        # Todas son mockeadas
        assert response.provider == "mocked"
        assert response.latency_ms == 10  # Latencia constante mockeada
    
    # Verificar contador
    assert mock_llm_call["count"] == 10


def test_db_y_llm_juntos(db_isolated, mock_llm_call):
    """Test demuestra uso combinado de BD aislada y LLM mockeado."""
    import sqlite3
    from llm.orchestrator import call
    from llm.types import LLMRequest
    
    # 1. Llamar LLM (mockeado)
    request = LLMRequest(prompt="Generate story", max_tokens=500)
    llm_response = call("generar_historia", request)
    
    # 2. Guardar resultado en BD (aislada)
    conn = sqlite3.connect(str(db_isolated))
    conn.execute("""
        INSERT INTO proyectos (tipo_historia, duracion_s, idioma)
        VALUES ('nueva_historia', 60, 'es-419')
    """)
    conn.commit()
    
    # 3. Verificar
    cursor = conn.execute("SELECT COUNT(*) FROM proyectos")
    count = cursor.fetchone()[0]
    conn.close()
    
    assert count == 1, "Proyecto debe estar guardado"
    assert mock_llm_call["count"] == 1, "LLM debe haber sido llamado"
    assert llm_response.provider == "mocked", "Respuesta debe ser mockeada"


@pytest.mark.parametrize("step_name", [
    "desglose_nueva_historia",
    "expandir_idea",
    "generar_dialogos",
])
def test_mock_llm_maneja_multiples_pasos(mock_llm_call, step_name):
    """Test verifica que mock funciona con diferentes nombres de pasos."""
    from llm.orchestrator import call
    from llm.types import LLMRequest
    
    request = LLMRequest(prompt=f"Test for {step_name}", max_tokens=100)
    response = call(step_name, request)
    
    # Verificar que respuesta incluye nombre del paso
    assert response.parsed_json.get("step") == step_name
