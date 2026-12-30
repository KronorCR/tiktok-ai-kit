"""
llm/orchestrator.py -- Cadena de fallback con reintentos y circuit breaker.
Uso:
    from .orchestrator import call
    response = call("historia", request, ficha=ficha_dict)
"""
from __future__ import annotations

import logging
import threading
import time
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from typing import Any

from . import config, telemetry
from .metrics import registrar_metrica
from .providers.base import BaseProvider
from .providers.cohere import CohereProvider
from .providers.deepseek import DeepSeekProvider  # Fase 7
from .providers.gemini import GeminiProvider
from .providers.groq import GroqProvider
from .providers.ollama import OllamaProvider
from .providers.openrouter import OpenRouterProvider
from .types import (
    AllProvidersFailedError, AuthError, InvalidOutputError,
    LLMRequest, LLMResponse, QuotaExhaustedError, RateLimitError,
    ServerError, TimeoutError,
)
from .validators import validar_cambios_aplicados, validar

logger = logging.getLogger(__name__)# ---------------------------------------------------------------------------
# Instancias únicas de cada proveedor
# ---------------------------------------------------------------------------
_PROVIDERS: dict[str, BaseProvider] = {
    "groq":       GroqProvider(),
    "gemini":     GeminiProvider(),
    "openrouter": OpenRouterProvider(),
    "cohere":     CohereProvider(),
    "deepseek":   DeepSeekProvider(),  # Fase 7
    "ollama":     OllamaProvider(),
}

# ---------------------------------------------------------------------------
# Circuit breaker: {provider_name: datetime_hasta_que_está_cerrado}
# ---------------------------------------------------------------------------
_STATE_LOCK = threading.Lock()
_BREAKER_OPEN_UNTIL: dict[str, datetime] = {}

# Límite de retry_after_s a partir del cual hacemos break directo (no dormimos)
_MAX_RETRY_WAIT_S = 10.0


def _breaker_is_open(name: str) -> bool:
    with _STATE_LOCK:
        until = _BREAKER_OPEN_UNTIL.get(name)
        if until is None:
            return False
        if datetime.now(timezone.utc) >= until:
            del _BREAKER_OPEN_UNTIL[name]
            return False
        return True


def _open_breaker(name: str, ttl_s: float | None = None) -> None:
    with _STATE_LOCK:
        _BREAKER_OPEN_UNTIL[name] = datetime.now(timezone.utc) + timedelta(
            seconds=ttl_s if ttl_s is not None else config.CIRCUIT_BREAKER_TTL_S
        )


def reset_breaker(name: str) -> None:
    """Resetea el circuit breaker de un proveedor (lo vuelve disponible)."""
    with _STATE_LOCK:
        _BREAKER_OPEN_UNTIL.pop(name, None)


def _adapt_schema_for_provider(req: LLMRequest, provider_name: str) -> LLMRequest:
    """Devuelve copia del request con el schema adaptado al proveedor.

    - Ollama 0.6.x no soporta $defs/$ref: si el schema los usa, sustituye por SCHEMA_3_VERSIONES_GROQ.
    - Groq ya recibe SCHEMA_3_VERSIONES_GROQ desde build_historia_request; no necesita ajuste.
    """
    if provider_name == "ollama" and req.json_schema is not None:
        schema = req.json_schema
        if "$defs" in schema or any("$ref" in str(v) for v in schema.get("properties", {}).values()):
            from .steps import SCHEMA_3_VERSIONES_GROQ
            return replace(req, json_schema=SCHEMA_3_VERSIONES_GROQ)
    return req


def _cap_tokens(req: LLMRequest, provider_name: str) -> LLMRequest:
    """Tope de salida configurable por proveedor (Groq free tier)."""
    limite = {
        "groq": config.GROQ_MAX_OUTPUT_TOKENS,
    }.get(provider_name)
    if limite is not None and req.max_output_tokens > limite:
        return replace(req, max_output_tokens=limite)
    return req


# ---------------------------------------------------------------------------
# Token bucket por proveedor: gasto de tokens en la ventana de 60 s
# ---------------------------------------------------------------------------
_TOKEN_WINDOW_S = 60.0
_TOKEN_BUCKET: dict[str, list[tuple[float, int]]] = {}

# Request bucket por proveedor: timestamps de cada llamada en los últimos 60 s
_REQUEST_BUCKET: dict[str, list[float]] = {}


def _estimar_tokens(req: LLMRequest) -> int:
    entrada = len((req.system or "") + (req.prompt or "")) // 4
    return entrada + max(req.max_output_tokens, 0)


def _tokens_en_ventana(provider_name: str) -> int:
    ahora = time.monotonic()
    with _STATE_LOCK:
        entradas = _TOKEN_BUCKET.setdefault(provider_name, [])
        entradas[:] = [e for e in entradas if ahora - e[0] < _TOKEN_WINDOW_S]
        return sum(e[1] for e in entradas)


