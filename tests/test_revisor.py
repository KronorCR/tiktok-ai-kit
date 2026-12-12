"""tests/test_revisor.py -- Regresión para llm/revisor.py (Fase 5).

Verifica:
- Pasos sin rúbrica aprueban siempre.
- Cuando el revisor no puede parsear la respuesta, aprueba por defecto.
- Cuando los scores son bajos, rechaza y devuelve instrucción.
- Cuando los scores son altos, aprueba.
- La rúbrica se enriquece con el contexto si se pasa.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_resp(text: str) -> MagicMock:
    """Simula un LLMResponse del orquestador."""
    r = MagicMock()
    r.text = text
    r.parsed_json = None
    return r


RUBRICA_ALTA = '{"scores": {"coherencia_tesis": 5, "concrecion": 4, "distincion": 4, "longitud_sinopsis": 5, "gancho_especifico": 4}, "problemas": [], "instruccion": ""}'
RUBRICA_BAJA = '{"scores": {"coherencia_tesis": 1, "concrecion": 2, "distincion": 1, "longitud_sinopsis": 2, "gancho_especifico": 1}, "problemas": ["Sinopsis genérica"], "instruccion": "Especifica objetos concretos en cada escena."}'
RUBRICA_SIN_SCORES = '{"problemas": ["error"], "instruccion": "algo"}'
RUBRICA_INVALIDA = "esto no es json"


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_revisar_paso_sin_rubrica_aprueba():
    """Un paso que no tiene rúbrica registrada siempre aprueba."""
    from llm.revisor import revisar
    ok, instruccion = revisar("paso_inexistente", {"foo": "bar"})
    assert ok is True
    assert instruccion == ""


def test_revisar_fallo_del_llm_aprueba_por_defecto():
    """Si el revisor no puede llamar al LLM, aprueba para no bloquear el flujo."""
    from llm.revisor import revisar
    with patch("llm.revisor._llamar_revisor", return_value=None):
        ok, instruccion = revisar("historia", {"version_1": {}, "version_2": {}, "version_3": {}})
    assert ok is True


def test_revisar_scores_invalidos_aprueba_por_defecto():
    """Si la rúbrica llega sin scores válidos, aprueba por defecto."""
    from llm.revisor import revisar
    resultado_sin_scores = {"problemas": ["algo salió mal"], "instruccion": "intenta de nuevo"}
    with patch("llm.revisor._llamar_revisor", return_value=resultado_sin_scores):
        ok, instruccion = revisar("historia", {"version_1": {}})
    assert ok is True


def test_revisar_score_alto_aprueba():
    """Score promedio ≥ 3.0 aprueba."""
    from llm.revisor import revisar
    resultado = {
        "scores": {"coherencia_tesis": 4, "concrecion": 4, "distincion": 4, "longitud_sinopsis": 4, "gancho_especifico": 4},
        "problemas": [],
        "instruccion": "",
    }
    with patch("llm.revisor._llamar_revisor", return_value=resultado):
        ok, instruccion = revisar("historia", {"version_1": {}})
    assert ok is True


def test_revisar_score_bajo_rechaza_con_instruccion():
    """Score promedio < 3.0 rechaza y devuelve la instrucción."""
    from llm.revisor import revisar
    resultado = {
        "scores": {"coherencia_tesis": 1, "concrecion": 2, "distincion": 1, "longitud_sinopsis": 2, "gancho_especifico": 1},
        "problemas": ["Sinopsis genérica"],
        "instruccion": "Especifica objetos concretos en cada escena.",
    }
    with patch("llm.revisor._llamar_revisor", return_value=resultado):
        ok, instruccion = revisar("historia", {"version_1": {}})
    assert ok is False
    assert "Especifica" in instruccion


def test_revisar_score_bajo_sin_instruccion_usa_problemas():
    """Si no hay instrucción pero sí problemas, usa los problemas como instrucción."""
    from llm.revisor import revisar
    resultado = {
        "scores": {"coherencia_tesis": 1, "concrecion": 1},
        "problemas": ["Falta concreción", "Sinopsis genérica"],
        "instruccion": "",
    }
    with patch("llm.revisor._llamar_revisor", return_value=resultado):
        ok, instruccion = revisar("historia", {"version_1": {}})
    assert ok is False
    assert len(instruccion) > 0


def test_revisar_contexto_enriquece_rubrica():
    """El contexto tesis+estilo se adjunta a la rúbrica antes de llamar al revisor."""
    from llm.revisor import revisar

    llamadas = {}

    def mock_llamar(rubrica: str, contenido: str):
        llamadas["rubrica"] = rubrica
        return None  # aprueba por defecto

    with patch("llm.revisor._llamar_revisor", side_effect=mock_llamar):
        revisar(
            "historia",
            {},
            contexto={"tesis_central": "El trabajo duro siempre da frutos", "estilo_nombre": "fruta_disney"},
        )

    assert "El trabajo duro siempre da frutos" in llamadas["rubrica"]
    assert "fruta_disney" in llamadas["rubrica"]


def test_revisar_pasos_registrados_existen():
    """Los tres pasos con rúbrica están registrados."""
    from llm.revisor import _RUBRICAS
    for paso in ("historia", "personajes", "veo_clips"):
        assert paso in _RUBRICAS, f"Falta rúbrica para paso '{paso}'"
        assert len(_RUBRICAS[paso]) > 50, f"Rúbrica de '{paso}' demasiado corta"


def test_revisar_umbral_minimo_es_3():
    """El umbral mínimo es 3.0."""
    from llm.revisor import UMBRAL_MINIMO
    assert UMBRAL_MINIMO == 3.0


def test_llamar_revisor_limpia_markdown():
    """_llamar_revisor elimina los code fences de markdown antes de parsear."""
    from llm.revisor import _llamar_revisor

    respuesta_con_md = "```json\n" + RUBRICA_ALTA + "\n```"
    mock_resp = _mock_resp(respuesta_con_md)

    with patch("llm.orchestrator.call", return_value=mock_resp):
        resultado = _llamar_revisor("rubrica de prueba", '{"test": 1}')

    assert resultado is not None
    assert "scores" in resultado


def test_llamar_revisor_devuelve_none_en_json_invalido():
    """_llamar_revisor devuelve None si el LLM no devuelve JSON válido."""
    from llm.revisor import _llamar_revisor

    mock_resp = _mock_resp("esto no es JSON en absoluto")
    with patch("llm.orchestrator.call", return_value=mock_resp):
        resultado = _llamar_revisor("rubrica", "{}")

    assert resultado is None
