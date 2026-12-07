"""
Tests de regresión para los 4 bugs del orquestador.
Usan providers falsos (mocks) -- no llaman a ninguna API real.
"""
from __future__ import annotations

import sys
sys.path.insert(0, 'src')

import pytest
from dataclasses import replace
from llm.types import (
    LLMRequest, LLMResponse, LLMError,
    RateLimitError, AuthError, QuotaExhaustedError,
    ServerError, TimeoutError, AllProvidersFailedError,
    InvalidOutputError,
)
from llm.providers.base import BaseProvider


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _req(prompt: str = "prompt base", max_tok: int = 2000) -> LLMRequest:
    return LLMRequest(
        system="sistema",
        prompt=prompt,
        step_name="historia",
        json_schema={"type": "object", "properties": {
            "version_1": {"type": "object"},
            "version_2": {"type": "object"},
            "version_3": {"type": "object"},
        }, "required": ["version_1", "version_2", "version_3"]},
        temperature=0.5,
        max_output_tokens=max_tok,
    )


def _resp_ok(provider: str = "groq", parsed: dict | None = None) -> LLMResponse:
    # La sinopsis menciona "Elena" para pasar el validador de personajes en la ficha
    sinopsis = "Elena descubre algo sorprendente que cambia todo lo que creía saber sobre su vida."
    return LLMResponse(
        text="{}",
        parsed_json=parsed or {
            "version_1": {"titulo": "T1", "angulo": "A1", "personajes": ["P1"],
                          "sinopsis": sinopsis, "gancho_final": "g", "tesis_central": "t"},
            "version_2": {"titulo": "T2", "angulo": "A2", "personajes": ["P1"],
                          "sinopsis": sinopsis, "gancho_final": "g", "tesis_central": "t"},
            "version_3": {"titulo": "T3", "angulo": "A3", "personajes": ["P1"],
                          "sinopsis": sinopsis, "gancho_final": "g", "tesis_central": "t"},
        },
        provider=provider, model="test", tokens_in=100, tokens_out=200, latency_ms=500,
    )


class FakeProvider(BaseProvider):
    """Provider configurable para tests."""
    def __init__(self, name: str, responses: list):
        self.name = name
        self._responses = list(responses)  # cada elemento: LLMResponse | Exception
        self._calls: list[LLMRequest] = []

    def is_available(self) -> bool:
        return True

    def generate(self, request: LLMRequest) -> LLMResponse:
        self._calls.append(request)
        resp = self._responses.pop(0) if self._responses else ServerError("sin respuestas")
        if isinstance(resp, Exception):
            raise resp
        return resp


# ---------------------------------------------------------------------------
# Monkey-patch del orquestador para usar providers falsos
# ---------------------------------------------------------------------------

def _patch_providers(monkeypatch, providers_map: dict):
    import llm.orchestrator as orch
    monkeypatch.setattr(orch, "_PROVIDERS", providers_map)
    monkeypatch.setattr(orch, "_BREAKER_OPEN_UNTIL", {})


# ---------------------------------------------------------------------------
# BUG 1: Hint no debe duplicarse ni contaminar el siguiente proveedor
# ---------------------------------------------------------------------------

