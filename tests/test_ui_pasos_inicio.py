"""Tests estructurales de ui/pasos_inicio.py (Bloque 4)."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def _raiz(tree: ast.Module) -> set[str]:
    raiz = {a.name.split(".")[0] for n in tree.body if isinstance(n, ast.Import) for a in n.names}
    raiz |= {n.module.split(".")[0] for n in tree.body if isinstance(n, ast.ImportFrom) and n.module}
    return raiz


def test_pasos_inicio_no_importa_app_v2() -> None:
    tree = ast.parse((SRC / "ui" / "pasos_inicio.py").read_text(encoding="utf-8"))
    assert "app_v2" not in _raiz(tree)


def test_pasos_inicio_define_los_renderers_de_pasos_0_2() -> None:
    tree = ast.parse((SRC / "ui" / "pasos_inicio.py").read_text(encoding="utf-8"))
    defs = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    esperados = {
        "_render_paso_0_inicio",
        "_render_paso_1_estilo",
        "_render_paso_2_historia",
        "_render_tab_ollama",
        "_render_tab_gemini",
        "_render_editor_historia_manual",
        "_render_grid_versiones_historia",
        "_seleccionar_video_en_tarjeta",
        "_guardar_upload_si_cambia",
        "_ejecutar_pipeline_en_ui",
        "_mostrar_modal_estilo",
        "_render_preview_estilo",
        "_elegir_estilo_narrativo_default",
    }
    faltan = esperados - defs
    assert not faltan, f"funciones ausentes en pasos_inicio: {faltan}"


def test_app_v2_ya_no_define_los_renderers_movidos() -> None:
    """Los cuerpos movidos no deben quedar duplicados en app_v2."""

    tree = ast.parse((SRC / "app_v2.py").read_text(encoding="utf-8"))
    defs = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    for movido in (
        "_render_paso_0_inicio",
        "_render_paso_1_estilo",
        "_render_paso_2_historia",
        "_render_tab_ollama",
        "_ejecutar_pipeline_en_ui",
        "_mostrar_modal_estilo",
    ):
        assert movido not in defs, f"{movido} sigue definido en app_v2"


def test_slider_duracion_es_fuente_unica() -> None:
    """El slider usa proyecto['duracion_s'] como valor inicial y lo actualiza."""
    src = (SRC / "ui" / "pasos_inicio.py").read_text(encoding="utf-8")
    # El slider debe leer el valor guardado (no el default fijo)
    assert 'proyecto.get("duracion_s")' in src or "proyecto.get('duracion_s')" in src, \
        "El slider debe usar proyecto.get('duracion_s') como value, no DURACION_DEFAULT_S fijo"
    # El slider debe actualizar proyecto["duracion_s"] con su propio valor
    assert 'proyecto["duracion_s"] = duracion' in src or "proyecto['duracion_s'] = duracion" in src, \
        "El slider debe escribir su valor en proyecto['duracion_s']"



def test_etiqueta_idea_honesta() -> None:
    """La etiqueta del campo idea dice obligatoria sin video, no opcional."""
    src = (SRC / "ui" / "pasos_inicio.py").read_text(encoding="utf-8")
    assert "obligatoria sin video" in src, "La etiqueta debe decir obligatoria sin video"
    assert "Tu idea inicial (opcional)" not in src, "Etiqueta vieja no debe existir"


def test_boton_sugerencias_ideas_presente() -> None:
    """El boton de sugerencias y _generar_3_ideas existen en pasos_inicio.py."""
    src = (SRC / "ui" / "pasos_inicio.py").read_text(encoding="utf-8")
    assert "3 ideas" in src, "El boton de sugerencias debe estar en pasos_inicio.py"
    assert "_generar_3_ideas" in src, "_generar_3_ideas debe usarse en pasos_inicio.py"