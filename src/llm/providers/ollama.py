"""
llm/providers/ollama.py -- Proveedor Ollama local (último eslabón, degraded=True).
"""
from __future__ import annotations

import json
import threading
import time
from typing import Any

try:
    import ollama as ollama_sdk
except ImportError:
    ollama_sdk = None  # type: ignore[assignment]

from src.llm import config
from src.llm.providers.base import BaseProvider
from src.llm.types import (
    LLMRequest, LLMResponse,
    InvalidOutputError, ServerError, TimeoutError,
)


def _compact_context(prompt: str, max_chars: int = 3000) -> str:
    """Recorta el prompt preservando inicio (instrucciones) y fin (schema)."""
    if len(prompt) <= max_chars:
        return prompt
    half = max_chars // 2
    return prompt[:half] + "\n...[contexto resumido para modelo local]...\n" + prompt[-half:]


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
            f"Ollama devolvió texto no JSON: {exc}",
            errors=[f"JSON decode error: {exc}"],
        ) from exc
    if not isinstance(result, dict):
        raise InvalidOutputError(
            "Ollama devolvió JSON pero no es un objeto.",
            errors=["La respuesta no es un objeto JSON."],
        )
    return result


class OllamaProvider(BaseProvider):
    name = "ollama"

    def is_available(self) -> bool:
        """Devuelve True solo si Ollama responde al ping. Falla rápido (2s)."""
        try:
            import ollama_client as _oc
            return _oc.is_available(timeout_s=2.0)
        except Exception:
            return False

    def generate(self, request: LLMRequest) -> LLMResponse:
        t0 = time.monotonic()

        prompt_local = _compact_context(request.prompt)
        messages = [
            {"role": "system", "content": request.system},
            {"role": "user",   "content": prompt_local},
        ]

        kwargs: dict[str, Any] = {
            "model":    config.OLLAMA_MODEL,
            "messages": messages,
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

        # Cliente con host configurable (respeta OLLAMA_HOST del .env)
        client = ollama_sdk.Client(host=config.OLLAMA_HOST)

        def _run() -> None:
            nonlocal result, error
            try:
                resp = client.chat(**kwargs)
                result["resp"] = resp
            except Exception as exc:  # noqa: BLE001
                error = exc

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        t.join(timeout=config.TIMEOUT_OLLAMA_S)

        if t.is_alive():
            raise TimeoutError(
                f"Ollama superó el tiempo límite de {config.TIMEOUT_OLLAMA_S}s"
            )
        if error is not None:
            raise ServerError(str(error)) from error

        resp = result["resp"]
        latency_ms = int((time.monotonic() - t0) * 1000)
        content = resp.message.content if hasattr(resp, "message") else str(resp)
        usage = resp.usage if hasattr(resp, "usage") else None

        parsed: Any = None
        if request.json_schema is not None:
            parsed = _parse_json(content)   # lanza InvalidOutputError si falla

        return LLMResponse(
            text=content,
            parsed_json=parsed,
            provider="ollama",
            model=config.OLLAMA_MODEL,
            tokens_in=getattr(resp, "prompt_eval_count", None) or 0,
            tokens_out=getattr(resp, "eval_count", None) or 0,
            latency_ms=latency_ms,
        )
