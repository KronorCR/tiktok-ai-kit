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


# ---------------------------------------------------------------------------
# Fase 8: consistencia visual -- generate_image_with_refs y generar_imagen_consistente
# ---------------------------------------------------------------------------

def test_max_char_refs_es_4():
    """Constante de cap de referencias de personaje."""
    from llm.providers.gemini_images import MAX_CHAR_REFS
    assert MAX_CHAR_REFS == 4


def test_generate_image_with_refs_sin_refs_llama_generate_image():
    """Sin referencias, delega en generate_image (ruta generate_content)."""
    from llm.providers.gemini_images import GeminiImagesProvider, ImageResult

    png_fake = b"\x89PNG" + b"\x00" * 32
    mock_resultado = ImageResult(png_bytes=png_fake, model="gemini-nano-banana-2.1", latency_ms=500)

    p = GeminiImagesProvider()
    with patch.object(p, "generate_image", return_value=mock_resultado) as mock_gi:
        result = p.generate_image_with_refs(
            prompt="un plano", ref_images=[], aspect_ratio="9:16"
        )

    mock_gi.assert_called_once()
    assert result.png_bytes == png_fake


def test_generate_image_with_refs_cap_a_4(tmp_path):
    """Se recortan a MAX_CHAR_REFS referencias aunque pasen más."""
    from llm.providers.gemini_images import GeminiImagesProvider, ImageResult

    png_fake = b"\x89PNG" + b"\x00" * 32
    mock_resultado = ImageResult(png_bytes=png_fake, model="gemini-nano-banana-2.1", latency_ms=600)

    p = GeminiImagesProvider()
    # 6 referencias -> debe recortar a 4 en _call_with_refs
    captured_refs = []

    def fake_call_with_refs(model, prompt, refs, aspect_ratio):
        captured_refs.extend(refs)
        return mock_resultado

    with patch.object(p, "_call_with_refs", side_effect=fake_call_with_refs):
        p.generate_image_with_refs(
            prompt="plano con muchos personajes",
            ref_images=[b"img" + bytes([i]) for i in range(6)],
        )

    assert len(captured_refs) == 4


def test_generate_image_with_refs_fallback_si_interactions_falla():
    """Si _call_with_refs lanza error no-quota, cae a generate_image sin refs."""
    from llm.providers.gemini_images import GeminiImagesProvider, ImageResult

    png_fake = b"\x89PNG" + b"\x00" * 32
    mock_fallback = ImageResult(png_bytes=png_fake, model="gemini-nano-banana-2.1", latency_ms=400)

    p = GeminiImagesProvider()
    with patch.object(p, "_call_with_refs", side_effect=Exception("timeout simulado")), \
         patch.object(p, "generate_image", return_value=mock_fallback) as mock_fallback_fn:
        result = p.generate_image_with_refs(
            prompt="plano", ref_images=[b"img1"]
        )

    mock_fallback_fn.assert_called_once()
    assert result.png_bytes == png_fake


def test_generar_imagen_consistente_carga_refs_del_disco(tmp_path):
    """generar_imagen_consistente lee bytes de las rutas y los pasa al provider."""
    from llm.imagen import generar_imagen_consistente
    from llm.providers.gemini_images import ImageResult

    # Crear imágenes de referencia en disco
    ref1 = tmp_path / "ref1.png"
    ref2 = tmp_path / "ref2.png"
    ref1.write_bytes(b"\x89PNG ref1")
    ref2.write_bytes(b"\x89PNG ref2")

    png_salida = b"\x89PNG salida" + b"\x00" * 64

    mock_provider = MagicMock()
    mock_provider.is_available.return_value = True
    mock_provider.generate_image_with_refs.return_value = ImageResult(
        png_bytes=png_salida, model="gemini-nano-banana-2.1", latency_ms=900
    )

    with patch("llm.imagen.config") as cfg, \
         patch("llm.imagen.GeminiImagesProvider", return_value=mock_provider), \
         patch("llm.imagen.telemetry") as tel:
        cfg.IMAGENES_DIR = tmp_path
        cfg.GEMINI_IMAGE_MODEL = "gemini-nano-banana-2.1"
        tel.record_imagen = MagicMock()

        resultado = generar_imagen_consistente(
            prompt="plano con refs",
            session_id="ses_ref_test",
            prefijo="plano_2",
            ref_paths=[ref1, ref2],
            forzar=True,
        )

    # Verifica que se pasaron los bytes al provider
    call_kwargs = mock_provider.generate_image_with_refs.call_args
    refs_pasadas = call_kwargs.kwargs.get("ref_images") or call_kwargs.args[1]
    assert len(refs_pasadas) == 2
    assert refs_pasadas[0] == b"\x89PNG ref1"
    assert resultado.ruta.read_bytes() == png_salida


def test_generar_imagen_consistente_ignora_refs_inexistentes(tmp_path):
    """Rutas que no existen en disco se omiten silenciosamente."""
    from llm.imagen import generar_imagen_consistente
    from llm.providers.gemini_images import ImageResult

    ruta_ok = tmp_path / "ok.png"
    ruta_ok.write_bytes(b"\x89PNG ok")
    ruta_no_existe = tmp_path / "no_existe.png"

    mock_provider = MagicMock()
    mock_provider.is_available.return_value = True
    mock_provider.generate_image_with_refs.return_value = ImageResult(
        png_bytes=b"\x89PNG out" + b"\x00" * 32,
        model="gemini-nano-banana-2.1",
        latency_ms=700,
    )

    with patch("llm.imagen.config") as cfg, \
         patch("llm.imagen.GeminiImagesProvider", return_value=mock_provider), \
         patch("llm.imagen.telemetry") as tel:
        cfg.IMAGENES_DIR = tmp_path
        cfg.GEMINI_IMAGE_MODEL = "gemini-nano-banana-2.1"
        tel.record_imagen = MagicMock()

        generar_imagen_consistente(
            prompt="plano test",
            session_id="ses_ref2",
            prefijo="plano_3",
            ref_paths=[ruta_ok, ruta_no_existe],
            forzar=True,
        )

    call_kwargs = mock_provider.generate_image_with_refs.call_args
    refs_pasadas = call_kwargs.kwargs.get("ref_images") or call_kwargs.args[1]
    # Solo la ruta que existe
    assert len(refs_pasadas) == 1
