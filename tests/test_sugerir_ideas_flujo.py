"""Regresión del botón "Sugiéreme 3 ideas" (Paso 0 · Nueva historia).

Bug original: se llamaba ``_orch.call(req)`` (falta ``step_name``) -> TypeError
tragado por un ``except`` -> RuntimeError "No se pudieron generar ideas (Gemini y Groq fallaron)"
sin que ningún proveedor llegara a ejecutarse.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import pytest

import historia
from llm import orchestrator as orch
from llm.types import LLMResponse

IDEAS_OK = [
    "Un pulpo contable descubre que su jefe cangrejo evade impuestos",
    "Una tortuga abuela se niega a ceder su concha familiar al nieto",
    "Dos delfines amigos compiten por el mismo cardumen secreto",
]


class _Proveedor:
    """Proveedor falso con el contrato de BaseProvider."""

    def __init__(self, data=None, *, texto=None, parsed=True, disponible=True):
        self._data = data
        self._texto = texto
        self._parsed = parsed
        self._disponible = disponible
        self.requests: list = []

    def is_available(self) -> bool:
        return self._disponible

    def generate(self, request):
        self.requests.append(request)
        texto = self._texto if self._texto is not None else json.dumps(self._data)
        parsed = self._data if self._parsed else None
        return LLMResponse(
            text=texto, parsed_json=parsed, provider="fake", model="fake",
            tokens_in=1, tokens_out=1, latency_ms=1,
        )


@pytest.fixture(autouse=True)
def _orquestador_limpio(monkeypatch):
    monkeypatch.setattr(orch, "_BREAKER_OPEN_UNTIL", {})
    monkeypatch.setattr(orch, "_TOKEN_BUCKET", {})
    monkeypatch.setattr(orch, "_REQUEST_BUCKET", {})


def _instalar(monkeypatch, gemini, deepseek=None, cohere=None):
    """Fase 7: instala mocks para gemini, deepseek, cohere"""
    monkeypatch.setitem(orch._PROVIDERS, "gemini", gemini)
    monkeypatch.setitem(orch._PROVIDERS, "deepseek", deepseek or _Proveedor(disponible=False))
    monkeypatch.setitem(orch._PROVIDERS, "cohere", cohere or _Proveedor(disponible=False))


def test_devuelve_tres_ideas_usa_paso_correcto(monkeypatch):
    gemini = _Proveedor({"ideas": IDEAS_OK})
    _instalar(monkeypatch, gemini)
    result = historia._generar_3_ideas("animales marinos")
    assert result == IDEAS_OK
    assert len(gemini.requests) == 1
    assert gemini.requests[0].step_name == "sugerir_ideas"


def test_respaldo_por_texto_si_parsed_json_es_none(monkeypatch):
    _instalar(monkeypatch, _Proveedor({"ideas": IDEAS_OK}, parsed=False))
    assert historia._generar_3_ideas() == IDEAS_OK


def test_cae_a_deepseek_si_gemini_no_disponible(monkeypatch):
    """Fase 7: DeepSeek es el fallback primario (reemplaza a Groq)"""
    deepseek = _Proveedor({"ideas": IDEAS_OK})
    _instalar(monkeypatch, _Proveedor(disponible=False), deepseek)
    assert historia._generar_3_ideas() == IDEAS_OK
    assert len(deepseek.requests) == 1


def test_sin_proveedores_lanza_runtimeerror(monkeypatch):
    _instalar(monkeypatch, _Proveedor(disponible=False), _Proveedor(disponible=False))
    with pytest.raises(RuntimeError):
        historia._generar_3_ideas()


@pytest.mark.parametrize("data", [{"ideas": []}, {"otra_clave": 1}, {"ideas": "texto"}])
def test_respuesta_sin_ideas_lanza_runtimeerror(monkeypatch, data):
    _instalar(monkeypatch, _Proveedor(data))
    with pytest.raises(RuntimeError):
        historia._generar_3_ideas()


def test_guardia_estatica_firma_del_orquestador():
    """La firma en el fuente usa call('sugerir_ideas', req), nunca call(req)."""
    import inspect
    fuente = inspect.getsource(historia._generar_3_ideas)
    assert '_orch.call("sugerir_ideas", req)' in fuente, \
        "La firma incorrecta call(req) sigue presente"
    assert "_orch.call(req)" not in fuente


def test_guardia_estatica_ficha_desde_idea():
    """_llamar_llm_ficha también usa la firma correcta."""
    import inspect
    fuente = inspect.getsource(historia._llamar_llm_ficha)
    assert '_orch.call("ficha_desde_idea", req)' in fuente, \
        "ficha_desde_idea sigue usando la firma incorrecta"
    assert "_orch.call(req)" not in fuente


def test_sugerir_ideas_en_chains():
    from llm.config import CHAINS
    assert "sugerir_ideas" in CHAINS
    assert "gemini" in CHAINS["sugerir_ideas"]


def test_ficha_desde_idea_en_chains():
    from llm.config import CHAINS
    assert "ficha_desde_idea" in CHAINS
    assert "gemini" in CHAINS["ficha_desde_idea"]
