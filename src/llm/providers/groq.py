"""
llm/providers/groq.py -- Proveedor Groq.
"""
from __future__ import annotations

import json
import time
from typing import Any

import groq as groq_sdk
from groq import APIStatusError, APITimeoutError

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
    # Quitar ```json ... ``` o ``` ... ```
    if text.startswith("```"):
        lines = text.splitlines()
        # Quitar primera línea (```json o ```) y última (```)
        inner = lines[1:] if lines[0].startswith("```") else lines
        if inner and inner[-1].strip() == "```":
            inner = inner[:-1]
        text = "\n".join(inner).strip()
    try:
        result = json.loads(text)
    except json.JSONDecodeError as exc:
        raise InvalidOutputError(
            f"Groq devolvió texto no JSON: {exc}",
            errors=[f"JSON decode error: {exc}"],
        ) from exc
    if not isinstance(result, dict):
        raise InvalidOutputError(
            "Groq devolvió JSON pero no es un objeto.",
            errors=["La respuesta no es un objeto JSON."],
        )
    return result


def _build_schema_hint(schema: dict[str, Any]) -> str:
    """Construye un hint compacto del schema JSON para modelos que solo soportan json_object."""
    if not isinstance(schema, dict):
        return ""
    props = schema.get("properties", {})
    required = schema.get("required", [])
    if not props:
        return ""
    lines = ["Devuelve JSON con estas claves:"]
    for key in props:
        req_mark = " (required)" if key in required else ""
        type_info = props[key].get("type", "")
        lines.append(f"- {key}{req_mark}: {type_info}")
    return "\n".join(lines)


class GroqProvider(BaseProvider):
    name = "groq"

    def __init__(self) -> None:
        self._client: groq_sdk.Groq | None = None

    def is_available(self) -> bool:
        return bool(config.GROQ_API_KEY)

    def _client_instance(self) -> groq_sdk.Groq:
        if self._client is None:
            self._client = groq_sdk.Groq(api_key=config.GROQ_API_KEY)
        return self._client

    def generate(self, request: LLMRequest) -> LLMResponse:
        t0 = time.monotonic()
        messages = [
            {"role": "system", "content": request.system},
            {"role": "user",   "content": request.prompt},
        ]

        kwargs: dict[str, Any] = {
            "model":       config.GROQ_MODEL,
            "messages":    messages,
            "temperature": request.temperature,
            "max_tokens":  request.max_output_tokens,
            "timeout":     config.TIMEOUT_GROQ_S,
        }
        # gpt-oss razona: esfuerzo bajo para que el JSON no se coma el techo.
        if config.GROQ_REASONING_EFFORT and config.GROQ_MODEL.startswith("openai/gpt-oss"):
            kwargs["reasoning_effort"] = config.GROQ_REASONING_EFFORT
        if request.json_schema is not None:
            if config.GROQ_USAR_JSON_SCHEMA:
                kwargs["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "salida",
                        "schema": request.json_schema,
                        "strict": False,
                    },
                }
            else:
                kwargs["response_format"] = {"type": "json_object"}
                # Inyectar schema hint en el prompt
                schema_hint = _build_schema_hint(request.json_schema)
                if schema_hint:
                    messages[1]["content"] = f"{request.prompt}\n\n{schema_hint}"

        try:
            resp = self._client_instance().chat.completions.create(**kwargs)
        except APITimeoutError as exc:
            raise TimeoutError(str(exc)) from exc
        except APIStatusError as exc:
            status = exc.status_code
            if status in (401, 403):
                raise AuthError(str(exc)) from exc
            if status == 429:
                retry_after = float(
                    exc.response.headers.get("retry-after", 2)
                    if hasattr(exc, "response") and exc.response else 2
                )
                body = str(exc).lower()
                # Solo cuota diaria abre el breaker de 1h; límite por minuto es RateLimitError
                if "quota" in body or "daily" in body or "per day" in body or "tpd" in body:
                    raise QuotaExhaustedError(str(exc)) from exc
                raise RateLimitError(str(exc), retry_after_s=retry_after) from exc
            if status >= 500:
                raise ServerError(str(exc)) from exc
            # 400/404 y otros 4xx: error de cliente, no reintentar
            raise InvalidOutputError(
                f"Groq HTTP {status}: {exc}",
                errors=[f"HTTP {status}: {str(exc)[:200]}"],
                retryable=False,
            ) from exc

        latency_ms = int((time.monotonic() - t0) * 1000)
        content = resp.choices[0].message.content or ""
        usage = resp.usage

        parsed: Any = None
        if request.json_schema is not None:
            parsed = _parse_json(content)   # lanza InvalidOutputError si falla

        return LLMResponse(
            text=content,
            parsed_json=parsed,
            provider="groq",
            model=config.GROQ_MODEL,
            tokens_in=usage.prompt_tokens if usage else 0,
            tokens_out=usage.completion_tokens if usage else 0,
            latency_ms=latency_ms,
        )
