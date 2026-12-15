"""Tests del paquete ui (Bloque 2: tema y componentes)."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from constants import PASOS_IDS
from ui import theme


# ---------------------------------------------------------------------------
# Estructura del paquete
# ---------------------------------------------------------------------------


def test_ui_no_importa_app_v2_ni_backend() -> None:
    """ui/theme.py es solo presentación: no importa app_v2 ni backend."""

    tree = ast.parse((SRC / "ui" / "theme.py").read_text(encoding="utf-8"))

    raiz = {a.name.split(".")[0] for n in tree.body if isinstance(n, ast.Import) for a in n.names}

    raiz |= {n.module.split(".")[0] for n in tree.body if isinstance(n, ast.ImportFrom) and n.module}

    assert "app_v2" not in raiz

    backend = {"pasos_llm", "produccion", "historia", "pipeline_utils", "session_store", "db", "llm"}

    assert not (raiz & backend), f"ui no debe importar backend: {raiz & backend}"


def test_banners_cubren_todos_los_pasos() -> None:
    """Cada paso del flujo tiene su banner con numero, titulo e icono."""

    faltan = [pid for pid in PASOS_IDS if pid not in theme.BANNERS_PASOS]

    assert not faltan, f"pasos sin banner: {faltan}"

    for pid, cfg in theme.BANNERS_PASOS.items():

        assert "numero" in cfg and isinstance(cfg["numero"], int) and cfg["numero"] >= 0

        for campo in ("icono", "titulo", "que_haces", "que_obtienes"):

            assert cfg.get(campo), f"banner {pid} sin {campo}"


# ---------------------------------------------------------------------------
# Componentes puros
# ---------------------------------------------------------------------------


def test_render_chips_html_escapa_y_vacio() -> None:
    assert theme.render_chips_html([]) == ""

    html = theme.render_chips_html(["<script>", "drama"], acento="#FF0000")

    assert "<script>" not in html

    assert "&lt;script&gt;" in html

    assert "drama" in html

    assert "#FF000055" in html


def test_pill_tipos_y_escape() -> None:
    for tipo in ("info", "exito", "aviso", "neutro"):
        out = theme.pill("Listo", tipo)
        assert "k-pill" in out
        assert "Listo" in out

    desconocido = theme.pill("<b>", "no_existe")
    assert "<b>" not in desconocido
    assert "&lt;b&gt;" in desconocido


def test_banner_de_paso_desconocido_no_explota() -> None:
    """Un id de paso no registrado no debe lanzar."""

    theme.banner_de_paso("paso_fantasma")  # no-op


def test_inyectar_tema_reinyecta_en_cada_run() -> None:
    """Cada rerun de Streamlit re-inyecta el CSS para no perder estilos tras st.rerun()."""

    llamadas: list[str] = []

    class _St:
        class session_state(dict):
            pass

        session_state = session_state()

        @staticmethod
        def markdown(html: str, unsafe_allow_html: bool = False) -> None:
            llamadas.append(html)

    st_orig = theme.st
    theme.st = _St  # type: ignore[assignment]
    try:
        theme.inyectar_tema()
        theme.inyectar_tema()
    finally:
        theme.st = st_orig  # type: ignore[assignment]

    assert len(llamadas) == 2
    assert "k-banner" in llamadas[0]
    assert ":root" in llamadas[0]