def _requests_en_ventana(provider_name: str) -> int:
    ahora = time.monotonic()
    with _STATE_LOCK:
        ts = _REQUEST_BUCKET.setdefault(provider_name, [])
        ts[:] = [t for t in ts if ahora - t < _TOKEN_WINDOW_S]
        return len(ts)


def _registrar_tokens(provider_name: str, tokens: int) -> None:
    if tokens > 0:
        with _STATE_LOCK:
            _TOKEN_BUCKET.setdefault(provider_name, []).append((time.monotonic(), tokens))


def _registrar_request(provider_name: str) -> None:
    with _STATE_LOCK:
        _REQUEST_BUCKET.setdefault(provider_name, []).append(time.monotonic())


def _respetar_presupuesto(provider_name: str, req: LLMRequest, remaining_s: float) -> tuple[bool, str]:
    """Deja pasar la llamada si cabe en los topes de tokens/min y requests/min.

    Si no cabe pero la ventana avanza en un margen corto, espera hasta 2s;
    si ni con eso alcanza o no hay tiempo, devuelve False para saltar al
    siguiente proveedor en lugar de estrellarse contra un 429 seguro.
    """
    limites = config.RATE_LIMITS.get(provider_name) or {}
    tpm = int(limites.get("tokens_per_min", 0))
    rpm = int(limites.get("requests_per_min", 0))
    estimado = _estimar_tokens(req)

    # Intentar hasta 2 veces con espera corta (max 2s total)
    for i in range(2):
        tokens_ok = (tpm <= 0) or (_tokens_en_ventana(provider_name) + estimado <= tpm)
        reqs_ok   = (rpm <= 0) or (_requests_en_ventana(provider_name) < rpm)
        if tokens_ok and reqs_ok:
            return True, ""
        # Solo esperar si hay tiempo restante y no es el último intento
        if i == 0 and remaining_s > 2.0:
            time.sleep(1.0)
        else:
            break

    usado_t = _tokens_en_ventana(provider_name)
    usado_r = _requests_en_ventana(provider_name)
    if tpm > 0 and usado_t + estimado > tpm:
        return (
            False,
            f"{provider_name}: presupuesto de tokens/min excedido "
            f"(usado {usado_t} + estimado {estimado} > {tpm}).",
        )
    return (
        False,
        f"{provider_name}: presupuesto de requests/min excedido "
        f"(usado {usado_r} >= {rpm} req/min).",
    )


# ---------------------------------------------------------------------------
# Función principal
# ---------------------------------------------------------------------------

def _empty_resp(provider_name: str) -> LLMResponse:
    return LLMResponse(
        text="", parsed_json=None, provider=provider_name,
        model="", tokens_in=0, tokens_out=0, latency_ms=0,
    )


