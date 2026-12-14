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


# ---------------------------------------------------------------------------
# Fase 3: invalidar_desde y reseteo de estado
# ---------------------------------------------------------------------------

def test_invalidar_desde_importado_en_pasos_inicio() -> None:
    """pasos_inicio importa invalidar_desde de pipeline_utils."""
    src = (SRC / "ui" / "pasos_inicio.py").read_text(encoding="utf-8")
    assert "invalidar_desde" in src, "invalidar_desde debe importarse en pasos_inicio.py"


def test_invalidar_desde_llamado_al_cambiar_video_remake() -> None:
    """Al elegir un video de remake distinto se llama invalidar_desde."""
    src = (SRC / "ui" / "pasos_inicio.py").read_text(encoding="utf-8")
    # La función debe aparecer al menos 2 veces (Paso 0 remake + Paso 0 segunda_parte + Paso 1 x2)
    count = src.count("invalidar_desde(proyecto")
    assert count >= 4, f"invalidar_desde debe llamarse al menos 4 veces, encontrado: {count}"


def test_segunda_parte_sin_video_no_marca_completo() -> None:
    """Si no hay video en segunda_parte, el paso NO se marca como completo."""
    src = (SRC / "ui" / "pasos_inicio.py").read_text(encoding="utf-8")
    # El bloque 'else' del botón segunda_parte debe contener st.warning, no marcar_paso_completo
    # Verificamos que no borra video_referencia y muestra warning en su lugar
    assert "Sube o selecciona el video de la primera parte" in src, \
        "Sin video, debe mostrar warning en lugar de marcar el paso completo"


def test_invalidar_desde_limpia_downstream() -> None:
    """invalidar_desde elimina ficha_maestra, versiones, breakdown y desmarca pasos."""
    import importlib, sys
    # Import pipeline_utils from src
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))

    # Reload to pick up latest changes
    if "pipeline_utils" in sys.modules:
        del sys.modules["pipeline_utils"]

    import pipeline_utils as pu  # type: ignore

    proyecto = {
        "pasos_completos": ["inicio", "estilo", "historia", "desglose"],
        "video_referencia": "/video.mp4",
        "ficha_maestra": {"titulo": "X"},
        "estilo_data": {"id": "anime"},
        "versiones": [{"v": 1}],
        "version_elegida": {"v": 1},
        "breakdown": {"scenes": []},
    }

    eliminadas = pu.invalidar_desde(proyecto, "historia")

    # pasos downstream de "historia" deben desmarcarse
    assert "historia" not in proyecto["pasos_completos"]
    assert "desglose" not in proyecto["pasos_completos"]
    # pasos upstream deben conservarse
    assert "inicio" in proyecto["pasos_completos"]
    assert "estilo" in proyecto["pasos_completos"]
    # claves downstream eliminadas
    assert "versiones" not in proyecto
    assert "version_elegida" not in proyecto
    assert "breakdown" not in proyecto
    # claves upstream conservadas
    assert "video_referencia" in proyecto
    assert "ficha_maestra" in proyecto
    assert "estilo_data" in proyecto
    assert "versiones" in eliminadas
    assert "breakdown" in eliminadas


def test_invalidar_desde_inicio_limpia_todo() -> None:
    """invalidar_desde('inicio') limpia todas las claves del pipeline."""
    if "pipeline_utils" in __import__("sys").modules:
        del __import__("sys").modules["pipeline_utils"]
    import pipeline_utils as pu  # type: ignore

    proyecto = {
        "pasos_completos": ["inicio", "estilo", "historia"],
        "video_referencia": "/v.mp4",
        "ficha_maestra": {"t": "x"},
        "estilo_data": {"id": "a"},
        "versiones": [],
        "breakdown": {},
    }
    pu.invalidar_desde(proyecto, "inicio")
    assert proyecto["pasos_completos"] == []
    assert "video_referencia" not in proyecto
    assert "ficha_maestra" not in proyecto
    assert "estilo_data" not in proyecto
    assert "versiones" not in proyecto
    assert "breakdown" not in proyecto


def test_invalidar_desde_paso_invalido_no_falla() -> None:
    """invalidar_desde con un paso que no existe devuelve lista vacía sin error."""
    if "pipeline_utils" in __import__("sys").modules:
        del __import__("sys").modules["pipeline_utils"]
    import pipeline_utils as pu  # type: ignore

    proyecto = {"pasos_completos": ["inicio"], "video_referencia": "/v.mp4"}
    result = pu.invalidar_desde(proyecto, "paso_inexistente")
    assert result == []
    assert "video_referencia" in proyecto  # sin cambios