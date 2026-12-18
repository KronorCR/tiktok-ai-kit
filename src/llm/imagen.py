"""
llm/imagen.py -- Mini orquestador de imágenes: genera, persiste y cachea.

No comparte el orquestador de texto (JSON) porque las imágenes no se validan
igual; reutiliza la telemetría con step="imagen" y el patrón de errores tipados.
"""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.llm import config, telemetry
from src.llm.providers.gemini_images import GeminiImagesProvider, ImageResult
from src.llm.types import QuotaExhaustedError, AuthError


@dataclass(slots=True)
class ImagenGenerada:
    """Salida del mini orquestador: ruta en disco + metadatos."""

    ruta: Path
    model: str
    latency_ms: int
    cacheado: bool


def _r2_key_imagen(session_id: str, nombre: str) -> str:
    return f"imagenes/{session_id}/{nombre}"


def _imagen_en_r2(session_id: str, nombre: str) -> bool:
    try:
        import storage as _st
        return _st.is_cloud_mode() and _st.file_exists(_r2_key_imagen(session_id, nombre))
    except Exception:
        return False


def _subir_imagen_r2(session_id: str, nombre: str, png_bytes: bytes) -> None:
    try:
        import storage as _st
        if _st.is_cloud_mode():
            _st.write_file(_r2_key_imagen(session_id, nombre), png_bytes, "image/png")
    except Exception:
        pass


def _descargar_imagen_r2(session_id: str, nombre: str, ruta_local: Path) -> bool:
    """Descarga la imagen de R2 al disco local. Devuelve True si tuvo éxito."""
    try:
        import storage as _st
        if not _st.is_cloud_mode():
            return False
        data = _st.read_file(_r2_key_imagen(session_id, nombre))
        if data:
            ruta_local.parent.mkdir(parents=True, exist_ok=True)
            ruta_local.write_bytes(data)
            return True
    except Exception:
        pass
    return False


def _directorio_sesion(session_id: str) -> Path:
    d = config.IMAGENES_DIR / session_id
    d.mkdir(parents=True, exist_ok=True)
    return d


class ImagenesApiDesactivadasError(RuntimeError):
    """La generación de imágenes por API está apagada por configuración."""


def _revisar_api_imagenes() -> None:
    if not config.IMAGENES_API_HABILITADAS:
        raise ImagenesApiDesactivadasError(
            "Generación de imágenes por API desactivada "
            "(IMAGENES_API_HABILITADAS=0). Copia el prompt y genera la "
            "imagen con tu herramienta; luego súbela o pégala aquí."
        )


def _nombre_cache(clave: str, prefijo: str, ext: str = "png") -> str:
    h = hashlib.sha1(clave.encode("utf-8")).hexdigest()[:10]
    return f"{prefijo}_{h}.{ext}"


def generar_imagen(
    prompt: str,
    session_id: str,
    prefijo: str,
    aspect_ratio: str = "9:16",
    model: Optional[str] = None,
    forzar: bool = False,
) -> ImagenGenerada:
    """Genera (o reusa) una imagen y la guarda en data/imagenes/<sesion>/.

    ``prefijo``: 'plano_3', 'portada', etc. La caché se invalida si el prompt
    cambia (hash en el nombre de archivo) o si ``forzar`` es True.
    """

    directorio = _directorio_sesion(session_id)
    nombre_archivo = _nombre_cache(prompt, prefijo)

    if not forzar:
        previa = directorio / nombre_archivo
        if previa.is_file() and previa.stat().st_size > 0:
            return ImagenGenerada(ruta=previa, model="(cache)", latency_ms=0, cacheado=True)
        if _descargar_imagen_r2(session_id, nombre_archivo, previa):
            return ImagenGenerada(ruta=previa, model="(cache-r2)", latency_ms=0, cacheado=True)

    _revisar_api_imagenes()
    provider = GeminiImagesProvider()

    if not provider.is_available():
        raise AuthError("Falta GEMINI_API_KEY: no se pueden generar imágenes.")

    t0 = time.monotonic()
    try:
        resultado: ImageResult = provider.generate_image(
            prompt=prompt, aspect_ratio=aspect_ratio, model=model
        )
    except QuotaExhaustedError:
        telemetry.record_imagen(
            step_name="imagen",
            provider="gemini",
            model=model or config.GEMINI_IMAGE_MODEL,
            latency_ms=int((time.monotonic() - t0) * 1000),
            prompt_chars=len(prompt),
            validated=False,
            error="cuota agotada (tier sin imágenes)",
        )
        raise
    except Exception as exc:  # noqa: BLE001
        telemetry.record_imagen(
            step_name="imagen",
            provider="gemini",
            model=model or config.GEMINI_IMAGE_MODEL,
            latency_ms=int((time.monotonic() - t0) * 1000),
            prompt_chars=len(prompt),
            validated=False,
            error=str(exc)[:300],
        )
        raise

    ruta = directorio / _nombre_cache(prompt, prefijo)
    ruta.write_bytes(resultado.png_bytes)
    _subir_imagen_r2(session_id, ruta.name, resultado.png_bytes)

    telemetry.record_imagen(
        step_name="imagen",
        provider="gemini",
        model=resultado.model,
        latency_ms=resultado.latency_ms,
        prompt_chars=len(prompt),
        validated=True,
        bytes_salida=len(resultado.png_bytes),
    )

    return ImagenGenerada(
        ruta=ruta,
        model=resultado.model,
        latency_ms=resultado.latency_ms,
        cacheado=False,
    )


