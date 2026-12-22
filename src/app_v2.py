"""

app_v2.py -- Interfaz Streamlit V2 para TikTok AI Kit (Pasos 0, 1 y 2).

Flujo guiado de 8 pasos según docs/SPEC_UI_V2.md:

  Paso 0 (Inicio) -> Paso 1 (Estilo) -> Paso 2 (Historia) -> [Pasos 3-8]

Ejecución:

    cd C:\\ProyectoTikTok

    .\\.venv\\Scripts\\streamlit run src\\app_v2.py --server.port 8502

"""

from __future__ import annotations

# Configurar imports compartidos ANTES de otros imports locales
import sys
from pathlib import Path as _PathForSetup
_SRC_DIR_SETUP = _PathForSetup(__file__).resolve().parent
if str(_SRC_DIR_SETUP) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR_SETUP))

from shared_imports import setup_imports
setup_imports()

# Configurar logging estructurado (Fase 4 - A3)
import os
from logging_config import setup_logging
logger = setup_logging("streamlit", level=os.getenv("LOG_LEVEL", "INFO"))

import copy

import html

import json

import os

import re

import subprocess

import time

from datetime import datetime

from pathlib import Path

from typing import Any, Callable, Literal, Optional

import streamlit as st

from pydantic import ValidationError

# ---------------------------------------------------------------------------
# Módulos separados (refactor: lógica extraída de app_v2.py)
# ---------------------------------------------------------------------------
from session_store import (  # noqa: E402
    crear_proyecto_nuevo,
    _guardar_sesion_sqlite,
    guardar_sesion_proyecto,
    cargar_sesion_proyecto,
    listar_sesiones_guardadas,
    _sincronizar_pasos_completos,
    cargar_catalogo_estilos,
    guardar_archivo_subido,
    listar_videos_disponibles,
)


@st.cache_data(ttl=120, show_spinner=False)
def _listar_sesiones_cacheado() -> list:
    """Lista de sesiones con caché de 2 min -- evita N+1 llamadas a R2 en cada rerun."""
    return listar_sesiones_guardadas()


def _guardar_safe(proyecto: dict) -> None:
    """Guarda la sesión y muestra un aviso en la UI si falla R2 o el disco."""
    try:
        _listar_sesiones_cacheado.clear()  # invalida la lista al guardar
    except Exception:
        pass  # en tests (AppTest sin ScriptRunContext) el clear puede fallar
    import warnings
    with warnings.catch_warnings(record=True) as _warns:
        warnings.simplefilter("always")
        try:
            guardar_sesion_proyecto(proyecto)
        except Exception as _exc:
            st.warning(f"⚠️ No se pudo guardar la sesión: {_exc}")
            return
    for w in _warns:
        if issubclass(w.category, RuntimeWarning):
            st.warning(f"⚠️ R2 no disponible. Sesión guardada localmente como respaldo.")