class TestBug1HintNoSeDuplica:
    def test_reintento_usa_prompt_original_mas_hint_una_vez(self, monkeypatch):
        """El segundo intento debe tener el prompt base + hint UNA sola vez."""
        ficha = {"personajes": [{"id": "P1", "nombre": "Elena"}]}

        # Primer intento: JSON válido pero sin campos requeridos (falla validación)
        resp_malo = LLMResponse(
            text='{"version_1": {}, "version_2": {}, "version_3": {}}',
            parsed_json={"version_1": {}, "version_2": {}, "version_3": {}},
            provider="groq", model="test", tokens_in=10, tokens_out=20, latency_ms=100,
        )
        prov = FakeProvider("groq", [resp_malo, _resp_ok("groq")])
        _patch_providers(monkeypatch, {"groq": prov, "gemini": FakeProvider("gemini", []), "ollama": FakeProvider("ollama", [])})

        import llm.orchestrator as orch
        import llm.config as cfg
        monkeypatch.setattr(cfg, "MAX_RETRIES_PER_PROVIDER", 2)
        monkeypatch.setattr(cfg, "CHAINS", {"historia": ["groq"]})

        orch.call("historia", _req(), ficha=ficha)

        assert len(prov._calls) == 2
        prompt_base = prov._calls[0].prompt
        prompt_reintento = prov._calls[1].prompt

        # El reintento debe empezar con el prompt base
        assert prompt_reintento.startswith(prompt_base), "El reintento no parte del prompt base"
        # El hint debe aparecer exactamente UNA vez
        hint_count = prompt_reintento.count("falló la validación")
        assert hint_count == 1, f"El hint aparece {hint_count} veces (esperado 1)"

    def test_segundo_proveedor_no_recibe_hint_del_primero(self, monkeypatch):
        """Cuando falla el proveedor 1 y pasa al 2, el prompt del 2 no lleva el hint del 1."""
        ficha = {"personajes": [{"id": "P1", "nombre": "Elena"}]}
        resp_malo = LLMResponse(
            text='{"version_1": {}, "version_2": {}, "version_3": {}}',
            parsed_json={"version_1": {}, "version_2": {}, "version_3": {}},
            provider="groq", model="test", tokens_in=10, tokens_out=20, latency_ms=100,
        )
        prov_groq = FakeProvider("groq", [resp_malo, resp_malo])  # falla ambos intentos
        prov_gemini = FakeProvider("gemini", [_resp_ok("gemini")])
        _patch_providers(monkeypatch, {"groq": prov_groq, "gemini": prov_gemini, "ollama": FakeProvider("ollama", [])})

        import llm.orchestrator as orch
        import llm.config as cfg
        monkeypatch.setattr(cfg, "MAX_RETRIES_PER_PROVIDER", 2)
        monkeypatch.setattr(cfg, "CHAINS", {"historia": ["groq", "gemini"]})

        orch.call("historia", _req("prompt limpio"), ficha=ficha)

        assert len(prov_gemini._calls) == 1
        # El prompt de Gemini no debe tener el hint de Groq
        assert "falló la validación" not in prov_gemini._calls[0].prompt, \
            "El hint del proveedor anterior contamina al siguiente"
        assert prov_gemini._calls[0].prompt == "prompt limpio"


# ---------------------------------------------------------------------------
# BUG 2: InvalidOutputError debe ser capturado y pasar al siguiente proveedor
# ---------------------------------------------------------------------------

class TestBug2InvalidOutputCapturado:
    def test_invalid_output_pasa_al_siguiente_proveedor(self, monkeypatch):
        """Si Gemini lanza InvalidOutputError, el orquestador intenta con Groq."""
        prov_gemini = FakeProvider("gemini", [
            InvalidOutputError("respuesta no es JSON", errors=["La respuesta no es un objeto JSON."])
        ])
        prov_groq = FakeProvider("groq", [_resp_ok("groq")])
        _patch_providers(monkeypatch, {"gemini": prov_gemini, "groq": prov_groq, "ollama": FakeProvider("ollama", [])})

        import llm.orchestrator as orch
        import llm.config as cfg
        monkeypatch.setattr(cfg, "MAX_RETRIES_PER_PROVIDER", 2)
        monkeypatch.setattr(cfg, "CHAINS", {"historia": ["gemini", "groq"]})

        resp = orch.call("historia", _req(), ficha={})
        assert resp.provider == "groq", "Debería haber caído a Groq tras InvalidOutputError de Gemini"

    def test_exception_inesperada_va_a_all_reasons_no_sale(self, monkeypatch):
        """Una excepción no tipada no debe salir de call(), debe ir a all_reasons."""
        prov_groq = FakeProvider("groq", [RuntimeError("error raro de red")])
        prov_gemini = FakeProvider("gemini", [_resp_ok("gemini")])
        _patch_providers(monkeypatch, {"groq": prov_groq, "gemini": prov_gemini, "ollama": FakeProvider("ollama", [])})

        import llm.orchestrator as orch
        import llm.config as cfg
        monkeypatch.setattr(cfg, "MAX_RETRIES_PER_PROVIDER", 1)
        monkeypatch.setattr(cfg, "CHAINS", {"historia": ["groq", "gemini"]})

        # No debe lanzar RuntimeError, debe completar con gemini
        resp = orch.call("historia", _req(), ficha={})
        assert resp.provider == "gemini"


