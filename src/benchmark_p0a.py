"""
benchmark_p0a.py -- P0-A: mide el rendimiento de Ollama en esta máquina.

Mide tg (tokens/s de generación) y pp (tokens/s de prefill) con qwen3:4b,
con y sin `format` (JSON schema), y el delta de RAM.

Uso directo:   python src/benchmark_p0a.py
Desde main.py: from benchmark_p0a import run_benchmark
"""

from __future__ import annotations

import json
import sys
import time
import uuid
from collections.abc import Mapping
from pathlib import Path
from statistics import mean
from typing import Any

import httpx
try:
    import ollama
except ImportError:
    ollama = None  # type: ignore[assignment]
import psutil

import config as cfg

# ---------------------------------------------------------------------------
# Parámetros propios del benchmark.
# config.py aún no los define; se leen de ahí si existen (getattr) y si no se
# usan estos valores por defecto. Recomendado: moverlos a config.py.
# ---------------------------------------------------------------------------
BENCH_REPS: int = getattr(cfg, "BENCH_REPS", 5)
BENCH_NUM_PREDICT: int = getattr(cfg, "BENCH_NUM_PREDICT", 50)
BENCH_TEMPERATURE: float = getattr(cfg, "BENCH_TEMPERATURE", 0.0)
BENCH_OUTPUT_NAME: str = getattr(cfg, "BENCH_OUTPUT_NAME", "p0a.json")

NS_PER_S = 1e9
BYTES_PER_MB = 1024 * 1024

# Esquema JSON mínimo para la variante con `format`.
JSON_SCHEMA_MINIMO: dict[str, Any] = {
    "type": "object",
    "properties": {"respuesta": {"type": "string"}},
    "required": ["respuesta"],
}

# Prompt stub (~100 tokens). Se antepone un nonce distinto en cada llamada para
# evitar que Ollama reutilice la caché de prompt (eso falsearía `pp`).
_PROMPT_BASE = (
    "Eres un asistente que ayuda a escribir guiones cortos para vídeos "
    "verticales. Tema: cómo organizar una rutina de estudio de treinta minutos "
    "al día para aprender un idioma nuevo. Describe en pocas frases los pasos "
    "principales, empezando por una idea llamativa que capte la atención del "
    "espectador en los primeros segundos, y continúa con ejemplos concretos "
    "que cualquier persona pueda aplicar desde hoy mismo. /no_think"
)


def _build_prompt() -> str:
    return f"[run {uuid.uuid4().hex[:8]}] {_PROMPT_BASE}"


# ---------------------------------------------------------------------------
# Extracción de métricas
# ---------------------------------------------------------------------------

def _get(resp: Any, key: str) -> int:
    """Lee un campo de la respuesta (objeto de ollama o dict). None -> 0."""
    if isinstance(resp, Mapping):
        value = resp.get(key)
    else:
        value = getattr(resp, key, None)
    return int(value) if value is not None else 0


def _rate(count: int, duration_ns: int) -> float:
    """Tokens por segundo a partir de un contador y una duración en ns."""
    if count <= 0 or duration_ns <= 0:
        return 0.0
    return count / (duration_ns / NS_PER_S)


def calc_tg(resp: Any) -> float:
    """tg = eval_count / (eval_duration / 1e9)"""
    return _rate(_get(resp, "eval_count"), _get(resp, "eval_duration"))


def calc_pp(resp: Any) -> float:
    """pp = prompt_eval_count / (prompt_eval_duration / 1e9)"""
    return _rate(_get(resp, "prompt_eval_count"), _get(resp, "prompt_eval_duration"))


def extract_metrics(resp: Any, wall_s: float) -> dict[str, Any]:
    """Métricas crudas (ns, como las devuelve Ollama) + tg/pp calculados."""
    return {
        "prompt_eval_count": _get(resp, "prompt_eval_count"),
        "eval_count": _get(resp, "eval_count"),
        "eval_duration": _get(resp, "eval_duration"),
        "prompt_eval_duration": _get(resp, "prompt_eval_duration"),
        "load_duration": _get(resp, "load_duration"),
        "tg": calc_tg(resp),
        "pp": calc_pp(resp),
        "wall_s": round(wall_s, 3),
    }


# ---------------------------------------------------------------------------
# RAM
# ---------------------------------------------------------------------------

def _rss_mb() -> float:
    """RSS del proceso actual (Python) en MB."""
    return psutil.Process().memory_info().rss / BYTES_PER_MB


