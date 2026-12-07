"""
llm/providers/ollama.py -- Proveedor Ollama local (último eslabón, degraded=True).
Reutiliza _ollama_chat_con_timeout de app_v2 para consistencia.
"""
from __future__ import annotations

import json
import threading
import time
from typing import Any

import ollama as ollama_sdk

from llm import config
from llm.providers.base import BaseProvider
from llm.types import (
    LLMRequest, LLMResponse,
    ServerError, TimeoutError,
)


def _compact_context(prompt: str, max_chars: int = 3000) -> str:
    """Recorta el prompt para que quepa en num_ctx de Ollama sin degradar lo crítico."""
    if len(prompt) <= max_chars:
        return prompt
    # Conserva el inicio (instrucciones) y el final (tesis + schema)
    half = max_chars // 2
    return prompt[:half] + "\n...[contexto resumido para modelo local]...\n" + prompt[-half:]


class OllamaProvider(BaseProvider):
    name = "ollama"

    def is_available(self) -> bool:
        # Ollama siempre está disponible como último recurso local
        return True

    def generate(self, request: LLMRequest) -> LLMResponse:
        t0 = time.monotonic()

        # Recorta el contexto para no superar num_ctx
        prompt_local = _compact_context(request.prompt)

        messages = [
            {"role": "system", "content": request.system},
            {"role": "user",   "content": prompt_local},
        ]

        kwargs: dict[str, Any] = {
            "model":      config.OLLAMA_MODEL,
            "messages":   messages,
            "options": {
                "temperature": request.temperature,
                "num_ctx":     config.OLLAMA_NUM_CTX,
                "num_predict": request.max_output_tokens,
            },
            "keep_alive": config.OLLAMA_KEEP_ALIVE_S,
        }
        if request.json_schema is not None:
            kwargs["format"] = request.json_schema

        result: dict[str, Any] = {}
        error: Exception | None = None

        def _run() -> None:
            nonlocal result, error
            try:
                resp = ollama_sdk.chat(**kwargs)
                result["resp"] = resp
            except Exception as exc:  # noqa: BLE001
                error = exc

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        t.join(timeout=config.TIMEOUT_OLLAMA_S)

        if t.is_alive():
            raise TimeoutError(f"Ollama superó el tiempo límite de {config.TIMEOUT_OLLAMA_S}s")
        if error is not None:
            raise ServerError(str(error)) from error

        latency_ms = int((time.monotonic() - t0) * 1000)
        resp = result["resp"]
        content = (
            resp["message"]["content"]
            if isinstance(resp, dict)
            else resp.message.content
        )
        usage = (
            resp.get("usage") or {}
            if isinstance(resp, dict)
            else getattr(resp, "usage", None) or {}
        )

        parsed: Any = None
        if request.json_schema is not None:
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError:
                parsed = None

        return LLMResponse(
            text=content,
            parsed_json=parsed,
            provider="ollama",
            model=config.OLLAMA_MODEL,
            tokens_in=usage.get("prompt_tokens", 0) if isinstance(usage, dict) else 0,
            tokens_out=usage.get("completion_tokens", 0) if isinstance(usage, dict) else 0,
            latency_ms=latency_ms,
            degraded=True,
            fallback_reason="Ollama local (último recurso)",
        )