# ---------------------------------------------------------------------------
# BUG 3: fallback_reason siempre se registra cuando hay all_reasons
# ---------------------------------------------------------------------------

class TestBug3FallbackReason:
    def test_fallback_reason_cuando_primer_proveedor_falla(self, monkeypatch):
        """Si Gemini falla y Groq OK en intento 1, resp.fallback_reason no debe ser None."""
        prov_gemini = FakeProvider("gemini", [AuthError("key inválida")])
        prov_groq = FakeProvider("groq", [_resp_ok("groq")])
        _patch_providers(monkeypatch, {"gemini": prov_gemini, "groq": prov_groq, "ollama": FakeProvider("ollama", [])})

        import llm.orchestrator as orch
        import llm.config as cfg
        monkeypatch.setattr(cfg, "MAX_RETRIES_PER_PROVIDER", 1)
        monkeypatch.setattr(cfg, "CHAINS", {"historia": ["gemini", "groq"]})

        resp = orch.call("historia", _req(), ficha={})
        assert resp.provider == "groq"
        assert resp.fallback_reason is not None, "fallback_reason debe registrar que gemini falló"
        assert "gemini" in resp.fallback_reason.lower()


# ---------------------------------------------------------------------------
# BUG 4: RateLimitError con retry_after > 8s debe hacer break, no dormir
# ---------------------------------------------------------------------------

class TestBug4RateLimitGroq:
    def test_rate_limit_largo_hace_break_no_duerme(self, monkeypatch):
        """Si retry_after_s > 8, el orquestador no debe dormir y debe pasar al siguiente."""
        import llm.orchestrator as orch
        import llm.config as cfg

        sleeps: list[float] = []
        monkeypatch.setattr(orch.time, "sleep", lambda s: sleeps.append(s))

        prov_groq = FakeProvider("groq", [
            RateLimitError("limite", retry_after_s=60.0),
        ])
        prov_gemini = FakeProvider("gemini", [_resp_ok("gemini")])
        _patch_providers(monkeypatch, {"groq": prov_groq, "gemini": prov_gemini, "ollama": FakeProvider("ollama", [])})

        monkeypatch.setattr(cfg, "MAX_RETRIES_PER_PROVIDER", 2)
        monkeypatch.setattr(cfg, "CHAINS", {"historia": ["groq", "gemini"]})

        resp = orch.call("historia", _req(), ficha={})
        assert resp.provider == "gemini", "Debe pasar a Gemini sin reintentar Groq"
        assert len(sleeps) == 0 or max(sleeps) < 10, "No debe dormir más de 10s"
        assert len(prov_groq._calls) == 1, "Solo debe intentar Groq una vez con retry_after largo"


# ---------------------------------------------------------------------------
# Extra: Groq recibe max_output_tokens ajustado, Gemini recibe el original
# ---------------------------------------------------------------------------

class TestMaxTokensPorProveedor:
    def test_groq_recibe_950_gemini_recibe_original(self, monkeypatch):
        """Groq nunca recibe más de 950 tokens; Gemini recibe los tokens originales."""
        prov_groq = FakeProvider("groq", [AuthError("forzar fallback")])
        prov_gemini = FakeProvider("gemini", [_resp_ok("gemini")])
        _patch_providers(monkeypatch, {"groq": prov_groq, "gemini": prov_gemini, "ollama": FakeProvider("ollama", [])})

        import llm.orchestrator as orch
        import llm.config as cfg
        monkeypatch.setattr(cfg, "MAX_RETRIES_PER_PROVIDER", 1)
        monkeypatch.setattr(cfg, "CHAINS", {"historia": ["groq", "gemini"]})

        orch.call("historia", _req(max_tok=2500), ficha={})

        assert prov_groq._calls[0].max_output_tokens <= 950
        assert prov_gemini._calls[0].max_output_tokens == 2500
