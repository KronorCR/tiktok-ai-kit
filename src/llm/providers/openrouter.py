"""
llm/providers/openrouter.py -- Proveedor OpenRouter (modelos :free y respaldo OpenAI-compatible).
"""
from __future__ import annotations

import json
import time
from typing import Any

import httpx

from src.llm import config
from src.llm.providers.base import BaseProvider
from src.llm.types import (
    AuthError,
    InvalidOutputError,
    LLMRequest,
    LLMResponse,
    QuotaExhaustedError,
    RateLimitError,
    ServerError,
    TimeoutError,
)

_OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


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
            f"OpenRouter devolvió texto no JSON: {exc}",
            errors=[f"JSON decode error: {exc}"],
        ) from exc
    if not isinstance(result, dict):
        raise InvalidOutputError(
            "OpenRouter devolvió JSON pero no es un objeto.",
            errors=["La respuesta no es un objeto JSON."],
        )
    return result


class OpenRouterProvider(BaseProvider):
    name = "openrouter"

    def __init__(self) -> None:
        self._client: httpx.Client | None = None

    def is_available(self) -> bool:
        return bool(config.OPENROUTER_API_KEY and len(config.OPENROUTER_API_KEY.strip()) >= 10)

    def _client_instance(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=config.TIMEOUT_OPENROUTER_S)
        return self._client

    def generate(self, request: LLMRequest) -> LLMResponse:
        t0 = time.monotonic()
        model_name = request.model_override or config.OPENROUTER_MODEL

        payload: dict[str, Any] = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": request.system},
                {"role": "user", "content": request.prompt},
            ],
            "temperature": request.temperature,
            "max_tokens": request.max_output_tokens,
        }
        if request.json_schema is not None:
            payload["response_format"] = {"type": "json_object"}
            # Inyectar schema compacto en el prompt para que el modelo sepa qué claves devolver
            schema_hint = _build_schema_hint(request.json_schema)
            if schema_hint:
                # Agregar al final del user prompt
                payload["messages"][1]["content"] = f"{request.prompt}\n\n{schema_hint}"

        headers = {
            "Authorization": f"Bearer {config.OPENROUTER_API_KEY.strip()}",
            "Content-Type": "application/json",
            "X-Title": "TikTok AI Kit",
        }

        try:
            resp = self._client_instance().post(_OPENROUTER_URL, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise TimeoutError(str(exc)) from exc
        except httpx.HTTPError as exc:
            raise ServerError(str(exc)) from exc

        status = resp.status_code
        if status in (401, 403):
            raise AuthError(f"OpenRouter HTTP {status}: {resp.text[:200]}")
        if status == 429:
            retry_after = float(resp.headers.get("retry-after", 2) or 2)
            body = resp.text.lower()
            if "daily" in body or "quota" in body or "credits" in body:
                raise QuotaExhaustedError(f"OpenRouter HTTP 429: {resp.text[:200]}")
            raise RateLimitError(f"OpenRouter HTTP 429: {resp.text[:200]}", retry_after_s=retry_after)
        if status >= 500:
            raise ServerError(f"OpenRouter HTTP {status}: {resp.text[:200]}")
        if status >= 400:
            raise InvalidOutputError(
                f"OpenRouter HTTP {status}: {resp.text[:200]}",
                errors=[f"HTTP {status}: {resp.text[:200]}"],
                retryable=False,
            )

        data = resp.json()
        latency_ms = int((time.monotonic() - t0) * 1000)
        choices = data.get("choices") or []
        content = ((choices[0].get("message") or {}).get("content") or "") if choices else ""
        usage = data.get("usage") or {}

        parsed: Any = None
        if request.json_schema is not None:
            parsed = _parse_json(content)

        return LLMResponse(
            text=content,
            parsed_json=parsed,
            provider="openrouter",
            model=str(data.get("model") or model_name),
            tokens_in=int(usage.get("prompt_tokens") or 0),
            tokens_out=int(usage.get("completion_tokens") or 0),
            latency_ms=latency_ms,
        )
