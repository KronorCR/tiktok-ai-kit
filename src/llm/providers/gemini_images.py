"""
llm/providers/gemini_images.py -- Proveedor de generación de imágenes (Nano Banana).

Usa la ruta models.generate_content con response_modalities=["IMAGE"], que es
la que responde (la ruta interactions.create cuelga en tier gratuito).
Devuelve PNG en bytes; los errores se tipan igual que el resto de providers.
"""
from __future__ import annotations

import base64
import time
from dataclasses import dataclass
from typing import Any, Optional

from google import genai
from google.genai import types as genai_types

from llm import config
from llm.types import (
    AuthError,
    InvalidOutputError,
    QuotaExhaustedError,
    RateLimitError,
    ServerError,
    TimeoutError,
)


@dataclass(slots=True)
class ImageResult:
    """Resultado de una generación de imagen."""

    png_bytes: bytes
    model: str
    latency_ms: int
    mime_type: str = "image/png"


class GeminiImagesProvider:
    """Genera imágenes con los modelos Nano Banana de Gemini."""

    name = "gemini_images"

    def __init__(self) -> None:
        self._client: Optional[genai.Client] = None

    def is_available(self) -> bool:
        key = config.GEMINI_API_KEY
        return bool(key and (key.startswith("AIza") or key.startswith("AQ.")))

    def _client_instance(self) -> genai.Client:
        if self._client is None:
            self._client = genai.Client(
                api_key=config.GEMINI_API_KEY,
                http_options=genai_types.HttpOptions(
                    timeout=config.GEMINI_IMAGE_TIMEOUT_S * 1000,  # ms
                ),
            )
        return self._client

    def generate_image(
        self,
        prompt: str,
        aspect_ratio: str = "9:16",
        model: Optional[str] = None,
    ) -> ImageResult:
        """Genera una imagen desde un prompt; prueba el modelo de fallback si falla el principal."""

        modelos = [model] if model else [
            config.GEMINI_IMAGE_MODEL,
            config.GEMINI_IMAGE_MODEL_FALLBACK,
        ]

        ultimo: Optional[Exception] = None
        for nombre in modelos:
            try:
                return self._call_one(nombre, prompt, aspect_ratio)
            except (QuotaExhaustedError, AuthError):
                raise  # sin cuota/clave: no tiene sentido reintentar otro modelo
            except Exception as exc:  # noqa: BLE001
                ultimo = exc
                continue

        raise ultimo if ultimo else ServerError("generación de imagen falló sin excepción")

    def _call_one(self, model: str, prompt: str, aspect_ratio: str) -> ImageResult:
        t0 = time.monotonic()

        config_kwargs: dict[str, Any] = {
            "response_modalities": ["IMAGE"],
        }
        if aspect_ratio:
            try:
                config_kwargs["image_config"] = genai_types.ImageConfig(
                    aspect_ratio=aspect_ratio,
                )
            except Exception:  # noqa: BLE001
                pass  # SDK viejo sin image_config: seguimos sin aspect ratio

        try:
            resp = self._client_instance().models.generate_content(
                model=model,
                contents=prompt,
                config=genai_types.GenerateContentConfig(**config_kwargs),
            )
        except Exception as exc:  # noqa: BLE001
            self._raise_typed(exc, str(exc).lower())

        partes = resp.candidates[0].content.parts if resp.candidates else []
        img_part = next((p for p in partes if getattr(p, "inline_data", None)), None)

        if img_part is None or not img_part.inline_data.data:
            raise InvalidOutputError(
                f"{model} no devolvió imagen (sin parte inline_data)",
                errors=["Respuesta sin imagen"],
                retryable=False,
            )

        raw: Any = img_part.inline_data.data
        if isinstance(raw, str):
            raw = base64.b64decode(raw)

        return ImageResult(
            png_bytes=raw,
            model=model,
            latency_ms=int((time.monotonic() - t0) * 1000),
            mime_type=img_part.inline_data.mime_type or "image/png",
        )

    @staticmethod
    def _raise_typed(exc: Exception, msg: str) -> None:
        if "api key" in msg or "401" in msg or "unauthenticated" in msg:
            raise AuthError(str(exc)) from exc
        if "quota" in msg or "429" in msg or "resource_exhausted" in msg:
            if "daily" in msg or "per day" in msg or "tpd" in msg:
                raise QuotaExhaustedError(str(exc)) from exc
            raise RateLimitError(str(exc)) from exc
        if "timeout" in msg or "deadline" in msg:
            raise TimeoutError(str(exc)) from exc
        if "400" in msg or "invalid_argument" in msg:
            raise InvalidOutputError(str(exc), errors=[str(exc)], retryable=False) from exc
        if "500" in msg or "503" in msg or "unavailable" in msg:
            raise ServerError(str(exc)) from exc
        raise ServerError(str(exc)) from exc
