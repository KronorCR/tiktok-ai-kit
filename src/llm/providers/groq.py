"""
llm/providers/groq.py -- Proveedor Groq (llama-3.3-70b-versatile).
"""
from __future__ import annotations

import json
import time
from typing import Any

import groq as groq_sdk
from groq import APIStatusError, APITimeoutError

from llm import config
from llm.providers.base import BaseProvider
from llm.types import (
    LLMRequest, LLMResponse,
    AuthError, QuotaExhaustedError, RateLimitError,
    ServerError, TimeoutError,
)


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
        if request.json_schema is not None:
            # Groq soporta json_object; el schema se incluye en el system prompt
            kwargs["response_format"] = {"type": "json_object"}

        try:
            resp = self._client_instance().chat.completions.create(**kwargs)
        except APITimeoutError as exc:
            raise TimeoutError(str(exc)) from exc
        except APIStatusError as exc:
            status = exc.status_code
            if status == 401:
                raise AuthError(str(exc)) from exc
            if status == 429:
                retry_after = float(
                    exc.response.headers.get("retry-after", 2)
                    if hasattr(exc, "response") and exc.response else 2
                )
                body = str(exc).lower()
                if "quota" in body or "daily" in body or "limit" in body:
                    raise QuotaExhaustedError(str(exc)) from exc
                raise RateLimitError(str(exc), retry_after_s=retry_after) from exc
            if status >= 500:
                raise ServerError(str(exc)) from exc
            raise ServerError(str(exc)) from exc

        latency_ms = int((time.monotonic() - t0) * 1000)
        content = resp.choices[0].message.content or ""
        usage = resp.usage

        parsed: Any = None
        if request.json_schema is not None:
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError:
                parsed = None

        return LLMResponse(
            text=content,
            parsed_json=parsed,
            provider="groq",
            model=config.GROQ_MODEL,
            tokens_in=usage.prompt_tokens if usage else 0,
            tokens_out=usage.completion_tokens if usage else 0,
            latency_ms=latency_ms,
        )
