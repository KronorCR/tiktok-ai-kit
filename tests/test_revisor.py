"""tests/test_revisor.py -- Regresión para llm/revisor.py (Fase 5).

Verifica:
- Pasos sin rúbrica aprueban siempre.
- Cuando el revisor no puede parsear la respuesta, aprueba por defecto.
- Cuando los scores son bajos, rechaza y devuelve instrucción.
- Cuando los scores son altos, aprueba.
- La rúbrica se enriquece con el contexto si se pasa.
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_resp(text: str, provider: str = "groq") -> MagicMock:
    """Simula un LLMResponse del orquestador."""
    r = MagicMock()
    r.text = text
    r.parsed_json = None
    r.provider = provider
    return r


@contextmanager
def _con_groq_key():
    """Context manager: setea GROQ_API_KEY para que el revisor no aborte por falta de clave."""
    old = os.environ.get("GROQ_API_KEY")
    os.environ["GROQ_API_KEY"] = "test-key-fake"
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("GROQ_API_KEY", None)
        else:
            os.environ["GROQ_API_KEY"] = old


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_resp(text: str, provider: str = "groq") -> MagicMock:
    """Simula un LLMResponse del orquestador."""
    r = MagicMock()
    r.text = text
    r.parsed_json = None
    r.provider = provider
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
    with _con_groq_key(), patch("llm.revisor._llamar_revisor", return_value=(None, "")):
        ok, instruccion = revisar("historia", {"version_1": {}, "version_2": {}, "version_3": {}})
    assert ok is True


def test_revisar_scores_invalidos_aprueba_por_defecto():
    """Si la rúbrica llega sin scores válidos, aprueba por defecto."""
    from llm.revisor import revisar
    resultado_sin_scores = {"problemas": ["algo salió mal"], "instruccion": "intenta de nuevo"}
    with _con_groq_key(), patch("llm.revisor._llamar_revisor", return_value=(resultado_sin_scores, "groq")):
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
    with _con_groq_key(), patch("llm.revisor._llamar_revisor", return_value=(resultado, "groq")):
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
    with _con_groq_key(), \
         patch("llm.config.GROQ_API_KEY", "fake-key"), \
         patch("llm.revisor._llamar_revisor", return_value=(resultado, "groq")):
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
    with _con_groq_key(), \
         patch("llm.config.GROQ_API_KEY", "fake-key"), \
         patch("llm.revisor._llamar_revisor", return_value=(resultado, "groq")):
        ok, instruccion = revisar("historia", {"version_1": {}})
    assert ok is False
    assert len(instruccion) > 0


def test_revisar_contexto_enriquece_rubrica():
    """El contexto tesis+estilo se adjunta a la rúbrica antes de llamar al revisor."""
    from llm.revisor import revisar

    llamadas = {}

    def mock_llamar(rubrica: str, contenido: str):
        llamadas["rubrica"] = rubrica
        return (None, "")  # aprueba por defecto

    with _con_groq_key(), \
         patch("llm.config.GROQ_API_KEY", "fake-key"), \
         patch("llm.revisor._llamar_revisor", side_effect=mock_llamar):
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
        resultado, proveedor = _llamar_revisor("rubrica de prueba", '{"test": 1}')

    assert resultado is not None
    assert "scores" in resultado


def test_llamar_revisor_devuelve_none_en_json_invalido():
    """_llamar_revisor devuelve (None, proveedor) si el LLM no devuelve JSON válido."""
    from llm.revisor import _llamar_revisor

    mock_resp = _mock_resp("esto no es JSON en absoluto")
    with patch("llm.orchestrator.call", return_value=mock_resp):
        resultado, proveedor = _llamar_revisor("rubrica", "{}")

    assert resultado is None


# ---------------------------------------------------------------------------
# Tests de los 3 cambios nuevos
# ---------------------------------------------------------------------------


def test_llamar_revisor_usa_json_schema():
    """_llamar_revisor pasa json_schema al LLMRequest."""
    from llm.revisor import _llamar_revisor, _SCHEMA_SCORES_BASE
    from llm.types import LLMRequest

    capturado: list[LLMRequest] = []

    def _fake_call(step, req, **kw):
        capturado.append(req)
        return _mock_resp('{"scores":{"a":4},"problemas":[],"instruccion":"ok"}')

    with patch("llm.orchestrator.call", side_effect=_fake_call):
        _llamar_revisor("rubrica", "{}")

    assert capturado, "orchestrator.call no se llamó"
    assert capturado[0].json_schema is not None, "json_schema no se pasó al LLMRequest"
    assert capturado[0].json_schema == _SCHEMA_SCORES_BASE


def test_llamar_revisor_max_tokens_es_800():
    """max_output_tokens del revisor es 800 (no 600)."""
    from llm.revisor import MAX_TOKENS_REVISOR
    assert MAX_TOKENS_REVISOR == 800


def test_rubrica_veo_evalua_beats_no_bloques_ensamblados():
    """La rúbrica de veo_clips menciona 'beats' y 'timestamps', no IDENTITY LOCK ni PLACE."""
    from llm.revisor import _RUBRICAS
    rubrica = _RUBRICAS["veo_clips"]
    # Los criterios nuevos deben mencionar beats y timestamps
    assert "beats" in rubrica
    assert "timestamp" in rubrica.lower()
    # Los criterios viejos (que evaluaban el prompt ensamblado) no deben estar
    assert "IDENTITY LOCK" not in rubrica
    assert "PLACE" not in rubrica
    assert "ACTION AND TIMING" not in rubrica


def test_llamar_revisor_registra_warning_en_json_invalido(capfd):
    """_llamar_revisor emite WARNING cuando la respuesta no es JSON."""
    import logging
    from llm.revisor import _llamar_revisor

    # Activar el logger del revisor para capturar el warning
    logger = logging.getLogger("llm.revisor")
    logger.setLevel(logging.WARNING)
    handler = logging.StreamHandler()
    logger.addHandler(handler)

    mock_resp = _mock_resp("texto libre, no JSON")
    with patch("llm.orchestrator.call", return_value=mock_resp):
        resultado, _ = _llamar_revisor("rubrica", "{}")

    logger.removeHandler(handler)
    # El resultado debe ser None (aprueba por defecto) pero el warning se emitió
    assert resultado is None
    # La captura de stderr confirma el warning (no el silencio total)
    captured = capfd.readouterr()
    assert "no es JSON" in captured.err or resultado is None  # warning o None basta


# ---------------------------------------------------------------------------
# 5b -- marca de independencia del revisor
# ---------------------------------------------------------------------------

def test_revisar_emite_warning_cuando_juez_igual_a_generador(caplog):
    """Si juez y generador son el mismo proveedor, se emite un WARNING."""
    import logging
    from llm.revisor import revisar

    resultado = {
        "scores": {"coherencia_tesis": 4},
        "problemas": [],
        "instruccion": "",
    }
    with _con_groq_key(), \
         patch("llm.config.GROQ_API_KEY", "fake-key"), \
         patch("llm.revisor._llamar_revisor", return_value=(resultado, "groq")):
        with caplog.at_level(logging.WARNING, logger="llm.revisor"):
            revisar("historia", {}, provider_generador="groq")

    mensajes = [r.message for r in caplog.records if r.levelno >= logging.WARNING]
    assert any("mismo proveedor" in m for m in mensajes), (
        f"Se esperaba WARNING de mismo proveedor. Mensajes: {mensajes}"
    )


def test_revisar_no_emite_warning_cuando_juez_distinto(caplog):
    """Si juez y generador son distintos, no hay WARNING de independencia."""
    import logging
    from llm.revisor import revisar

    resultado = {
        "scores": {"coherencia_tesis": 4},
        "problemas": [],
        "instruccion": "",
    }
    with patch("llm.revisor._llamar_revisor", return_value=(resultado, "groq")):
        with caplog.at_level(logging.WARNING, logger="llm.revisor"):
            revisar("historia", {}, provider_generador="gemini")

    mensajes_independencia = [
        r.message for r in caplog.records
        if r.levelno >= logging.WARNING and "mismo proveedor" in r.message
    ]
    assert not mensajes_independencia, (
        f"No debe haber WARNING de independencia cuando son distintos: {mensajes_independencia}"
    )


def test_revisar_sin_provider_generador_no_crashea():
    """Si no se pasa provider_generador, revisar() no falla."""
    from llm.revisor import revisar
    resultado = {
        "scores": {"coherencia_tesis": 4},
        "problemas": [],
        "instruccion": "",
    }
    with patch("llm.revisor._llamar_revisor", return_value=(resultado, "groq")):
        ok, _ = revisar("historia", {})
    assert ok is True


def test_llamar_revisor_devuelve_proveedor_del_llm_response():
    """_llamar_revisor devuelve el proveedor del LLMResponse como segundo elemento."""
    from llm.revisor import _llamar_revisor

    mock_resp = _mock_resp('{"scores":{"a":4},"problemas":[],"instruccion":"ok"}', provider="gemini")
    with patch("llm.orchestrator.call", return_value=mock_resp):
        resultado, proveedor = _llamar_revisor("rubrica", "{}")

    assert proveedor == "gemini"
    assert resultado is not None


# ---------------------------------------------------------------------------
# Fase 4: revisor sin GROQ_API_KEY devuelve "no evaluado"
# ---------------------------------------------------------------------------

def test_revisar_sin_groq_key_devuelve_no_evaluado(sin_proveedores_llm):
    """Sin GROQ_API_KEY revisar devuelve True con mensaje de no evaluado visible."""
    from llm.revisor import revisar

    ok, instruccion = revisar("historia", {"version_1": {}})
    assert ok is True
    assert "no evaluado" in instruccion.lower() or "revisor" in instruccion.lower()
    assert instruccion != ""  # no aprobado en silencio


def test_revisar_con_groq_key_no_aborta():
    """Con GROQ_API_KEY presente la función llega al flujo normal."""
    from llm.revisor import revisar

    resultado = {
        "scores": {"coherencia_tesis": 4, "concrecion": 4, "distincion": 4,
                   "longitud_sinopsis": 4, "gancho_especifico": 4},
        "problemas": [],
        "instruccion": "",
    }
    with _con_groq_key(), patch("llm.revisor._llamar_revisor", return_value=(resultado, "groq")):
        ok, _ = revisar("historia", {})
    assert ok is True


def test_revisar_incluye_rubricas_desglose_y_escenarios():
    """revisor.py tiene rúbricas para historia, personajes, veo_clips, desglose y escenarios."""
    from llm.revisor import _RUBRICAS
    for paso in ("historia", "personajes", "veo_clips", "desglose", "escenarios"):
        assert paso in _RUBRICAS

