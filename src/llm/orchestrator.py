"""
llm/orchestrator.py -- Cadena de fallback con reintentos y circuit breaker.
Uso:
    from llm.orchestrator import call
    response = call("historia", request, ficha=ficha_dict)
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from llm import config, telemetry
from llm.providers.base import BaseProvider
from llm.providers.gemini import GeminiProvider
from llm.providers.groq import GroqProvider
from llm.providers.ollama import OllamaProvider
from llm.types import (
    AllProvidersFailedError, AuthError, InvalidOutputError,
    LLMRequest, LLMResponse, QuotaExhaustedError, RateLimitError,
    ServerError, TimeoutError,
)
from llm.validators import validar

# ---------------------------------------------------------------------------
# Instancias únicas de cada proveedor
# ---------------------------------------------------------------------------
_PROVIDERS: dict[str, BaseProvider] = {
    "groq":   GroqProvider(),
    "gemini": GeminiProvider(),
    "ollama": OllamaProvider(),
}

# ---------------------------------------------------------------------------
# Circuit breaker: {provider_name: datetime_hasta_que_está_cerrado}
# ---------------------------------------------------------------------------
_BREAKER_OPEN_UNTIL: dict[str, datetime] = {}


def _breaker_is_open(name: str) -> bool:
    until = _BREAKER_OPEN_UNTIL.get(name)
    if until is None:
        return False
    if datetime.now(timezone.utc) >= until:
        del _BREAKER_OPEN_UNTIL[name]
        return False
    return True


def _open_breaker(name: str) -> None:
    from datetime import timedelta
    _BREAKER_OPEN_UNTIL[name] = datetime.now(timezone.utc) + timedelta(
        seconds=config.CIRCUIT_BREAKER_TTL_S
    )


# ---------------------------------------------------------------------------
# Función principal
# ---------------------------------------------------------------------------

def call(
    step_name: str,
    request: LLMRequest,
    ficha: dict[str, Any] | None = None,
    version: dict[str, Any] | None = None,
    force_provider: str | None = None,
) -> LLMResponse:
    """
    Recorre la cadena de fallback del paso hasta obtener una respuesta válida.

    Args:
        step_name:      Nombre del paso ("historia", "desglose", "personajes", "titulos").
        request:        Petición normalizada con system prompt y usuario.
        ficha:          Ficha maestra del video (para la validación).
        version:        Versión elegida (para la validación del desglose).
        force_provider: Si se especifica, solo usa ese proveedor (útil para benchmarks).

    Returns:
        LLMResponse con provider, model, tokens y degraded.

    Raises:
        AllProvidersFailedError si toda la cadena falla.
    """
    chain_names = (
        [force_provider]
        if force_provider
        else config.CHAINS.get(step_name, ["groq", "gemini", "ollama"])
    )
    all_reasons: list[str] = []

    for provider_name in chain_names:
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

        # --- Intentos por proveedor ---
        # Groq free tier: max 1000 output tokens/min -- ajustar si el request viene de otro proveedor
        active_request = request
        if provider_name == "groq" and request.max_output_tokens > 950:
            active_request = LLMRequest(
                system=request.system,
                prompt=request.prompt,
                step_name=request.step_name,
                json_schema=request.json_schema,
                temperature=request.temperature,
                max_output_tokens=950,
            )
        for attempt in range(1, config.MAX_RETRIES_PER_PROVIDER + 1):
            validation_errors: list[str] = []
            fallback_reason: str | None = None
            try:
                resp = provider.generate(active_request)
                resp.attempts = attempt

                # Validación en código (sin LLM)
                ok, validation_errors = validar(
                    step_name, resp.parsed_json, ficha=ficha, version=version
                )
                if not ok:
                    if attempt < config.MAX_RETRIES_PER_PROVIDER:
                        # Reinyecta los errores en el prompt para el reintento
                        error_hint = (
                            "\n\nEl intento anterior falló la validación. "
                            "Corrige estos problemas:\n- " + "\n- ".join(validation_errors)
                        )
                        request = LLMRequest(
                            system=request.system,
                            prompt=request.prompt + error_hint,
                            step_name=request.step_name,
                            json_schema=request.json_schema,
                            temperature=request.temperature,
                            max_output_tokens=request.max_output_tokens,
                        )
                        # Actualizar active_request con el hint, respetando el límite de Groq
                        active_request = LLMRequest(
                            system=request.system,
                            prompt=request.prompt + error_hint,
                            step_name=request.step_name,
                            json_schema=request.json_schema,
                            temperature=request.temperature,
                            max_output_tokens=min(request.max_output_tokens, 950) if provider_name == "groq" else request.max_output_tokens,
                        )
                        telemetry.record(resp, step_name, validation_errors=validation_errors)
                        continue  # reintenta con el mismo proveedor
                    # Agotados los intentos de este proveedor
                    all_reasons.append(
                        f"{provider_name}: validación falló tras {attempt} intento(s): "
                        + "; ".join(validation_errors)
                    )
                    telemetry.record(resp, step_name, validation_errors=validation_errors,
                                     fallback_reason="validación fallida")
                    break  # pasa al siguiente proveedor

                # Éxito
                if provider_name == "ollama" or attempt > 1:
                    resp.degraded = provider_name == "ollama"
                    resp.fallback_reason = (
                        f"Falló(n): {'; '.join(all_reasons)}" if all_reasons else None
                    )
                telemetry.record(resp, step_name)
                return resp

            except AuthError as exc:
                _open_breaker(provider_name)
                all_reasons.append(f"{provider_name}: error de autenticación ({exc}).")
                break  # no reintentar con key inválida

            except QuotaExhaustedError as exc:
                _open_breaker(provider_name)
                all_reasons.append(f"{provider_name}: cuota diaria agotada ({exc}).")
                break

            except RateLimitError as exc:
                if attempt < config.MAX_RETRIES_PER_PROVIDER:
                    wait = min(exc.retry_after_s * attempt, 8.0)
                    time.sleep(wait)
                    continue
                all_reasons.append(f"{provider_name}: rate limit persistente ({exc}).")
                break

            except (TimeoutError, ServerError) as exc:
                if attempt < config.MAX_RETRIES_PER_PROVIDER:
                    time.sleep(1.5 * attempt)
                    continue
                all_reasons.append(f"{provider_name}: {type(exc).__name__} ({exc}).")
                break

    raise AllProvidersFailedError(step_name, all_reasons)