from pipeline_utils import (  # noqa: E402
    validar_paso_completo,
    marcar_paso_completo,
    paso_desbloqueado,
    aplanar_estilos_regulares,
    obtener_estilo_personalizado,
    buscar_imagen_estilo,
    parsear_linea_pipeline,
    construir_comando_run,
    _normalizar_personaje_checkpoint,
    leer_checkpoint,
    obtener_resultado_bd,
    obtener_historial_runs,
    _entorno_subproceso,
    _formatear_mmss,
    _parsear_mmss,
    obtener_duracion_video_s,
    obtener_o_extraer_frames,
    asociar_encuadre_a_frame,
    limpiar_y_parsear_json_gemini,
    construir_ficha_desde_pipeline,
    _normalizar_version_dict,
)
from schemas_v2 import (  # noqa: E402
    FichaMaestraGemini,
    FichaPersonajeGemini,
    FichaAudioGemini,
    FichaPlanoGemini,
    PersonajeVersion,
    VersionHistoria,
    SCHEMA_3_VERSIONES_OLLAMA,
    _build_version_item_schema,
    _RE_RUN_ID,
    _RE_STEP,
    _RE_SUBSTAGE,
    _STEP_PROGRESS,
    _SUBSTAGE_INFO,
)
from constants import (  # noqa: E402
    get_input_videos_dir,
    get_preprocessed_dir,
    get_checkpoints_dir,
    get_sessions_dir,
    get_db_path,
    ROOT_DIR,
    DATA_DIR,
    CHECKPOINTS_DIR,
    MAIN_SCRIPT,
    PASOS_FLUJO,
    PASOS_IDS,
    MODOS_INFO,
    ESTILOS_NARRATIVOS,
    PLAN_OPCIONES,
    DURACION_MIN_S,
    DURACION_MAX_S,
    DURACION_DEFAULT_S,
    OLLAMA_TIMEOUT_S,
    FFMPEG_BIN,
    FFPROBE_BIN,
    MAX_FRAMES_GEMINI,
    HOOK_CATEGORIAS_VALIDAS,
    ROLES_VALIDOS,
    VIDEO_EXTENSIONS,
    IMAGE_EXTENSIONS,
    ESTILOS_CATALOGO_PATH,
    ESTILOS_PREVIEW_DIRS,
    _CATEGORIA_PALETAS,
    _ESTILO_ICONOS,
    GEMINI_EXTRACTION_PROMPT,
)
from historia import (  # noqa: E402
    _construir_prompt_3_versiones,
    generar_3_versiones_ollama,
    sintetizar_versiones_base_desde_ficha,
    ensamblar_prompt_escenario,
)
from pasos_llm import (  # noqa: E402
    _valor_a_texto,
    SCHEMA_DESGLOSE, _normalizar_desglose, _construir_prompt_desglose,
    generar_desglose_ollama, revisar_desglose_ollama,
    SCHEMA_PERSONAJES, ensamblar_prompt_personaje,
    _normalizar_personajes_resultado, generar_personajes_ollama,
    SCHEMA_ESCENARIOS_ENRIQUECIDOS, enriquecer_escenarios_ollama, extraer_escenarios_unicos,
)
from produccion import (  # noqa: E402
    SCHEMA_PROMPTS_ANIMACION, enriquecer_prompts_animacion_ollama,
    ensamblar_prompt_plano, construir_planos_con_prompts,
    SCHEMA_TITULOS, generar_titulos_ollama, generar_guion_md,
)


from ui.theme import (  # noqa: E402
    md_html,
    banner_de_paso,
    inyectar_tema,
    limpiar_claves_ui_sesion as _limpiar_claves_ui_sesion,
    render_chips_html as _render_chips_html,
)


from ui import sidebar as _ui_sidebar  # noqa: E402


from ui.pasos_inicio import (  # noqa: E402
    _render_paso_0_inicio,
    _render_paso_1_estilo,
    _render_paso_2_historia,
)


from ui.pasos_produccion import (  # noqa: E402
    _render_paso_3_desglose,
    _render_paso_4_personajes,
    _render_paso_5_escenarios,
    _render_paso_6_animacion,
    _render_paso_7_titulo_portada,
    _render_paso_8_publicacion,
)



def _render_barra_progreso(proyecto: dict[str, Any]) -> None:

    """

    Barra superior con los pasos del flujo (diseño A+B):

    - Paso actual con dot degradado azul-violeta

    - Completados con ✓ verde

    - Bloqueados atenuados

    """

    paso_actual = proyecto.get("paso_actual") or "inicio"

    completos = set(proyecto.get("pasos_completos") or [])

    cols = st.columns(len(PASOS_FLUJO), gap="small")

    for col, paso in zip(cols, PASOS_FLUJO):

        pid = paso["id"]

        es_actual = pid == paso_actual

        es_completo = pid in completos and validar_paso_completo(proyecto, pid)

        desbloqueado = paso_desbloqueado(proyecto, pid)

        if es_actual and es_completo:

            cls = "k-nav k-nav--done"

            num_txt = "✓"

            estado_txt = "Listo"

        elif es_actual:

            cls = "k-nav k-nav--active"

            num_txt = str(paso["numero"])

            estado_txt = "En curso"

        elif es_completo:

            cls = "k-nav k-nav--done"

            num_txt = "✓"

            estado_txt = "Listo"

        elif desbloqueado:

            cls = "k-nav"

            num_txt = str(paso["numero"])

            estado_txt = "Disponible"

        else:

            cls = "k-nav k-nav--pend"

            num_txt = str(paso["numero"])

            estado_txt = "🔒"

        etiqueta = str(paso["corto"]).split(". ", 1)[-1] if ". " in str(paso["corto"]) else paso["nombre"]

        # Estilos por clases (.k-nav*, definidas en ui/theme.py): st.markdown
        # NO usa shadow DOM, el CSS global sí aplica (igual que .k-banner).
        etiqueta_html = html.escape(etiqueta)
        with col:
            st.markdown(
                f'<div class="{cls}">'
                f'<div class="k-nav__num">{num_txt}</div>'
                f'<div class="k-nav__label">{etiqueta_html}</div>'
                f'<div class="k-nav__estado">{estado_txt}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            if st.button(

                "Ir" if not es_actual else "Aquí",

                key=f"nav_paso_{pid}",

                disabled=(not desbloqueado or es_actual),

                use_container_width=True,

                type="secondary",

                help=paso["nombre"],

            ):

                proyecto["paso_actual"] = pid

                _guardar_safe(proyecto)

                st.rerun()

    st.divider()

