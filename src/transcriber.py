"""
transcriber.py -- Transcripción con faster-whisper.

Recibe la ruta de un vídeo ya preprocesado y devuelve una lista de segmentos
[{"start": float, "end": float, "text": str}, ...].
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import config as cfg
from supervisor import SupervisorError

# config.py aún no define estos valores; se leen de ahí si existen.
# CPU + int8 evita depender de CUDA/cuDNN en Windows y deja la GPU a Ollama.
WHISPER_DEVICE: str = getattr(cfg, "WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE: str = getattr(cfg, "WHISPER_COMPUTE_TYPE", "int8")


@lru_cache(maxsize=1)
def _get_model():
    """Carga perezosa del modelo (una sola vez por proceso)."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise SupervisorError(
            "ERR_WHISPER_NOT_INSTALLED",
            "faster-whisper no está instalado. En este entorno usa la transcripción de Gemini.",
        ) from exc

    return WhisperModel(
        cfg.WHISPER_MODEL_SIZE,
        device=WHISPER_DEVICE,
        compute_type=WHISPER_COMPUTE_TYPE,
    )


def transcribe(
    video_path: Path | str,
    language: str | None = None,
    include_words: bool = False,
) -> list[dict[str, Any]]:
    """
    Transcribe el audio del vídeo.

    Parámetros
    ----------
    video_path: vídeo preprocesado (faster-whisper decodifica el audio vía PyAV).
    language:   código ISO ('es', 'en'); None = autodetección.
    include_words: si True, cada segmento incluye además "words"
                   [{"start", "end", "word"}]. Por defecto solo start/end/text.
    """
    path = Path(video_path)
    if not path.is_file():
        raise SupervisorError("ERR_INPUT_INVALID", f"No existe el archivo: {path}")

    model = _get_model()
    segments, _info = model.transcribe(
        str(path),
        vad_filter=cfg.WHISPER_VAD_FILTER,   # True en config.py
        word_timestamps=True,
        language=language,
    )

    resultado: list[dict[str, Any]] = []
    for seg in segments:  # generador: la transcripción ocurre al iterar
        texto = (seg.text or "").strip()
        if not texto:
            continue
        item: dict[str, Any] = {
            "start": round(float(seg.start), 3),
            "end": round(float(seg.end), 3),
            "text": texto,
        }
        if include_words:
            item["words"] = [
                {"start": round(float(w.start), 3), "end": round(float(w.end), 3), "word": w.word}
                for w in (seg.words or [])
            ]
        resultado.append(item)
    return resultado
