"""
llm/telemetry.py -- Registra cada llamada como JSON Lines en logs/llm_telemetry.jsonl.
Cada línea tiene todo lo necesario para el benchmark y para depurar.
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.llm import config
from src.llm.types import LLMResponse

_lock = threading.Lock()


def record(
    response: LLMResponse,
    step_name: str,
    validation_errors: list[str] | None = None,
    fallback_reason: str | None = None,
    validated: bool | None = None,
) -> None:
    entry: dict[str, Any] = {
        "ts":               datetime.now(timezone.utc).isoformat(),
        "step":             step_name,
        "provider":         response.provider,
        "model":            response.model,
        "tokens_in":        response.tokens_in,
        "tokens_out":       response.tokens_out,
        "latency_ms":       response.latency_ms,
        "attempts":         response.attempts,
        "degraded":         response.degraded,
        "validated":        validated,
        "fallback_reason":  fallback_reason or response.fallback_reason,
        "validation_errors": validation_errors or [],
    }

    path = config.TELEMETRY_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    with _lock:
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def record_imagen(
    step_name: str,
    provider: str,
    model: str,
    latency_ms: int,
    prompt_chars: int = 0,
    bytes_salida: int = 0,
    validated: bool | None = None,
    error: str | None = None,
) -> None:
    """Registra una generación de imagen (sin tokens, con bytes de salida)."""
    entry: dict[str, Any] = {
        "ts":               datetime.now(timezone.utc).isoformat(),
        "step":             step_name,
        "provider":         provider,
        "model":            model,
        "tokens_in":        0,
        "tokens_out":       0,
        "latency_ms":       latency_ms,
        "prompt_chars":     prompt_chars,
        "bytes_salida":     bytes_salida,
        "validated":        validated,
        "error":            error,
    }

    path = config.TELEMETRY_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    with _lock:
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_last(n: int = 20) -> list[dict[str, Any]]:
    """Lee las últimas N entradas del log de telemetría."""
    path = config.TELEMETRY_PATH
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    return [json.loads(line) for line in lines[-n:] if line.strip()]
