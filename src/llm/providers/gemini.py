"""
llm/providers/gemini.py -- Proveedor Gemini Flash 2.0 (google-genai SDK).
"""
from __future__ import annotations

import json
import time
from typing import Any

from google import genai
from google.genai import types as genai_types

from llm import config
from llm.providers.base import BaseProvider
from llm.types import (
    LLMRequest, LLMResponse,
    AuthError, QuotaExhaustedError, RateLimitError,
    ServerError, TimeoutError,
)


class GeminiProvider(BaseProvider):
    name = "gemini"

    def __init__(self) -> None:
        self._client: genai.Client | None = None

    def is_available(self) -> bool:
        # Acepta keys AIza (clásicas) y AQ. (nuevo formato Google AI Studio 2026+)
        key = config.GEMINI_API_KEY
        return bool(key and (key.startswith("AIza") or key.startswith("AQ.")))

    def _client_instance(self) -> genai.Client:
        if self._client is None:
            self._client = genai.Client(api_key=config.GEMINI_API_KEY)
        return self._client

    def generate(self, request: LLMRequest) -> LLMResponse:
        t0 = time.monotonic()

        gen_config_kwargs: dict[str, Any] = {
            "temperature":     request.temperature,
            "max_output_tokens": request.max_output_tokens,
        }
        if request.json_schema is not None:
            gen_config_kwargs["response_mime_type"] = "application/json"
            # Gemini acepta el schema directamente
            gen_config_kwargs["response_schema"] = request.json_schema

        gen_config = genai_types.GenerateContentConfig(
            system_instruction=request.system,
            **gen_config_kwargs,
        )

        try:
            resp = self._client_instance().models.generate_content(
                model=config.GEMINI_MODEL,
                contents=request.prompt,
                config=gen_config,
            )
        except Exception as exc:  # noqa: BLE001
            msg = str(exc).lower()
            self._raise_typed(exc, msg)

        latency_ms = int((time.monotonic() - t0) * 1000)
        content = resp.text or ""
        usage = resp.usage_metadata

        parsed: Any = None
        if request.json_schema is not None:
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError:
                parsed = None

        return LLMResponse(
            text=content,
            parsed_json=parsed,
            provider="gemini",
            model=config.GEMINI_MODEL,
            tokens_in=usage.prompt_token_count if usage else 0,
            tokens_out=usage.candidates_token_count if usage else 0,
            latency_ms=latency_ms,
        )

    @staticmethod
    def _raise_typed(exc: Exception, msg: str) -> None:
        if "api key" in msg or "401" in msg or "unauthenticated" in msg:
            raise AuthError(str(exc)) from exc
        if "quota" in msg or "429" in msg or "resource_exhausted" in msg:
            if "daily" in msg or "per day" in msg:
                raise QuotaExhaustedError(str(exc)) from exc
            raise RateLimitError(str(exc)) from exc
        if "timeout" in msg or "deadline" in msg:
            raise TimeoutError(str(exc)) from exc
        if "500" in msg or "503" in msg or "unavailable" in msg:
            raise ServerError(str(exc)) from exc
        raise ServerError(str(exc)) from exc
