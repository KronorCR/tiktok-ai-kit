"""Tests estructurales de ui/pasos_produccion.py (Bloque 5)."""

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


def test_pasos_produccion_no_importa_app_v2() -> None:
    tree = ast.parse((SRC / "ui" / "pasos_produccion.py").read_text(encoding="utf-8"))
    assert "app_v2" not in _raiz(tree)


def test_pasos_produccion_define_renders_y_helpers() -> None:
    tree = ast.parse((SRC / "ui" / "pasos_produccion.py").read_text(encoding="utf-8"))
    defs = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    esperados = {
        "_render_paso_3_desglose",
        "_render_paso_4_personajes",
        "_render_paso_5_escenarios",
        "_render_paso_6_animacion",
        "_render_paso_7_titulo_portada",
        "_render_paso_8_publicacion",
        "_limpiar_claves_widgets_prefijo",
        "_seleccionar_hook_p3",
        "_ir_a_paso",
        "_render_placeholder_visual",
        "_buscar_frame_mas_cercano",
        "_guardar_y_continuar_p6",
        "_elegir_titulo_p7",
        "_guardar_y_continuar_p7",
    }
    faltan = esperados - defs
    assert not faltan, f"funciones ausentes: {faltan}"


def test_app_v2_ya_no_define_los_renders_de_pasos_3_8() -> None:
    tree = ast.parse((SRC / "app_v2.py").read_text(encoding="utf-8"))
    defs = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    for movido in esperados_globales:
        assert movido not in defs, f"{movido} sigue definido en app_v2"


esperados_globales = [
    "_render_paso_3_desglose",
    "_render_paso_4_personajes",
    "_render_paso_5_escenarios",
    "_render_paso_6_animacion",
    "_render_paso_7_titulo_portada",
    "_render_paso_8_publicacion",
    "_ir_a_paso",
]