# ---------------------------------------------------------------------------

# Sidebar: estado y reanudación de sesión

# ---------------------------------------------------------------------------

def _render_sidebar(proyecto: dict[str, Any]) -> None:

    """Adaptador: delega el panel lateral en ui.sidebar con acciones de sesión."""

    def _nuevo_guardado() -> dict[str, Any]:

        nuevo = crear_proyecto_nuevo()

        _guardar_safe(nuevo)  # _guardar_safe ya invalida _listar_sesiones_cacheado

        return nuevo

    _ui_sidebar.render_sidebar(

        proyecto,

        on_nuevo=_nuevo_guardado,

        on_cargar=cargar_sesion_proyecto,

        listar_sesiones=_listar_sesiones_cacheado,

        sincronizar=_sincronizar_pasos_completos,

        total_pasos=len(PASOS_FLUJO),

    )


def _render_paso_pendiente(proyecto: dict[str, Any]) -> None:

    paso_id = proyecto.get("paso_actual") or "inicio"

    st.header(f"Paso desconocido · {paso_id}")

    if st.button("⬅️ Volver a Inicio", key="btn_volver_inicio"):

        proyecto["paso_actual"] = "inicio"

        _guardar_safe(proyecto)

        st.rerun()

# ---------------------------------------------------------------------------

# Punto de entrada principal

# ---------------------------------------------------------------------------

def main() -> None:

    """Punto de entrada de la interfaz Streamlit V2."""
    
    logger.info("streamlit_app_started")

    st.set_page_config(page_title="TikTok AI Kit V2", layout="wide")

    inyectar_tema()

    st.title("TikTok AI Kit · Estudio V2")

    if "proyecto" not in st.session_state or not isinstance(st.session_state["proyecto"], dict):

        logger.info("creating_new_project")
        proyecto = crear_proyecto_nuevo()

        st.session_state["proyecto"] = proyecto
        logger.info(
            "project_created",
            session_id=proyecto.get("session_id"),
            modo=proyecto.get("modo")
        )

        _guardar_safe(proyecto)

    else:

        proyecto = st.session_state["proyecto"]

        _sincronizar_pasos_completos(proyecto)

    _render_sidebar(proyecto)

    _render_barra_progreso(proyecto)

    paso_actual = proyecto.get("paso_actual") or "inicio"

    banner_de_paso(paso_actual)


    _sid_cont = str(proyecto.get("session_id") or "default")
    with st.container(key=f"paso_container_{_sid_cont}_{paso_actual}"):
        if paso_actual == "inicio":
            _render_paso_0_inicio(proyecto)
        elif paso_actual == "estilo":
            _render_paso_1_estilo(proyecto)
        elif paso_actual == "historia":
            _render_paso_2_historia(proyecto)
        elif paso_actual == "desglose":
            _render_paso_3_desglose(proyecto)
        elif paso_actual == "personajes":
            _render_paso_4_personajes(proyecto)
        elif paso_actual == "escenarios":
            _render_paso_5_escenarios(proyecto)
        elif paso_actual == "animacion":
            _render_paso_6_animacion(proyecto)
        elif paso_actual == "titulo_portada":
            _render_paso_7_titulo_portada(proyecto)
        elif paso_actual == "publicacion":
            _render_paso_8_publicacion(proyecto)
        else:
            _render_paso_pendiente(proyecto)

if __name__ == "__main__":

    main()

