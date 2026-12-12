"""Tests del panel lateral extraído (Bloque 3)."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ui import sidebar as ui_sidebar


# ---------------------------------------------------------------------------
# Estructura
# ---------------------------------------------------------------------------


def test_sidebar_no_importa_backend_ni_app_v2() -> None:
    tree = ast.parse((SRC / "ui" / "sidebar.py").read_text(encoding="utf-8"))

    raiz = {a.name.split(".")[0] for n in tree.body if isinstance(n, ast.Import) for a in n.names}

    raiz |= {n.module.split(".")[0] for n in tree.body if isinstance(n, ast.ImportFrom) and n.module}

    prohibidos = {
        "app_v2",
        "session_store",
        "pipeline_utils",
        "historia",
        "pasos_llm",
        "produccion",
        "db",
        "llm",
    }

    assert not (raiz & prohibidos), f"ui/sidebar importa backend: {raiz & prohibidos}"


def test_render_sidebar_exige_callbacks() -> None:
    """Sin los 4 callbacks requeridos debe fallar con TypeError."""

    import inspect

    sig = inspect.signature(ui_sidebar.render_sidebar)

    for nombre in ("on_nuevo", "on_cargar", "listar_sesiones", "sincronizar"):

        assert nombre in sig.parameters

        par = sig.parameters[nombre]

        assert par.kind is inspect.Parameter.KEYWORD_ONLY

        assert par.default is inspect.Parameter.empty


def test_completos_listos() -> None:
    assert ui_sidebar.completos_listos(9, 9) is True
    assert ui_sidebar.completos_listos(3, 9) is False
    assert ui_sidebar.completos_listos(0, 0) is False


# ---------------------------------------------------------------------------
# Comportamiento con st simulado (AppTest ligero del flujo de carga)
# ---------------------------------------------------------------------------


def test_cargar_sesion_actualiza_estado_y_limpia(monkeypatch) -> None:
    """Al cargar una sesión: sincroniza, setea proyecto, limpia y rerun."""

    import contextlib

    llamadas: dict[str, object] = {}

    proyecto = {
        "session_id": "AAA",
        "modo": "nueva_historia",
        "estilo_id": None,
        "motor": None,
        "pasos_completos": [],
        "video_referencia": None,
        "run_id": None,
    }

    cargada = {
        "session_id": "BBB",
        "modo": "remake",
        "estilo_id": "pixar",
        "motor": "gemini",
        "pasos_completos": ["inicio"],
    }

    sesiones = [
        {"session_id": "AAA", "modo": "nueva_historia", "paso_actual": "inicio"},
        {"session_id": "BBB", "modo": "remake", "paso_actual": "desglose"},
    ]

    class _St:
        session_state = dict(proyecto=proyecto)
        sidebar = contextlib.nullcontext()
        markdown = staticmethod(lambda *a, **k: None)
        caption = staticmethod(lambda *a, **k: None)
        write = staticmethod(lambda *a, **k: None)
        header = staticmethod(lambda *a, **k: None)
        subheader = staticmethod(lambda *a, **k: None)
        divider = staticmethod(lambda *a, **k: None)
        success = staticmethod(lambda *a, **k: None)
        error = staticmethod(lambda *a, **k: None)
        warning = staticmethod(lambda *a, **k: None)
        expander = staticmethod(lambda *a, **k: contextlib.nullcontext())
        button = staticmethod(lambda *a, **k: True)  # todos los botones clickeados
        rerun = staticmethod(lambda: llamadas.__setitem__("rerun", True))
        selectbox = staticmethod(lambda *a, **k: "BBB")
        text_input = staticmethod(lambda *a, **k: "")

    st_orig = ui_sidebar.st
    ui_sidebar.st = _St  # type: ignore[assignment]
    try:
        ui_sidebar.render_sidebar(
            proyecto,
            on_nuevo=lambda: dict(proyecto),
            on_cargar=lambda sid: (llamadas.__setitem__("cargar", sid), cargada)[1],
            listar_sesiones=lambda: sesiones,
            sincronizar=lambda pr: llamadas.__setitem__("sincronizado", pr["session_id"]),
            total_pasos=9,
        )
    finally:
        ui_sidebar.st = st_orig  # type: ignore[assignment]

    assert llamadas.get("cargar") == "BBB"
    assert llamadas.get("sincronizado") == "BBB"
    assert _St.session_state["proyecto"] is cargada
    assert llamadas.get("rerun") is True
