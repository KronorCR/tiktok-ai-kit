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


# ---------------------------------------------------------------------------
# Bug: "Elegir Nueva historia" sin idea saltaba a Estilo sin validar
# ---------------------------------------------------------------------------

def test_elegir_nueva_historia_sin_idea_no_avanza() -> None:
    """El botón no debe llamar marcar_paso_completo ni cambiar paso_actual si idea está vacía."""
    src_text = (SRC / "ui" / "pasos_inicio.py").read_text(encoding="utf-8")
    tree = ast.parse(src_text)

    # Localiza el handler del botón btn_modo_nueva_historia
    # Busca que haya una condición sobre idea.strip() ANTES de marcar_paso_completo
    # Estrategia: el source del bloque if debe contener "idea.strip()" antes de "marcar_paso_completo"
    btn_idx = src_text.find("btn_modo_nueva_historia")
    assert btn_idx != -1, "No se encontró btn_modo_nueva_historia"
    # El bloque hasta el siguiente botón
    bloque = src_text[btn_idx: btn_idx + 600]
    pos_guard = bloque.find("idea.strip()")
    pos_marcar = bloque.find("marcar_paso_completo")
    assert pos_guard != -1, "Falta guard de idea.strip() en btn_modo_nueva_historia"
    assert pos_guard < pos_marcar, \
        "El guard de idea.strip() debe aparecer ANTES de marcar_paso_completo"


def test_tab_gemini_bifurca_por_modo_nueva_historia() -> None:
    """_render_tab_gemini debe tener una rama para nueva_historia que haga return pronto."""
    src_text = (SRC / "ui" / "pasos_inicio.py").read_text(encoding="utf-8")
    # La función debe contener la condición de modo antes del subheader de Gemini estándar
    fn_start = src_text.find("def _render_tab_gemini(")
    assert fn_start != -1
    fn_body = src_text[fn_start: fn_start + 4000]
    assert "nueva_historia" in fn_body, \
        "_render_tab_gemini debe tener rama para nueva_historia"
    pos_modo = fn_body.find("nueva_historia")
    pos_extraction_header = fn_body.find("visual por frames")
    assert pos_extraction_header != -1, "No se encontró el encabezado del modo estándar Gemini"
    assert pos_modo < pos_extraction_header, \
        "La rama nueva_historia debe preceder al flujo de extracción estándar"


def test_tab_ollama_caption_diferente_para_nueva_historia() -> None:
    """_render_tab_ollama debe tener texto contextual distinto para nueva_historia."""
    src_text = (SRC / "ui" / "pasos_inicio.py").read_text(encoding="utf-8")
    fn_start = src_text.find("def _render_tab_ollama(")
    assert fn_start != -1
    fn_body = src_text[fn_start: fn_start + 1500]
    assert "nueva_historia" in fn_body, \
        "_render_tab_ollama debe bifurcar caption para nueva_historia"
    assert "opcional" in fn_body.lower(), \
        "_render_tab_ollama debe indicar que el video es opcional en nueva_historia"


def test_invalidar_desde_limpia_claves_reales_y_desbloqueo() -> None:
    """invalidar_desde('inicio') limpia las claves reales de todos los pasos downstream."""
    import sys
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    if "pipeline_utils" in sys.modules:
        del sys.modules["pipeline_utils"]
    import pipeline_utils as pu  # type: ignore

    proyecto = {
        "modo": "remake",
        "pasos_completos": [
            "inicio", "estilo", "historia", "desglose",
            "personajes", "escenarios", "animacion", "titulo_portada",
        ],
        "video_referencia": "/v.mp4",
        "ficha_maestra": {"t": "x"},
        "ficha_expandida": {"t": "x"},
        "estilo_id": "anime",
        "estilo_data": {"id": "anime"},
        "versiones_generadas": [{"sinopsis": "s"}],
        "version_elegida": {"sinopsis": "s"},
        "tesis_editada": "tesis",
        "breakdown": {"scenes": [{"id": 1}]},
        "personajes_borrador": [{"id": "P1"}],
        "personajes_completos": [{"id": "P1"}],
        "escenarios_borrador": [{"id": "E1"}],
        "escenarios": [{"id": "E1"}],
        "planos_con_prompts": [{"id": 1}],
        "titulo_elegido": "Mi titulo",
        "hashtags": ["#a"],
    }
    pu.invalidar_desde(proyecto, "inicio")
    for clave in (
        "video_referencia", "ficha_maestra", "ficha_expandida",
        "estilo_id", "estilo_data",
        "versiones_generadas", "version_elegida", "tesis_editada",
        "breakdown", "personajes_borrador", "personajes_completos",
        "escenarios_borrador", "escenarios", "planos_con_prompts",
        "titulo_elegido", "hashtags",
    ):
        assert clave not in proyecto, f"Clave {clave} debió eliminarse al invalidar desde inicio"
    for pid in ("estilo", "historia", "desglose", "personajes", "escenarios", "animacion", "titulo_portada"):
        assert not pu.validar_paso_completo(proyecto, pid), f"Paso {pid} debería quedar incompleto"


def test_chat_asistente_sin_version_elegida_no_crea_historia_sin_titulo() -> None:
    """Si no hay version_elegida con titulo, _aplicar_cambios no crea un dict huérfano que rompa Paso 2."""
    import sys
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    import pipeline_utils as pu  # type: ignore
    from ui.chat_asistente import _aplicar_cambios

    proyecto: dict = {"version_elegida": None}
    aplicados, _ = _aplicar_cambios(proyecto, "historia", {"sinopsis": "Nueva sinopsis"})
    assert aplicados == []
    assert proyecto["version_elegida"] is None
    assert not pu.validar_paso_completo({"version_elegida": {"sinopsis": "Solo sinopsis"}}, "historia")



def test_hook_categorias_unificadas() -> None:
    """constants, llm.validators, historia y pasos_inicio usan las mismas hook_categoria válidas."""
    import sys
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    from constants import HOOK_CATEGORIAS_VALIDAS
    from llm.validators import HOOK_CATEGORIAS_VALIDAS as VAL_CATS

    assert set(HOOK_CATEGORIAS_VALIDAS) == set(VAL_CATS)
    hist_src = (SRC / "historia.py").read_text(encoding="utf-8")
    assert "list(HOOK_CATEGORIAS_VALIDAS)" in hist_src
    inicio_src = (SRC / "ui" / "pasos_inicio.py").read_text(encoding="utf-8")
    assert "list(HOOK_CATEGORIAS_VALIDAS)" in inicio_src
