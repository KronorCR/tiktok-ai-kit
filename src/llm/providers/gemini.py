"""
llm/providers/gemini.py -- Proveedor Gemini Flash (google-genai SDK).
"""
from __future__ import annotations

import json
import time
from typing import Any

from google import genai
from google.genai import types as genai_types

from src.llm import config
from src.llm.providers.base import BaseProvider
from src.llm.types import (
    LLMRequest, LLMResponse,
    AuthError, InvalidOutputError, QuotaExhaustedError, RateLimitError,
    ServerError, TimeoutError,
)


def _parse_json(content: str) -> Any:
    """Limpia fences markdown y parsea JSON; lanza InvalidOutputError si falla."""
    text = content.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        inner = lines[1:] if lines[0].startswith("```") else lines
        if inner and inner[-1].strip() == "```":
            inner = inner[:-1]
        text = "\n".join(inner).strip()
    try:
        result = json.loads(text)
    except json.JSONDecodeError as exc:
        raise InvalidOutputError(
            f"Gemini devolvió texto no JSON: {exc}",
            errors=[f"JSON decode error: {exc}"],
        ) from exc
    if not isinstance(result, dict):
        raise InvalidOutputError(
            "Gemini devolvió JSON pero no es un objeto.",
            errors=["La respuesta no es un objeto JSON."],
        )
    return result


def _truncado_por_max_tokens(resp: Any) -> bool:
    """True si la respuesta terminó por MAX_TOKENS (salida cortada)."""
    try:
        for candidato in getattr(resp, "candidates", None) or []:
            razon = getattr(candidato, "finish_reason", None)
            if razon is None:
                continue
            return str(razon).upper().endswith("MAX_TOKENS")
    except Exception:  # noqa: BLE001 - formas distintas del SDK
        return False
    return False


class GeminiProvider(BaseProvider):
    name = "gemini"
    def __init__(self) -> None:
        self._client: genai.Client | None = None
        self._last_key: str = ""

    def is_available(self) -> bool:
        # No exigimos prefijos (AIza/AQ.): Google puede rotar formatos de clave.
        # Solo que exista y tenga cuerpo suficiente para ser una clave real.
        return bool(config.GEMINI_API_KEY and len(config.GEMINI_API_KEY.strip()) >= 10)

    def _client_instance(self) -> genai.Client:
        current_key = config.GEMINI_API_KEY or ""
        if self._client is None or self._last_key != current_key:
            self._client = genai.Client(
                api_key=current_key,
                http_options=genai_types.HttpOptions(
                    timeout=config.TIMEOUT_GEMINI_S * 1000,  # ms
                ),
            )
            self._last_key = current_key
        return self._client

    def generate(self, request: LLMRequest) -> LLMResponse:
        t0 = time.monotonic()

        gen_config_kwargs: dict[str, Any] = {
            "temperature":       request.temperature,
            "max_output_tokens": request.max_output_tokens,
        }
        if request.json_schema is not None:
            gen_config_kwargs["response_mime_type"] = "application/json"
            gen_config_kwargs["response_schema"]    = request.json_schema

        model_name = request.model_override or config.GEMINI_MODEL_BY_STEP.get(
            request.step_name, config.GEMINI_MODEL
        )
        resp: Any = None
        # Doble intento: si Gemini corta por MAX_TOKENS, reintentamos con el
        # doble de techo una sola vez antes de dar la salida por inválida.
        # Solo si hay presupuesto restante suficiente (evita 8 llamadas en cadena).
        factors = (1, 2) if config.PASO_PRESUPUESTO_S >= 90 else (1,)
        for factor in factors:
            gen_config = genai_types.GenerateContentConfig(
                system_instruction=request.system,
                **{**gen_config_kwargs, "max_output_tokens": request.max_output_tokens * factor},
            )
            try:
                resp = self._client_instance().models.generate_content(
                    model=model_name,
                    contents=request.prompt,
                    config=gen_config,
                )
            except Exception as exc:  # noqa: BLE001
                msg = str(exc).lower()
                try:
                    self._raise_typed(exc, msg)
                except ServerError:
                    fallback_model = getattr(config, "GEMINI_MODEL_FALLBACK", "")
                    if fallback_model and fallback_model != model_name:
                        model_name = fallback_model
                        try:
                            resp = self._client_instance().models.generate_content(
                                model=model_name,
                                contents=request.prompt,
                                config=gen_config,
                            )
                        except Exception as exc2:  # noqa: BLE001
                            self._raise_typed(exc2, str(exc2).lower())
                    else:
                        raise
            if not _truncado_por_max_tokens(resp):
                break

        if resp is not None and _truncado_por_max_tokens(resp):
            raise InvalidOutputError(
                "Gemini cortó la salida por MAX_TOKENS incluso con techo duplicado.",
                errors=["Salida truncada por MAX_TOKENS: JSON incompleto."],
                retryable=True,
            )

        latency_ms = int((time.monotonic() - t0) * 1000)
        content = resp.text or ""
        usage = resp.usage_metadata

        parsed: Any = None
        if request.json_schema is not None:
            parsed = _parse_json(content)   # lanza InvalidOutputError si falla

        return LLMResponse(
            text=content,
            parsed_json=parsed,
            provider="gemini",
            model=model_name,
            tokens_in=usage.prompt_token_count if usage else 0,
            tokens_out=usage.candidates_token_count if usage else 0,
            latency_ms=latency_ms,
        )

    @staticmethod
    def _raise_typed(exc: Exception, msg: str) -> None:
        # Código de estado primero (campo code del SDK / respuesta), texto después.
        status: int | None = None
        for atributo in ("code", "status_code"):
            crudo = getattr(exc, atributo, None)
            if isinstance(crudo, int):
                status = crudo
                break
            texto = str(crudo) if crudo is not None else ""
            digitos = "".join(c for c in texto if c.isdigit())
            if digitos[:3].isdigit() and digitos[:3] in ("400", "401", "403", "429", "500", "503"):
                status = int(digitos[:3])
                break
        if status in (401, 403) or "api key" in msg or "unauthenticated" in msg:
            raise AuthError(str(exc)) from exc
        if status == 429 or "quota" in msg or "resource_exhausted" in msg:
            # Cuota diaria agotada: Google incluye "free_tier" o "free tier" en el
            # mensaje (ej: "generate_content_free_tier_requests"), o las cadenas
            # clásicas "daily"/"per day"/"tpd". Se abre el circuit breaker 1h.
            if (
                "free_tier" in msg
                or "free tier" in msg
                or "daily" in msg
                or "per day" in msg
                or "tpd" in msg
            ):
                raise QuotaExhaustedError(str(exc)) from exc
            raise RateLimitError(str(exc)) from exc
        if "timeout" in msg or "deadline" in msg:
            raise TimeoutError(str(exc)) from exc
        if status == 400 or "invalid_argument" in msg:
            raise InvalidOutputError(str(exc), errors=[str(exc)], retryable=False) from exc
        raise ServerError(str(exc)) from exc
