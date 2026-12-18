"""
llm/providers/cohere.py -- Proveedor Cohere v2 (juez de coherencia y respaldo).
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

_COHERE_URL = "https://api.cohere.com/v2/chat"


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
            f"Cohere devolvió texto no JSON: {exc}",
            errors=[f"JSON decode error: {exc}"],
        ) from exc
    if not isinstance(result, dict):
        raise InvalidOutputError(
            "Cohere devolvió JSON pero no es un objeto.",
            errors=["La respuesta no es un objeto JSON."],
        )
    return result


class CohereProvider(BaseProvider):
    name = "cohere"

    def __init__(self) -> None:
        self._client: httpx.Client | None = None

    def is_available(self) -> bool:
        return bool(config.COHERE_API_KEY and len(config.COHERE_API_KEY.strip()) >= 10)

    def _client_instance(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=config.TIMEOUT_COHERE_S)
        return self._client

    def generate(self, request: LLMRequest) -> LLMResponse:
        t0 = time.monotonic()
        model_name = request.model_override or config.COHERE_MODEL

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
            schema_hint = _build_schema_hint(request.json_schema)
            if schema_hint:
                payload["messages"][1]["content"] = f"{request.prompt}\n\n{schema_hint}"

        headers = {
            "Authorization": f"Bearer {config.COHERE_API_KEY.strip()}",
            "Content-Type": "application/json",
        }

        try:
            resp = self._client_instance().post(_COHERE_URL, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise TimeoutError(str(exc)) from exc
        except httpx.HTTPError as exc:
            raise ServerError(str(exc)) from exc

        status = resp.status_code
        if status in (401, 403):
            raise AuthError(f"Cohere HTTP {status}: {resp.text[:200]}")
        if status == 429:
            retry_after = float(resp.headers.get("retry-after", 2) or 2)
            body = resp.text.lower()
            if "monthly" in body or "quota" in body or "trial" in body:
                raise QuotaExhaustedError(f"Cohere HTTP 429: {resp.text[:200]}")
            raise RateLimitError(f"Cohere HTTP 429: {resp.text[:200]}", retry_after_s=retry_after)
        if status >= 500:
            raise ServerError(f"Cohere HTTP {status}: {resp.text[:200]}")
        if status >= 400:
            raise InvalidOutputError(
                f"Cohere HTTP {status}: {resp.text[:200]}",
                errors=[f"HTTP {status}: {resp.text[:200]}"],
                retryable=False,
            )

        data = resp.json()
        latency_ms = int((time.monotonic() - t0) * 1000)
        parts = ((data.get("message") or {}).get("content") or [])
        content = "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict))
        tokens_usage = ((data.get("usage") or {}).get("tokens") or {})

        parsed: Any = None
        if request.json_schema is not None:
            parsed = _parse_json(content)

        return LLMResponse(
            text=content,
            parsed_json=parsed,
            provider="cohere",
            model=model_name,
            tokens_in=int(tokens_usage.get("input_tokens") or 0),
            tokens_out=int(tokens_usage.get("output_tokens") or 0),
            latency_ms=latency_ms,
        )
