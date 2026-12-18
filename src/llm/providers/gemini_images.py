"""
llm/providers/gemini_images.py -- Proveedor de generación de imágenes (Nano Banana).

Dos rutas:
- generate_image: usa models.generate_content con response_modalities=["IMAGE"]
  (funciona en tier gratuito; interactions.create cuelga ahí).
- generate_image_with_refs: pasa imágenes de referencia vía interactions.create
  (Nano Banana 2.1 acepta hasta 4 refs de personajes + 10 de objetos = 14 total).
  Si interactions.create falla (p.ej. tier gratuito), cae automáticamente a
  generate_image sin referencias.

Devuelve PNG en bytes; los errores se tipan igual que el resto de providers.
"""
from __future__ import annotations

import base64
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import google.genai as genai
from google.genai import types as genai_types

from src.llm import config
from src.llm.types import (
    AuthError,
    InvalidOutputError,
    QuotaExhaustedError,
    RateLimitError,
    ServerError,
    TimeoutError,
)

# Cap de referencias según la doc: hasta 4 de personajes (Nano Banana 2.1)
MAX_CHAR_REFS = 4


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
        # Alinear con gemini.py: no exigir prefijos AIza/AQ.
        # Solo que la clave exista y tenga longitud suficiente.
        return bool(config.GEMINI_API_KEY and len(config.GEMINI_API_KEY.strip()) >= 10)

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
            if (
                "free_tier" in msg
                or "free tier" in msg
                or "daily" in msg
                or "per day" in msg
                or "tpd" in msg
            ):
                raise QuotaExhaustedError(str(exc)) from exc
            raise RateLimitError(str(exc)) from exc
        if "timeout" in msg or "deadline" in msg:
            raise TimeoutError(str(exc)) from exc
        if "400" in msg or "invalid_argument" in msg:
            raise InvalidOutputError(str(exc), errors=[str(exc)], retryable=False) from exc
        if "500" in msg or "503" in msg or "unavailable" in msg:
            raise ServerError(str(exc)) from exc
        raise ServerError(str(exc)) from exc

    def generate_image_with_refs(
        self,
        prompt: str,
        ref_images: list[bytes],
        aspect_ratio: str = "9:16",
        model: Optional[str] = None,
    ) -> ImageResult:
        """Genera una imagen pasando ref_images como contexto de consistencia.

        Usa interactions.create (soporta input multimodal con refs de personajes).
        Si falla (tier gratuito, timeout, 400), cae a generate_image sin refs.

        ref_images: lista de PNG/JPEG en bytes, máximo MAX_CHAR_REFS (4) elementos.
        """
        if not ref_images:
            return self.generate_image(prompt=prompt, aspect_ratio=aspect_ratio, model=model)

        nombre = model or config.GEMINI_IMAGE_MODEL
        # Cap de seguridad
        refs = ref_images[:MAX_CHAR_REFS]

        t0 = time.monotonic()
        try:
            return self._call_with_refs(nombre, prompt, refs, aspect_ratio)
        except (QuotaExhaustedError, AuthError):
            raise
        except Exception:
            # Fallback: genera sin referencias (mejor que nada)
            return self.generate_image(prompt=prompt, aspect_ratio=aspect_ratio, model=model)

    def _call_with_refs(
        self,
        model: str,
        prompt: str,
        ref_images: list[bytes],
        aspect_ratio: str,
    ) -> ImageResult:
        t0 = time.monotonic()

        # Construir input multimodal: texto + imágenes de referencia
        input_blocks: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        for img_bytes in ref_images:
            b64 = base64.b64encode(img_bytes).decode("utf-8")
            input_blocks.append({
                "type": "image",
                "data": b64,
                "mime_type": "image/png",
            })

        response_format: dict[str, Any] = {"type": "image"}
        if aspect_ratio:
            response_format["aspect_ratio"] = aspect_ratio

        try:
            interaction = self._client_instance().interactions.create(
                model=model,
                input=input_blocks,
                response_format=response_format,
            )
        except Exception as exc:
            self._raise_typed(exc, str(exc).lower())

        img = getattr(interaction, "output_image", None)
        if img is None or not img.data:
            raise InvalidOutputError(
                f"{model} no devolvió imagen con referencias (sin output_image)",
                errors=["Respuesta sin imagen"],
                retryable=False,
            )

        raw: Any = img.data
        if isinstance(raw, str):
            raw = base64.b64decode(raw)

        return ImageResult(
            png_bytes=raw,
            model=model,
            latency_ms=int((time.monotonic() - t0) * 1000),
            mime_type=getattr(img, "mime_type", None) or "image/png",
        )
