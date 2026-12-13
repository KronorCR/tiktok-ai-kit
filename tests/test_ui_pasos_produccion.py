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


# ---------------------------------------------------------------------------
# Tests de pestañas multipart en el Paso 3
# ---------------------------------------------------------------------------

def _get_produccion_src():
    import ast, pathlib
    src = pathlib.Path(__file__).parent.parent / "src" / "ui" / "pasos_produccion.py"
    return src.read_text(encoding="utf-8"), ast.parse(src.read_text(encoding="utf-8"))


def test_ui_paso3_maneja_clave_partes():
    """El código de _render_paso_3_desglose lee breakdown.get('partes')."""
    src, _ = _get_produccion_src()
    assert "partes_lista" in src or "breakdown.get(\"partes\")" in src or ".get('partes')" in src, \
        "_render_paso_3_desglose debe leer la clave 'partes' del breakdown"


def test_ui_paso3_usa_st_tabs():
    """El Paso 3 usa st.tabs para las pestañas de partes."""
    src, _ = _get_produccion_src()
    assert "st.tabs(" in src, "El Paso 3 debe usar st.tabs() para las pestañas"


def test_ui_paso3_propaga_parte_activa():
    """Al activar una parte, el código propaga scenes/hooks al nivel raíz del breakdown."""
    src, _ = _get_produccion_src()
    assert "parte_activa" in src, "Debe existir la clave 'parte_activa'"
    assert "partes_lista[t_idx]" in src or "partes_lista[" in src, \
        "Debe indexar partes_lista al activar"


def test_ui_paso3_aviso_multipart_menciona_regenerar():
    """El aviso de historia larga ahora pide regenerar, no crear proyecto nuevo."""
    src, _ = _get_produccion_src()
    assert "Regenera el desglose" in src, \
        "El aviso de historia larga debe indicar 'Regenera el desglose'"
    # La frase anterior (instrucción de crear proyecto manualmente) no debe estar
    assert "'Continuar historia'" not in src and "\"Continuar historia\"" not in src, \
        "El mensaje antiguo de 'Continuar historia' ya no debe aparecer"


def test_aviso_tope_corto_presente_en_ui():
    """pasos_produccion.py lee aviso_tope_corto del breakdown y llama a st.warning."""
    import pathlib
    src = pathlib.Path(__file__).parent.parent / "src" / "ui" / "pasos_produccion.py"
    code = src.read_text(encoding="utf-8")
    assert 'aviso_tope_corto' in code, \
        "pasos_produccion.py no lee aviso_tope_corto del breakdown"
    # Debe haber un st.warning que lo muestre
    idx = code.find('aviso_tope_corto')
    nearby = code[idx:idx + 300]
    assert 'st.warning' in nearby or 'st.warning' in code[max(0, idx-100):idx+300], \
        "No hay un st.warning cercano a aviso_tope_corto"