def call(
    step_name: str,
    request: LLMRequest,
    ficha: dict[str, Any] | None = None,
    version: dict[str, Any] | None = None,
    force_provider: str | None = None,
    duracion_objetivo_s: int | None = None,
    num_escenas_esperado: int | None = None,
    max_palabras_dialogo: int | None = None,
    modo: str | None = None,
    planos_originales: list | None = None,
    proyecto_id: str | None = None,
    session_id: str | None = None,
) -> LLMResponse:
    """
    Recorre la cadena de fallback del paso hasta obtener una respuesta válida.

    Args:
        step_name:      Nombre del paso ("historia", "desglose", "personajes", "titulos").
        request:        Petición normalizada con system prompt y usuario.
        ficha:          Ficha maestra del video (para la validación).
        version:        Versión elegida (para la validación del desglose).
        force_provider: Si se especifica, solo usa ese proveedor (útil para benchmarks).
        proyecto_id:    ID del proyecto (para métricas).
        session_id:     ID de sesión Streamlit (para métricas).

    Returns:
        LLMResponse con provider, model, tokens y degraded.

    Raises:
        AllProvidersFailedError si toda la cadena falla.
    """
    chain_names = (
        [force_provider]
        if force_provider
        else config.CHAINS.get(step_name, ["gemini", "groq"])
    )
    # `request` es inmutable desde aquí: cada proveedor parte del mismo base.
    base_request = request
    all_reasons: list[str] = []
    t_inicio = time.monotonic()

    for provider_name in chain_names:
        elapsed = time.monotonic() - t_inicio
        remaining = config.PASO_PRESUPUESTO_S - elapsed
        if remaining <= 0:
            all_reasons.append(
                f"presupuesto de {config.PASO_PRESUPUESTO_S}s por paso agotado."
            )
            break
        # Saltar el proveedor si el tiempo restante es menor que el margen mínimo.
        # Usamos min() para permitir proveedores más rápidos cuando el presupuesto baja.
        provider_timeout = config.PROVIDER_TIMEOUT_S.get(provider_name, 45)
        min_required = min(provider_timeout, config.PROVIDER_MIN_BUDGET_S)
        if remaining < min_required:
            all_reasons.append(
                f"{provider_name}: tiempo restante ({remaining:.0f}s) insuficiente "
                f"(mínimo {min_required:.0f}s)."
            )
            continue
        provider = _PROVIDERS.get(provider_name)
        if provider is None:
            all_reasons.append(f"{provider_name}: proveedor desconocido.")
            continue
        if not provider.is_available():
            all_reasons.append(f"{provider_name}: sin API key configurada.")
            continue
        if _breaker_is_open(provider_name):
            all_reasons.append(f"{provider_name}: circuit breaker abierto.")
            continue
        # Request ajustado para este proveedor (tokens, schema) -- no muta base_request
        provider_request = _adapt_schema_for_provider(
            _cap_tokens(base_request, provider_name), provider_name
        )

        validation_errors_prev: list[str] = []
        for attempt in range(1, config.MAX_RETRIES_PER_PROVIDER + 1):
            logger.info(f"🔄 {provider_name} intento {attempt}/{config.MAX_RETRIES_PER_PROVIDER} para step={step_name}")
            remaining = config.PASO_PRESUPUESTO_S - (time.monotonic() - t_inicio)
            if remaining <= 0:
                all_reasons.append(
                    f"presupuesto de {config.PASO_PRESUPUESTO_S}s por paso agotado."
                )
                break
            # Verificar que el intento cabe en el tiempo restante
            if remaining < provider_timeout:
                all_reasons.append(
                    f"{provider_name}: tiempo restante ({remaining:.0f}s) insuficiente "
                    f"para intento {attempt} (timeout {provider_timeout}s)."
                )
                break

            cabe, motivo = _respetar_presupuesto(provider_name, provider_request, remaining)
            if not cabe:
                all_reasons.append(motivo)
                telemetry.record(_empty_resp(provider_name), step_name, fallback_reason=motivo)
                break

            # active_request puede incluir hint de errores del intento anterior
            active_request = provider_request if attempt == 1 else _with_hint(
                provider_request, validation_errors_prev
            )
            validation_errors_prev = []

            _registrar_request(provider_name)

            try:
                t_call = time.monotonic()
                resp = provider.generate(active_request)
                resp.attempts = attempt
                # Registrar tokens reales después de la llamada exitosa
                tokens_reales = resp.tokens_in + resp.tokens_out
                _registrar_tokens(provider_name, tokens_reales)
                
                # === CAPTURA DE MÉTRICAS (FASE 8) ===
                registrar_metrica(
                    step_name=step_name,
                    provider=provider_name,
                    response=resp,
                    success=True,
                    proyecto_id=proyecto_id,
                    session_id=session_id
                )

                # Validación en código (sin LLM)
                _validar_kwargs: dict[str, Any] = dict(
                    duracion_objetivo_s=duracion_objetivo_s,
                )
                if num_escenas_esperado is not None:
                    _validar_kwargs["num_escenas_esperado"] = num_escenas_esperado
                if max_palabras_dialogo is not None:
                    _validar_kwargs["max_palabras_dialogo"] = max_palabras_dialogo
                if modo is not None:
                    _validar_kwargs["modo"] = modo
                if planos_originales is not None:
                    _validar_kwargs["planos_originales"] = planos_originales
                ok, validation_errors_prev = validar(
                    step_name, resp.parsed_json, ficha=ficha, version=version,
                    **_validar_kwargs,
                )
                if not ok:
                    if attempt < config.MAX_RETRIES_PER_PROVIDER:
                        telemetry.record(resp, step_name, validation_errors=validation_errors_prev,
                                         validated=False)
                        continue  # reintenta con hint en la siguiente vuelta
                    all_reasons.append(
                        f"{provider_name}: validación falló tras {attempt} intento(s): "
                        + "; ".join(validation_errors_prev)
                    )
                    telemetry.record(resp, step_name, validation_errors=validation_errors_prev,
                                     validated=False, fallback_reason="validación fallida")
                    break  # pasa al siguiente proveedor

                # Éxito
                resp.degraded = provider_name == "ollama"
                if all_reasons:
                    resp.fallback_reason = "Fallaron: " + "; ".join(all_reasons)
                telemetry.record(resp, step_name, validated=True)
                return resp

            except AuthError as exc:
                _open_breaker(provider_name)
                all_reasons.append(f"{provider_name}: error de autenticación ({exc}).")
                telemetry.record(_empty_resp(provider_name), step_name,
                                 fallback_reason=f"AuthError: {exc}")
                # === CAPTURA DE ERROR (FASE 8) ===
                registrar_metrica(
                    step_name=step_name,
                    provider=provider_name,
                    response=None,
                    success=False,
                    error_type="AuthError",
                    proyecto_id=proyecto_id,
                    session_id=session_id
                )
                break

            except QuotaExhaustedError as exc:
                _open_breaker(provider_name)
                all_reasons.append(f"{provider_name}: cuota diaria agotada ({exc}).")
                telemetry.record(_empty_resp(provider_name), step_name,
                                 fallback_reason=f"QuotaExhaustedError: {exc}")
                # === CAPTURA DE ERROR (FASE 8) ===
                registrar_metrica(
                    step_name=step_name,
                    provider=provider_name,
                    response=None,
                    success=False,
                    error_type="QuotaExhaustedError",
                    proyecto_id=proyecto_id,
                    session_id=session_id
                )
                break

            except RateLimitError as exc:
                # === CAPTURA DE ERROR (FASE 8) ===
                registrar_metrica(
                    step_name=step_name,
                    provider=provider_name,
                    response=None,
                    success=False,
                    error_type="RateLimitError",
                    proyecto_id=proyecto_id,
                    session_id=session_id
                )
                # Si la ventana de espera es mayor al umbral, no reintentar: ir al siguiente
                if exc.retry_after_s > _MAX_RETRY_WAIT_S:
                    all_reasons.append(f"{provider_name}: rate limit (retry_after={exc.retry_after_s:.0f}s, muy largo).")
                    telemetry.record(_empty_resp(provider_name), step_name,
                                     fallback_reason=f"RateLimitError retry_after={exc.retry_after_s:.0f}s")
                    break
                if attempt < config.MAX_RETRIES_PER_PROVIDER:
                    time.sleep(min(exc.retry_after_s * attempt, _MAX_RETRY_WAIT_S))
                    continue
                all_reasons.append(f"{provider_name}: rate limit persistente ({exc}).")
                telemetry.record(_empty_resp(provider_name), step_name,
                                 fallback_reason=f"RateLimitError persistente: {exc}")
                break

            except InvalidOutputError as exc:
                # === CAPTURA DE ERROR (FASE 8) ===
                registrar_metrica(
                    step_name=step_name,
                    provider=provider_name,
                    response=None,
                    success=False,
                    error_type="InvalidOutputError",
                    proyecto_id=proyecto_id,
                    session_id=session_id
                )
                # La salida no es JSON o no pasó validación interna del proveedor
                if exc.retryable and attempt < config.MAX_RETRIES_PER_PROVIDER:
                    validation_errors_prev = list(exc.errors) or ["La respuesta no es un objeto JSON válido."]
                    continue
                all_reasons.append(f"{provider_name}: salida inválida tras {attempt} intento(s) ({exc}).")
                telemetry.record(_empty_resp(provider_name), step_name,
                                 fallback_reason=f"InvalidOutputError: {exc}")
                break

            except (TimeoutError, ServerError) as exc:
                # === CAPTURA DE ERROR (FASE 8) ===
                registrar_metrica(
                    step_name=step_name,
                    provider=provider_name,
                    response=None,
                    success=False,
                    error_type=type(exc).__name__,
                    proyecto_id=proyecto_id,
                    session_id=session_id
                )
                if attempt < config.MAX_RETRIES_PER_PROVIDER:
                    time.sleep(1.5 * attempt)
                    continue
                all_reasons.append(f"{provider_name}: {type(exc).__name__} ({exc}).")
                telemetry.record(_empty_resp(provider_name), step_name,
                                 fallback_reason=f"{type(exc).__name__}: {exc}")
                break

            except Exception as exc:  # red de seguridad: no dejar escapar errores inesperados
                # === CAPTURA DE ERROR (FASE 8) ===
                registrar_metrica(
                    step_name=step_name,
                    provider=provider_name,
                    response=None,
                    success=False,
                    error_type=f"UnexpectedError_{type(exc).__name__}",
                    proyecto_id=proyecto_id,
                    session_id=session_id
                )
                all_reasons.append(f"{provider_name}: error inesperado {type(exc).__name__} ({exc}).")
                telemetry.record(
                    _empty_resp(provider_name),
                    step_name,
                    validation_errors=[f"{type(exc).__name__}: {exc}"],
                    fallback_reason="excepcion inesperada",
                )
                break

    raise AllProvidersFailedError(step_name, all_reasons)


def _with_hint(req: LLMRequest, errors: list[str]) -> LLMRequest:
    """Devuelve copia del request con el hint de errores añadido al prompt."""
    if not errors:
        return req
    hint = (
        "\n\nEl intento anterior falló la validación. "
        "Corrige estos problemas:\n- " + "\n- ".join(errors)
    )
    return replace(req, prompt=req.prompt + hint)