def _ollama_rss_mb() -> float:
    """RSS sumado de los procesos de Ollama (donde vive el modelo) en MB."""
    total = 0
    for proc in psutil.process_iter(["name", "memory_info"]):
        try:
            name = (proc.info.get("name") or "").lower()
            mem = proc.info.get("memory_info")
            if "ollama" in name and mem is not None:
                total += mem.rss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return total / BYTES_PER_MB


# ---------------------------------------------------------------------------
# Llamada a Ollama
# ---------------------------------------------------------------------------

def _chat_once(use_format: bool) -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "model": cfg.MODEL_MAIN,
        "messages": [{"role": "user", "content": _build_prompt()}],
        "options": {
            "num_predict": BENCH_NUM_PREDICT,
            "temperature": BENCH_TEMPERATURE,
        },
        "keep_alive": cfg.KEEPALIVE_S,
    }
    if use_format:
        kwargs["format"] = JSON_SCHEMA_MINIMO

    t0 = time.perf_counter()
    resp = ollama.chat(**kwargs)
    wall = time.perf_counter() - t0
    return extract_metrics(resp, wall)


def _safe_mean(values: list[float]) -> float:
    return mean(values) if values else 0.0


# ---------------------------------------------------------------------------
# Benchmark principal
# ---------------------------------------------------------------------------

def run_benchmark(output_path: Path | None = None, reps: int | None = None) -> dict[str, Any]:
    """
    Ejecuta el benchmark y guarda el JSON en `output_path`
    (por defecto DATA_DIR / p0a.json). Devuelve el dict completo.

    Si Ollama no está disponible imprime ERR_OLLAMA_UNREACHABLE y sale con 1.
    """
    out = Path(output_path) if output_path is not None else cfg.DATA_DIR / BENCH_OUTPUT_NAME
    n = reps if reps is not None else BENCH_REPS

    con_format: list[dict[str, Any]] = []
    sin_format: list[dict[str, Any]] = []

    try:
        # Warm-up (no se contabiliza): carga el modelo en memoria.
        _chat_once(use_format=False)

        ram_py_antes = _rss_mb()
        ram_ollama_antes = _ollama_rss_mb()

        # Se intercalan para repartir por igual el efecto térmico.
        for _ in range(n):
            con_format.append(_chat_once(use_format=True))
            sin_format.append(_chat_once(use_format=False))

        ram_py_despues = _rss_mb()
        ram_ollama_despues = _ollama_rss_mb()

    except (ConnectionError, httpx.ConnectError):
        print("ERR_OLLAMA_UNREACHABLE")
        sys.exit(1)
    except ollama.ResponseError as exc:
        if getattr(exc, "status_code", None) == 404:
            print(f"ERR_MODEL_NOT_FOUND: {cfg.MODEL_MAIN} ({exc})")
        else:
            print(f"ERR_OLLAMA_RESPONSE: {exc}")
        sys.exit(1)

    todas = con_format + sin_format
    resumen = {
        "tg_media": _safe_mean([r["tg"] for r in todas]),
        "pp_media": _safe_mean([r["pp"] for r in todas]),
        "ram_delta_mb": ram_py_despues - ram_py_antes,
        # Extras (útiles para decidir el Plan L1):
        "tg_media_con_format": _safe_mean([r["tg"] for r in con_format]),
        "tg_media_sin_format": _safe_mean([r["tg"] for r in sin_format]),
        "pp_media_con_format": _safe_mean([r["pp"] for r in con_format]),
        "pp_media_sin_format": _safe_mean([r["pp"] for r in sin_format]),
        "ram_python_mb": ram_py_despues,
        "ram_ollama_antes_mb": ram_ollama_antes,
        "ram_ollama_despues_mb": ram_ollama_despues,
        "ram_ollama_delta_mb": ram_ollama_despues - ram_ollama_antes,
        "modelo": cfg.MODEL_MAIN,
        "repeticiones": n,
    }

    resultado = {
        "con_format": con_format,
        "sin_format": sin_format,
        "resumen": resumen,
    }

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8")
    return resultado


def main() -> None:
    res = run_benchmark()
    r = res["resumen"]
    print(f"tg_media: {r['tg_media']:.2f} tok/s")
    print(f"pp_media: {r['pp_media']:.2f} tok/s")
    print(f"ram_delta_mb (proceso Python): {r['ram_delta_mb']:.1f}")
    print(f"ram_ollama_delta_mb: {r['ram_ollama_delta_mb']:.1f}")


if __name__ == "__main__":
    main()
