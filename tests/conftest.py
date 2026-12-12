"""Conftest hermético: la suite corre sin claves, sin Ollama y sin faster_whisper.

Se ejecuta en la colección, antes de importar los módulos de src, así los
proveedores leen un entorno sin credenciales y nadie puede gastar cuota ni
tocar la red desde un test.
"""
from __future__ import annotations

import os
import sys
import types

# 1) Sin claves de API: los proveedores deben reportarse como no disponibles
#    y el orquestador caer a sus rutas de error/templateadas.
for _clave in (
    "GEMINI_API_KEY",
    "GROQ_API_KEY",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
):
    os.environ.pop(_clave, None)


def _stub_ollama() -> types.ModuleType:
    """Módulo ollama de relleno: cualquier llamada real falla rápido y local."""
    modulo = types.ModuleType("ollama")

    class _LlamadaHermetica(RuntimeError):
        pass

    def _prohibido(*_args, **_kwargs):
        raise _LlamadaHermetica(
            "test hermético: llamada real a Ollama bloqueada; mockea ollama.chat"
        )

    modulo.chat = _prohibido
    modulo.embeddings = _prohibido
    modulo.embed = _prohibido
    sys.modules["ollama"] = modulo
    return modulo


def _stub_faster_whisper() -> types.ModuleType:
    """faster_whisper de relleno para importar test_integration sin el paquete."""
    modulo = types.ModuleType("faster_whisper")

    class WhisperModel:  # noqa: D101 - marcador para patch()
        def __init__(self, *_a, **_k):
            raise RuntimeError("test hermético: faster_whisper no instalado")

    modulo.WhisperModel = WhisperModel
    sys.modules["faster_whisper"] = modulo
    return modulo


def _asegurar_modulo(nombre: str, fabricar) -> None:
    import importlib.util

    if importlib.util.find_spec(nombre) is None:
        fabricar()


_asegurar_modulo("ollama", _stub_ollama)
_asegurar_modulo("faster_whisper", _stub_faster_whisper)