def imagen_existente(prompt: str, session_id: str, prefijo: str) -> Optional[Path]:
    """Ruta de la imagen ya generada para ese prompt, si existe (sin generar)."""

    ruta = _directorio_sesion(session_id) / _nombre_cache(prompt, prefijo)
    return ruta if ruta.is_file() and ruta.stat().st_size > 0 else None


def generar_imagen_consistente(
    prompt: str,
    session_id: str,
    prefijo: str,
    ref_paths: list[Path],
    aspect_ratio: str = "9:16",
    model: Optional[str] = None,
    forzar: bool = False,
) -> ImagenGenerada:
    """Como generar_imagen, pero pasa ref_paths como imágenes de referencia de personajes.

    Si ref_paths está vacío se comporta igual que generar_imagen.
    Las refs se cargan del disco; los archivos inexistentes se omiten silenciosamente.
    """
    directorio = _directorio_sesion(session_id)
    nombre_archivo = _nombre_cache(prompt, prefijo)

    if not forzar:
        previa = directorio / nombre_archivo
        # 1) caché local
        if previa.is_file() and previa.stat().st_size > 0:
            return ImagenGenerada(ruta=previa, model="(cache)", latency_ms=0, cacheado=True)
        # 2) caché en R2: descargar al disco para poder devolver un Path válido
        if _descargar_imagen_r2(session_id, nombre_archivo, previa):
            return ImagenGenerada(ruta=previa, model="(cache-r2)", latency_ms=0, cacheado=True)

    _revisar_api_imagenes()
    provider = GeminiImagesProvider()

    if not provider.is_available():
        raise AuthError("Falta GEMINI_API_KEY: no se pueden generar imágenes.")

    # Cargar bytes de referencia (omite rutas inexistentes o vacías)
    ref_bytes: list[bytes] = []
    for p in ref_paths:
        if isinstance(p, Path) and p.is_file() and p.stat().st_size > 0:
            ref_bytes.append(p.read_bytes())

    t0 = time.monotonic()
    try:
        resultado: ImageResult = provider.generate_image_with_refs(
            prompt=prompt,
            ref_images=ref_bytes,
            aspect_ratio=aspect_ratio,
            model=model,
        )
    except QuotaExhaustedError:
        telemetry.record_imagen(
            step_name="imagen_consistente",
            provider="gemini",
            model=model or config.GEMINI_IMAGE_MODEL,
            latency_ms=int((time.monotonic() - t0) * 1000),
            prompt_chars=len(prompt),
            validated=False,
            error="cuota agotada (tier sin imágenes)",
        )
        raise
    except Exception as exc:  # noqa: BLE001
        telemetry.record_imagen(
            step_name="imagen_consistente",
            provider="gemini",
            model=model or config.GEMINI_IMAGE_MODEL,
            latency_ms=int((time.monotonic() - t0) * 1000),
            prompt_chars=len(prompt),
            validated=False,
            error=str(exc)[:300],
        )
        raise

    ruta = directorio / _nombre_cache(prompt, prefijo)
    ruta.write_bytes(resultado.png_bytes)
    _subir_imagen_r2(session_id, ruta.name, resultado.png_bytes)

    telemetry.record_imagen(
        step_name="imagen_consistente",
        provider="gemini",
        model=resultado.model,
        latency_ms=resultado.latency_ms,
        prompt_chars=len(prompt),
        validated=True,
        bytes_salida=len(resultado.png_bytes),
    )

    return ImagenGenerada(
        ruta=ruta,
        model=resultado.model,
        latency_ms=resultado.latency_ms,
        cacheado=False,
    )
