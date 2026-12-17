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
    # Sinopsis de exactamente 75 palabras que menciona "Elena" para pasar todos los validadores.
    # Tiene planteamiento, giro y remate con objetos concretos (Fase 4: validador de palabras).
    sinopsis = (
        "Elena llega a la barbería con una foto de su hermana y le pide al barbero Carlos "
        "que le haga el mismo corte. Carlos acepta, pero cuando estira la foto descubre que "
        "está fechada hace veinte años y Elena no tiene ninguna hermana viva. Elena confiesa "
        "que la foto es de ella misma, antes del accidente que la dejó irreconocible. Carlos "
        "termina el corte en silencio y le devuelve el espejo."
    )
    version = {
        "titulo": "T", "angulo": "A", "personajes": ["P1"],
        "sinopsis": sinopsis, "gancho_final": "g", "tesis_central": "t",
        "hook_categoria": "conflicto", "hook_apertura": "h", "ambientacion": "a",
        "que_cambia": "q", "como_sirve_a_la_tesis": "c",
    }
    return LLMResponse(
        text="{}",
        parsed_json=parsed or {
            "version_1": {**version, "titulo": "T1", "angulo": "A1"},
            "version_2": {**version, "titulo": "T2", "angulo": "A2"},
            "version_3": {**version, "titulo": "T3", "angulo": "A3"},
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
    def test_groq_respeta_tope_configurable_gemini_recibe_original(self, monkeypatch):
        """Groq recibe el tope de GROQ_MAX_OUTPUT_TOKENS; Gemini, los tokens originales."""
        prov_groq = FakeProvider("groq", [AuthError("forzar fallback")])
        prov_gemini = FakeProvider("gemini", [_resp_ok("gemini")])
        _patch_providers(monkeypatch, {"groq": prov_groq, "gemini": prov_gemini, "ollama": FakeProvider("ollama", [])})

        import llm.orchestrator as orch
        import llm.config as cfg
        monkeypatch.setattr(cfg, "MAX_RETRIES_PER_PROVIDER", 1)
        monkeypatch.setattr(cfg, "GROQ_MAX_OUTPUT_TOKENS", 1200)
        monkeypatch.setattr(cfg, "CHAINS", {"historia": ["groq", "gemini"]})

        orch.call("historia", _req(max_tok=2500), ficha={})

        assert prov_groq._calls[0].max_output_tokens == 1200
        assert prov_gemini._calls[0].max_output_tokens == 2500


# ---------------------------------------------------------------------------
# Bloque 4: tests de contrato nuevos
# ---------------------------------------------------------------------------

class TestGroq429RateLimitNoBreakerLargo:
    """429 con 'rate limit reached' (TPM) NO debe abrir el circuit breaker de 1h."""

    def test_rate_limit_tpm_no_abre_breaker(self, monkeypatch):
        import llm.orchestrator as orch
        from llm.providers.groq import GroqProvider
        from llm.types import RateLimitError

        # Resetear breakers
        orch._BREAKER_OPEN_UNTIL.clear()

        def fake_generate(self, req):
            # retry_after_s > _MAX_RETRY_WAIT_S (10s) => break directo, sin sleep
            raise RateLimitError("Rate limit reached for requests", retry_after_s=60.0)

        monkeypatch.setattr(GroqProvider, "generate", fake_generate)
        monkeypatch.setattr(GroqProvider, "is_available", lambda self: True)

        # Desactivar gemini y ollama para que falle rápido
        from llm.providers.gemini import GeminiProvider
        from llm.providers.ollama import OllamaProvider
        monkeypatch.setattr(GeminiProvider, "is_available", lambda self: False)
        monkeypatch.setattr(OllamaProvider, "is_available", lambda self: False)

        with pytest.raises(Exception):
            orch.call("historia", _req(), ficha={})

        # El breaker de Groq NO debe estar abierto
        assert not orch._breaker_is_open("groq"), (
            "Un 429 de rate-limit por minuto NO debe abrir el circuit breaker de 1h"
        )


class TestFencesMarkdownProveedores:
    """Los 3 providers deben limpiar fences ``` antes de json.loads."""

    def test_groq_limpia_fences(self):
        from llm.providers.groq import _parse_json
        result = _parse_json('```json\n{"key": "value"}\n```')
        assert result == {"key": "value"}

    def test_gemini_limpia_fences(self):
        from llm.providers.gemini import _parse_json
        result = _parse_json('```\n{"key": "value"}\n```')
        assert result == {"key": "value"}

    def test_ollama_limpia_fences(self):
        from llm.providers.ollama import _parse_json
        result = _parse_json('```json\n{"key": "val"}\n```')
        assert result == {"key": "val"}

    def test_groq_lanza_invalid_output_si_no_json(self):
        from llm.providers.groq import _parse_json
        from llm.types import InvalidOutputError
        with pytest.raises(InvalidOutputError):
            _parse_json("esto no es json")

    def test_gemini_lanza_invalid_output_si_no_json(self):
        from llm.providers.gemini import _parse_json
        from llm.types import InvalidOutputError
        with pytest.raises(InvalidOutputError):
            _parse_json("esto no es json")

    def test_ollama_lanza_invalid_output_si_no_json(self):
        from llm.providers.ollama import _parse_json
        from llm.types import InvalidOutputError
        with pytest.raises(InvalidOutputError):
            _parse_json("esto no es json")


class TestValidadorPersonajesNuevaHistoria:
    """validar_personajes con ficha vacía usa los IDs de version_elegida."""

    def test_nueva_historia_sin_ficha_usa_version(self):
        from llm.validators import validar_personajes
        # Ficha vacía (nueva_historia)
        ficha = {}
        # Version tiene personajes P1 y P2
        version = {"personajes": [
            {"id": "P1", "nombre": "Ana"},
            {"id": "P2", "nombre": "Luis"},
        ]}
        # Respuesta correcta con P1 y P2
        parsed = {"personajes": [
            {"id": "P1", "nombre": "Ana", "rol": "protagonista",
             "ancla_consistencia": "cabello rojo", "prompt_visual_final": "Ana, cabello rojo"},
            {"id": "P2", "nombre": "Luis", "rol": "secundario",
             "ancla_consistencia": "traje azul", "prompt_visual_final": "Luis, traje azul"},
        ]}
        ok, errors = validar_personajes(parsed, ficha, version)
        assert ok, f"Debería pasar: {errors}"

    def test_nueva_historia_falta_personaje_de_version(self):
        from llm.validators import validar_personajes
        ficha = {}
        version = {"personajes": [
            {"id": "P1", "nombre": "Ana"},
            {"id": "P2", "nombre": "Luis"},
        ]}
        # Solo devuelve P1, falta P2
        parsed = {"personajes": [
            {"id": "P1", "nombre": "Ana", "rol": "protagonista",
             "ancla_consistencia": "x", "prompt_visual_final": "y"},
        ]}
        ok, errors = validar_personajes(parsed, ficha, version)
        assert not ok
        assert any("P2" in e for e in errors)


class TestNormalizarVersionDictStringRespaldo:
    """_normalizar_version_dict convierte strings en el array personajes a dicts."""

    def test_string_en_personajes_convierte_a_dict(self):
        import sys
        sys.path.insert(0, 'src')
        from pipeline_utils import _normalizar_version_dict
        raw = {
            "titulo": "Mi Video",
            "angulo": "Drama familiar",
            "personajes": ["Elena", "Carlos"],   # strings, no objetos
            "sinopsis": "Elena llega a la barbería con una foto y le pide al barbero Carlos que le haga el mismo corte que tenía antes del accidente. Carlos acepta pero descubre que la foto es de hace veinte años. Elena confiesa que era ella antes de que todo cambiara. Carlos termina el corte en silencio.",
            "gancho_final": "El giro final",
            "tesis_central": "La familia lo es todo",
            "hook_categoria": "conflicto",
        }
        result = _normalizar_version_dict(raw, idx=1, tesis_base="La familia lo es todo",
                                          angulo_default="drama", motor="gemini")
        personajes = result.get("personajes", [])
        assert len(personajes) == 2
        assert all(isinstance(p, dict) for p in personajes)
        assert personajes[0]["nombre"] == "Elena"
        assert personajes[1]["nombre"] == "Carlos"


class TestAdaptSchemaOllama:
    """_adapt_schema_for_provider reemplaza $defs por schema plano para Ollama."""

    def test_ollama_schema_con_defs_se_reemplaza(self):
        from llm.orchestrator import _adapt_schema_for_provider
        from llm.types import LLMRequest
        from llm.steps import SCHEMA_3_VERSIONES, SCHEMA_3_VERSIONES_GROQ

        req = LLMRequest(
            system="s", prompt="p", step_name="historia",
            json_schema=SCHEMA_3_VERSIONES,  # tiene $defs
        )
        adapted = _adapt_schema_for_provider(req, "ollama")
        assert "$defs" not in adapted.json_schema
        assert adapted.json_schema == SCHEMA_3_VERSIONES_GROQ

    def test_gemini_schema_con_defs_no_cambia(self):
        from llm.orchestrator import _adapt_schema_for_provider
        from llm.types import LLMRequest
        from llm.steps import SCHEMA_3_VERSIONES

        req = LLMRequest(
            system="s", prompt="p", step_name="historia",
            json_schema=SCHEMA_3_VERSIONES,
        )
        adapted = _adapt_schema_for_provider(req, "gemini")
        assert adapted.json_schema is SCHEMA_3_VERSIONES  # no cambia


# ---------------------------------------------------------------------------
# Fase 1 del plan de calidad: cadena, parches y presupuesto
# ---------------------------------------------------------------------------

class TestFase1Cadenas:
    def test_chains_sin_ollama_por_defecto(self):
        from llm.config import CHAINS
        assert all("ollama" not in cadena for cadena in CHAINS.values())
        # Fase 7: Gemini → Cohere → DeepSeek (sin openrouter ni groq)
        assert CHAINS["historia"] == ["gemini", "cohere", "deepseek"]
        assert CHAINS["revisar_desglose"] == ["deepseek", "gemini", "cohere"]
        assert CHAINS["revisor"][0] == "cohere"

    def test_construir_cadenas_con_ollama(self):
        from llm.config import construir_cadenas
        cadenas = construir_cadenas(incluir_ollama=True)
        # Fase 7: Gemini → Cohere → DeepSeek → Ollama
        assert cadenas["historia"] == ["gemini", "cohere", "deepseek", "ollama"]
        assert cadenas["revisor"] == ["cohere", "deepseek", "gemini", "ollama"]
        assert construir_cadenas(incluir_ollama=False)["titulos"] == ["gemini", "deepseek", "cohere"]

    def test_deepseek_presente_en_configuracion(self):
        """Fase 7: DeepSeek reemplaza a Groq en todas las cadenas"""
        from llm.config import RATE_LIMITS, PROVIDER_TIMEOUT_S, CHAINS
        # conftest.py sobreescribe RATE_LIMITS con valores de test (0)
        # Solo verificamos la presencia de deepseek
        assert "deepseek" in RATE_LIMITS
        assert "deepseek" in PROVIDER_TIMEOUT_S
        # Y que deepseek esté en las cadenas
        assert "deepseek" in CHAINS["desglose"]
        assert "groq" not in CHAINS["historia"]  # Groq eliminado en Fase 7


class TestFase1RevisarParches:
    def _desglose(self):
        return {
            "characters": ["P1", "P2"],
            "hooks": [{"id": "H1", "text": "h"}],
            "selected_hook_id": "H1",
            "scenes": [
                {"id": 1, "titulo": "Barberia", "action": "P2 corta", "escenario": "S1", "duration_sec": 8},
                {"id": 2, "titulo": "Calle", "action": "P1 corre", "escenario": "S2", "duration_sec": 7},
            ],
            "total_seconds": 15,
        }

    def test_builder_pide_parches_y_schema_corto(self):
        from llm.steps import SCHEMA_REVISAR_PATCHES, build_revisar_desglose_request

        req = build_revisar_desglose_request(self._desglose(), "cambia el titulo", {"estilo_data": {}})
        assert req.step_name == "revisar_desglose"
        assert req.json_schema == SCHEMA_REVISAR_PATCHES
        assert req.max_output_tokens <= 1000
        assert '"cambios"' in req.system

    def test_validator_acepta_parches_validos_y_rechaza_campo_raro(self):
        from llm.validators import validar_revisar_patches

        ok, errores = validar_revisar_patches(
            {"cambios": [{"scene_id": "2", "campo": "titulo", "valor": "Noche"}]}
        )
        assert ok and not errores
        ok2, errores2 = validar_revisar_patches(
            {"cambios": [{"scene_id": "2", "campo": "idioma", "valor": "en"}]}
        )
        assert not ok2 and any("no permitido" in e for e in errores2)

    def test_aplicar_patches_toca_solo_la_escena_pedida(self):
        from pasos_llm import _aplicar_patches_desglose

        base = self._desglose()
        salida = _aplicar_patches_desglose(
            base,
            [
                {"scene_id": "2", "campo": "titulo", "valor": "Calle de noche"},
                {"scene_id": "2", "campo": "duration_sec", "valor": "6"},
                {"scene_id": "9", "campo": "titulo", "valor": "fantasma"},
            ],
        )
        assert salida["scenes"][1]["titulo"] == "Calle de noche"
        assert salida["scenes"][1]["duration_sec"] == 6
        assert salida["scenes"][0]["titulo"] == "Barberia"      # escena 1 intacta
        assert base["scenes"][1]["titulo"] == "Calle"            # no muta el original
        assert len(salida["scenes"]) == 2                        # id 9 ignorado


class TestFase1GeminiRobustez:
    def test_is_available_acepta_clave_sin_prefijo_conocido(self, monkeypatch):
        import llm.config as cfg
        from llm.providers.gemini import GeminiProvider

        monkeypatch.setattr(cfg, "GEMINI_API_KEY", "CLAVE-NUEVO-FORMATO-1234567890")
        assert GeminiProvider().is_available() is True
        monkeypatch.setattr(cfg, "GEMINI_API_KEY", "corta")
        assert GeminiProvider().is_available() is False

    def test_raise_typed_usa_codigo_de_estado(self):
        from llm.types import QuotaExhaustedError, RateLimitError
        from llm.providers.gemini import GeminiProvider

        class ExcConCodigo(Exception):
            code = 429

        try:
            GeminiProvider._raise_typed(ExcConCodigo("rate limited"), "")
            raise AssertionError("debía lanzar RateLimitError")
        except RateLimitError:
            pass
        try:
            GeminiProvider._raise_typed(ExcConCodigo("daily tokens per day"), "quota per day")
            raise AssertionError("debía lanzar QuotaExhaustedError")
        except QuotaExhaustedError:
            pass

    def test_truncado_por_max_tokens_detecta_candidato(self):
        from llm.providers.gemini import _truncado_por_max_tokens

        class Razon:  # enum-like
            def __str__(self): return "FinishReason.MAX_TOKENS"

        class Cand:
            finish_reason = Razon()

        class Resp:
            candidates = [Cand()]

        assert _truncado_por_max_tokens(Resp()) is True
        assert _truncado_por_max_tokens(object()) is False


class TestFase1PresupuestoTokens:
    def test_proveedor_sin_presupuesto_se_salta_con_motivo(self, monkeypatch):
        prov_groq = FakeProvider("groq", [_resp_ok("groq")])
        prov_gemini = FakeProvider("gemini", [_resp_ok("gemini")])
        _patch_providers(monkeypatch, {"groq": prov_groq, "gemini": prov_gemini})

        import llm.config as cfg
        import llm.orchestrator as orch

        monkeypatch.setattr(cfg, "MAX_RETRIES_PER_PROVIDER", 1)
        monkeypatch.setattr(cfg, "CHAINS", {"historia": ["groq", "gemini"]})
        monkeypatch.setattr(
            cfg, "RATE_LIMITS",
            {"groq": {"tokens_per_min": 10, "requests_per_min": 30},
             "gemini": {"tokens_per_min": 0, "requests_per_min": 0}},
        )
        monkeypatch.setattr(orch, "_TOKEN_BUCKET", {"groq": [(0.0, 99999)]})

        resp = orch.call("historia", _req(max_tok=2000), ficha={})
        assert resp.provider == "gemini"
        assert prov_groq._calls == []  # groq nunca se llamó: no cabía en el tope


# ---------------------------------------------------------------------------
# Normalizador: campos rescatados (especie, hook_apertura, ambientacion, etc.)
# ---------------------------------------------------------------------------

_SINOPSIS_LARGA = (
    "Nemo descubre que su vecino Sombra nunca duerme. Lo sigue hasta una cueva "
    "submarina y encuentra un paquete sellado. Sombra lo atrapa, pero revela que "
    "ambos trabajan para el mismo equipo secreto. Sellan una alianza con el paquete "
    "como prueba. Una tercera sombra aparece en el fondo del arrecife."
)

class TestNormalizarVersionDictCamposExtendidos:
    """_normalizar_version_dict rescata especie, hook_apertura, ambientacion, etc."""

    def setup_method(self):
        import sys
        sys.path.insert(0, 'src')
        from pipeline_utils import _normalizar_version_dict
        self._fn = _normalizar_version_dict

    def _raw(self, **extra):
        base = {
            "titulo": "El pez esp\u00eda",
            "angulo": "Thriller submarin",
            "personajes": [
                {
                    "id": "P1", "nombre": "Nemo", "rol": "protagonista",
                    "rasgo_visual": "naranja con rayas", "descripcion_completa": "pez payaso naranja",
                    "especie": "pez payaso",
                },
            ],
            "sinopsis": _SINOPSIS_LARGA,
            "gancho_final": "Una tercera sombra aparece",
            "tesis_central": "La confianza se gana bajo el agua",
            "hook_categoria": "pregunta_retorica",
        }
        base.update(extra)
        return base

    def test_especie_se_rescata_en_personaje(self):
        result = self._fn(self._raw(), idx=1, tesis_base="La confianza se gana bajo el agua",
                          angulo_default="drama", motor="gemini")
        assert result["personajes"][0]["especie"] == "pez payaso"

    def test_especie_vacia_cuando_no_viene(self):
        raw = self._raw()
        raw["personajes"][0].pop("especie")
        result = self._fn(raw, idx=1, tesis_base="La confianza se gana bajo el agua",
                          angulo_default="drama", motor="gemini")
        assert result["personajes"][0]["especie"] == ""

    def test_hook_apertura_se_rescata(self):
        result = self._fn(
            self._raw(hook_apertura="\u00bfPor qu\u00e9 mi vecino nunca duerme?"),
            idx=1, tesis_base="La confianza se gana bajo el agua", angulo_default="d", motor="gemini",
        )
        assert result["hook_apertura"] == "\u00bfPor qu\u00e9 mi vecino nunca duerme?"

    def test_hook_apertura_fallback_a_hook_texto(self):
        result = self._fn(
            self._raw(hook_texto="Hook desde hook_texto"),
            idx=1, tesis_base="La confianza se gana bajo el agua", angulo_default="d", motor="gemini",
        )
        assert result["hook_apertura"] == "Hook desde hook_texto"

    def test_ambientacion_se_rescata(self):
        result = self._fn(
            self._raw(ambientacion="Arrecife de coral tropical"),
            idx=1, tesis_base="La confianza se gana bajo el agua", angulo_default="d", motor="gemini",
        )
        assert result["ambientacion"] == "Arrecife de coral tropical"

    def test_que_cambia_y_como_sirve_se_rescatan(self):
        result = self._fn(
            self._raw(que_cambia="El mecanismo del conflicto", como_sirve_a_la_tesis="Refuerza la tesis"),
            idx=1, tesis_base="La confianza se gana bajo el agua", angulo_default="d", motor="gemini",
        )
        assert result["que_cambia"] == "El mecanismo del conflicto"
        assert result["como_sirve_a_la_tesis"] == "Refuerza la tesis"

    def test_campos_extendidos_vacios_por_defecto(self):
        result = self._fn(self._raw(), idx=1, tesis_base="La confianza se gana bajo el agua",
                          angulo_default="drama", motor="gemini")
        for campo in ("hook_apertura", "ambientacion", "que_cambia", "como_sirve_a_la_tesis"):
            assert result[campo] == "", f"{campo} deber\u00eda ser '' por defecto"


# ---------------------------------------------------------------------------
# Regresión: LLMRequest no acepta 'messages' -- Bug 3 de _generar_3_ideas
# ---------------------------------------------------------------------------

class TestLLMRequestNoMessages:
    """LLMRequest tiene 'system' y 'prompt', nunca 'messages'."""

    def test_llmrequest_no_acepta_messages(self):
        import pytest
        with pytest.raises(TypeError):
            LLMRequest(
                step_name="sugerir_ideas",
                messages=[{"role": "user", "content": "hola"}],
                system="sys",
                prompt="pmt",
            )

    def test_generar_3_ideas_construye_llmrequest_correctamente(self):
        """El code path de _generar_3_ideas crea LLMRequest sin 'messages'."""
        import inspect
        import historia as _hist
        src = inspect.getsource(_hist._generar_3_ideas)
        assert "messages=" not in src, \
            "_generar_3_ideas no debe pasar 'messages=' a LLMRequest"
        assert "system=" in src and "prompt=" in src, \
            "_generar_3_ideas debe pasar 'system=' y 'prompt=' a LLMRequest"

    def test_llamar_llm_ficha_construye_llmrequest_correctamente(self):
        """El code path de _llamar_llm_ficha también usa system/prompt."""
        import inspect
        import historia as _hist
        src = inspect.getsource(_hist._llamar_llm_ficha)
        # La llamada a LLMRequest no debe usar 'messages='
        import re
        llmrequest_calls = re.findall(r'LLMRequest\([^)]*\)', src, re.DOTALL)
        for call in llmrequest_calls:
            assert "messages=" not in call, \
                f"_llamar_llm_ficha pasa 'messages=' a LLMRequest: {call[:80]}"

    def test_sugerir_ideas_en_chains(self):
        from llm.config import CHAINS
        assert "sugerir_ideas" in CHAINS, "sugerir_ideas debe estar en CHAINS"
        assert "gemini" in CHAINS["sugerir_ideas"]

    def test_ficha_desde_idea_en_chains(self):
        from llm.config import CHAINS
        assert "ficha_desde_idea" in CHAINS, "ficha_desde_idea debe estar en CHAINS"
        assert "gemini" in CHAINS["ficha_desde_idea"]

    def test_presupuesto_permite_fallback_y_state_lock(self):
        """PASO_PRESUPUESTO_S >= 120 permite fallback tras timeout y existe _STATE_LOCK."""
        from llm import config, orchestrator
        assert config.PASO_PRESUPUESTO_S >= 120
        assert hasattr(orchestrator, "_STATE_LOCK")

    def test_llamar_llm_ficha_sin_bypass_groq_directo(self):
        """_llamar_llm_ficha delega todo al orquestador sin llamar a groq.Groq directo."""
        import inspect
        import historia as _hist
        src = inspect.getsource(_hist._llamar_llm_ficha)
        assert "groq.Groq" not in src and "_groq_sdk.Groq" not in src

    def test_orchestrator_registra_request_por_cada_intento(self, monkeypatch):
        """Si hay reintento por validación fallida, ambos intentos se registran en _REQUEST_BUCKET."""
        from llm import orchestrator, config
        from llm.types import LLMRequest, LLMResponse

        orchestrator._BREAKER_OPEN_UNTIL.clear()
        orchestrator._REQUEST_BUCKET.clear()
        orchestrator._TOKEN_BUCKET.clear()

        llamadas = {"n": 0}

        class _FakeProvider:
            name = "gemini"
            def is_available(self) -> bool:
                return True
            def generate(self, req: LLMRequest) -> LLMResponse:
                llamadas["n"] += 1
                if llamadas["n"] == 1:
                    return LLMResponse(
                        text="{}", parsed_json={}, provider="gemini",
                        model="m", tokens_in=10, tokens_out=10, latency_ms=10,
                    )
                return LLMResponse(
                    text='{"titulo_1":"A","titulo_2":"B","titulo_3":"C","descripcion_portada":"D","hashtags":["#x"]}',
                    parsed_json={"titulo_1":"A","titulo_2":"B","titulo_3":"C","descripcion_portada":"D","hashtags":["#x"]},
                    provider="gemini", model="m", tokens_in=10, tokens_out=10, latency_ms=10,
                )

        monkeypatch.setitem(orchestrator._PROVIDERS, "gemini", _FakeProvider())
        monkeypatch.setattr(config, "MAX_RETRIES_PER_PROVIDER", 2)
        req = LLMRequest(system="sys", prompt="usr", step_name="titulos")
        resp = orchestrator.call("titulos", req, force_provider="gemini")
        assert resp.attempts == 2
        assert len(orchestrator._REQUEST_BUCKET.get("gemini", [])) == 2

    def test_gemini_503_hace_fallback_a_modelo_alternativo(self, monkeypatch):
        """Si el modelo principal de Gemini responde 503, GeminiProvider intenta GEMINI_MODEL_FALLBACK."""
        from types import SimpleNamespace
        from llm import config
        from llm.providers.gemini import GeminiProvider
        from llm.types import LLMRequest

        prov = GeminiProvider()
        llamados = []

        class _FakeModels:
            def generate_content(self, model, contents, config):
                llamados.append(model)
                if len(llamados) == 1:
                    err = Exception("503 UNAVAILABLE. high demand")
                    err.code = 503
                    raise err
                return SimpleNamespace(
                    text="ok",
                    candidates=[SimpleNamespace(finish_reason="STOP")],
                    usage_metadata=SimpleNamespace(prompt_token_count=5, candidates_token_count=5),
                )

        monkeypatch.setattr(prov, "_client_instance", lambda: SimpleNamespace(models=_FakeModels()))
        monkeypatch.setattr(config, "GEMINI_MODEL", "gemini-3.5-flash-lite")
        monkeypatch.setattr(config, "GEMINI_MODEL_FALLBACK", "gemini-2.5-flash")

        resp = prov.generate(LLMRequest(system="s", prompt="p", step_name="titulos"))
        assert llamados == ["gemini-3.5-flash-lite", "gemini-2.5-flash"]
        assert resp.model == "gemini-2.5-flash"
        assert resp.text == "ok"

    def test_openrouter_y_cohere_providers_registrados_y_disponibilidad(self, monkeypatch):
        """OpenRouterProvider y CohereProvider están registrados en _PROVIDERS y respetan sus API keys."""
        from llm import orchestrator, config
        assert "openrouter" in orchestrator._PROVIDERS
        assert "cohere" in orchestrator._PROVIDERS

        monkeypatch.setattr(config, "OPENROUTER_API_KEY", "")
        monkeypatch.setattr(config, "COHERE_API_KEY", "")
        assert not orchestrator._PROVIDERS["openrouter"].is_available()
        assert not orchestrator._PROVIDERS["cohere"].is_available()

        monkeypatch.setattr(config, "OPENROUTER_API_KEY", "sk-or-v1-test123456")
        monkeypatch.setattr(config, "COHERE_API_KEY", "cohere-test-123456")
        assert orchestrator._PROVIDERS["openrouter"].is_available()
        assert orchestrator._PROVIDERS["cohere"].is_available()




