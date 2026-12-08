"""
tests/test_llm_imagen.py
Verifica el mini orquestador de imágenes (llm/imagen.py) y el provider
GeminiImagesProvider sin llamadas reales a la API.
"""
from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

SRC = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(SRC))


# ---------------------------------------------------------------------------
# 1. Importan sin errores
# ---------------------------------------------------------------------------
def test_imagen_importa():
    from llm.imagen import generar_imagen, imagen_existente  # noqa: F401


def test_gemini_images_provider_importa():
    from llm.providers.gemini_images import GeminiImagesProvider, ImageResult  # noqa: F401


# ---------------------------------------------------------------------------
# 2. Provider: is_available
# ---------------------------------------------------------------------------
def test_provider_disponible_con_clave_valida():
    from llm.providers.gemini_images import GeminiImagesProvider
    with patch("llm.providers.gemini_images.config") as cfg:
        cfg.GEMINI_API_KEY = "AIzaFakeKey123"
        p = GeminiImagesProvider()
        assert p.is_available() is True


def test_provider_no_disponible_sin_clave():
    from llm.providers.gemini_images import GeminiImagesProvider
    with patch("llm.providers.gemini_images.config") as cfg:
        cfg.GEMINI_API_KEY = ""
        p = GeminiImagesProvider()
        assert p.is_available() is False


# ---------------------------------------------------------------------------
# 3. generar_imagen: ruta caché (sin API)
# ---------------------------------------------------------------------------
def test_generar_imagen_usa_cache(tmp_path):
    """Si ya existe la imagen en disco, la devuelve sin llamar al provider."""
    from llm.imagen import generar_imagen

    # Precrea un PNG falso en la ruta que el orquestador usaría
    with patch("llm.imagen.config") as cfg:
        cfg.IMAGENES_DIR = tmp_path
        # Primera llamada: sin archivo -> forzaríamos la creación. Usamos forzar=False
        # pero creamos el archivo a mano para simular caché existente.
        import hashlib
        prompt = "Un plano de prueba"
        h = hashlib.sha1(prompt.encode()).hexdigest()[:10]
        sesion_dir = tmp_path / "test_session"
        sesion_dir.mkdir()
        ruta_cache = sesion_dir / f"plano_1_{h}.png"
        ruta_cache.write_bytes(b"\x89PNG fake")

        resultado = generar_imagen(
            prompt=prompt,
            session_id="test_session",
            prefijo="plano_1",
            forzar=False,
        )

    assert resultado.cacheado is True
    assert resultado.ruta == ruta_cache
    assert resultado.model == "(cache)"


# ---------------------------------------------------------------------------
# 4. generar_imagen: propaga QuotaExhaustedError
# ---------------------------------------------------------------------------
def test_generar_imagen_propaga_quota_error(tmp_path):
    from llm.imagen import generar_imagen
    from llm.types import QuotaExhaustedError

    mock_provider = MagicMock()
    mock_provider.is_available.return_value = True
    mock_provider.generate_image.side_effect = QuotaExhaustedError("cuota agotada")

    with patch("llm.imagen.config") as cfg, \
         patch("llm.imagen.GeminiImagesProvider", return_value=mock_provider), \
         patch("llm.imagen.telemetry") as tel:
        cfg.IMAGENES_DIR = tmp_path
        cfg.GEMINI_IMAGE_MODEL = "gemini-nano-banana-2.1"
        tel.record_imagen = MagicMock()

        with pytest.raises(QuotaExhaustedError):
            generar_imagen("un prompt", "sid123", "plano_1", forzar=True)


# ---------------------------------------------------------------------------
# 5. generar_imagen: guarda PNG y registra telemetría al éxito
# ---------------------------------------------------------------------------
def test_generar_imagen_guarda_y_registra(tmp_path):
    from llm.imagen import generar_imagen
    from llm.providers.gemini_images import ImageResult

    png_fake = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100

    mock_provider = MagicMock()
    mock_provider.is_available.return_value = True
    mock_provider.generate_image.return_value = ImageResult(
        png_bytes=png_fake,
        model="gemini-nano-banana-2.1",
        latency_ms=1200,
    )

    with patch("llm.imagen.config") as cfg, \
         patch("llm.imagen.GeminiImagesProvider", return_value=mock_provider), \
         patch("llm.imagen.telemetry") as tel:
        cfg.IMAGENES_DIR = tmp_path
        cfg.GEMINI_IMAGE_MODEL = "gemini-nano-banana-2.1"
        tel.record_imagen = MagicMock()

        resultado = generar_imagen("prompt real", "sid_abc", "portada", forzar=True)

    assert resultado.ruta.is_file()
    assert resultado.ruta.read_bytes() == png_fake
    assert resultado.cacheado is False
    assert resultado.latency_ms == 1200
    tel.record_imagen.assert_called_once()
    call_kwargs = tel.record_imagen.call_args.kwargs
    assert call_kwargs["validated"] is True


# ---------------------------------------------------------------------------
# 6. imagen_existente: None si no existe, Path si existe
# ---------------------------------------------------------------------------
def test_imagen_existente_devuelve_none(tmp_path):
    from llm.imagen import imagen_existente

    with patch("llm.imagen.config") as cfg:
        cfg.IMAGENES_DIR = tmp_path
        result = imagen_existente("prompt", "sesion_nueva", "plano_5")

    assert result is None


def test_imagen_existente_devuelve_path(tmp_path):
    from llm.imagen import imagen_existente
    import hashlib

    prompt = "prompt existente"
    h = hashlib.sha1(prompt.encode()).hexdigest()[:10]
    sesion_dir = tmp_path / "sid_xyz"
    sesion_dir.mkdir()
    ruta = sesion_dir / f"plano_2_{h}.png"
    ruta.write_bytes(b"\x89PNG fake")

    with patch("llm.imagen.config") as cfg:
        cfg.IMAGENES_DIR = tmp_path
        result = imagen_existente(prompt, "sid_xyz", "plano_2")

    assert result == ruta


# ---------------------------------------------------------------------------
# 7. pasos_produccion.py no importa app_v2 (ui nunca importa el router)
# ---------------------------------------------------------------------------
def test_pasos_produccion_no_importa_app_v2():
    import ast
    src = Path(__file__).parent.parent / "src" / "ui" / "pasos_produccion.py"
    tree = ast.parse(src.read_text(encoding="utf-8"))
    imports = [
        (node.names[0].name if isinstance(node, ast.Import) else node.module)
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
    ]
    assert "app_v2" not in imports
