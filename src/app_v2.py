"""

app_v2.py -- Interfaz Streamlit V2 para TikTok AI Kit (Pasos 0, 1 y 2).

Flujo guiado de 8 pasos según docs/SPEC_UI_V2.md:

  Paso 0 (Inicio) -> Paso 1 (Estilo) -> Paso 2 (Historia) -> [Pasos 3-8]

Ejecución:

    cd C:\\ProyectoTikTok

    .\\.venv\\Scripts\\streamlit run src\\app_v2.py --server.port 8502

"""

from __future__ import annotations

# src/ en sys.path ANTES de los imports locales
import sys

from pathlib import Path as _PathForSys

_SRC_DIR = _PathForSys(__file__).resolve().parent

if str(_SRC_DIR) not in sys.path:

    sys.path.insert(0, str(_SRC_DIR))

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
    copiar_al_portapapeles,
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
    SCHEMA_DESGLOSE, _normalizar_desglose, _construir_prompt_desglose,
    generar_desglose_ollama, revisar_desglose_ollama,
    SCHEMA_PERSONAJES, ensamblar_prompt_personaje, _valor_a_texto,
    _normalizar_personajes_resultado, generar_personajes_ollama,
    SCHEMA_ESCENARIOS_ENRIQUECIDOS, enriquecer_escenarios_ollama, extraer_escenarios_unicos,
)
from produccion import (  # noqa: E402
    SCHEMA_PROMPTS_ANIMACION, enriquecer_prompts_animacion_ollama,
    ensamblar_prompt_plano, construir_planos_con_prompts,
    SCHEMA_TITULOS, generar_titulos_ollama, generar_guion_md, generar_zip_kit,
)


from ui.theme import (  # noqa: E402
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



def _render_barra_progreso(proyecto: dict[str, Any]) -> None:

    """

    Barra superior con los pasos del flujo:

    - Paso actual en azul

    - Completados en verde (✅)

    - Bloqueados en gris

    """

    paso_actual = proyecto.get("paso_actual") or "inicio"

    completos = set(proyecto.get("pasos_completos") or [])

    cols = st.columns(len(PASOS_FLUJO))

    for col, paso in zip(cols, PASOS_FLUJO):

        pid = paso["id"]

        es_actual = pid == paso_actual

        es_completo = pid in completos and validar_paso_completo(proyecto, pid)

        desbloqueado = paso_desbloqueado(proyecto, pid)

        if es_actual:

            borde = "#2563EB"

            fondo = "rgba(37, 99, 235, 0.14)"

            color_txt = "#2563EB"

            estado_txt = "🔵 En curso" if not es_completo else "✅ Listo"

        elif es_completo:

            borde = "#16A34A"

            fondo = "rgba(22, 163, 74, 0.13)"

            color_txt = "#16A34A"

            estado_txt = "✅ Listo"

        elif desbloqueado:

            borde = "#60A5FA"

            fondo = "rgba(96, 165, 250, 0.08)"

            color_txt = "#3B82F6"

            estado_txt = "Disponible"

        else:

            borde = "rgba(156, 163, 175, 0.45)"

            fondo = "rgba(156, 163, 175, 0.08)"

            color_txt = "#6B7280"

            estado_txt = "🔒 Bloqueado"

        with col:

            st.markdown(

                f"""

                <div style="border:2px solid {borde}; background:{fondo}; border-radius:10px; padding:6px 4px; text-align:center; margin-bottom:4px;">

                    <div style="font-size:12px;font-weight:700;color:{color_txt};white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">

                        {html.escape(paso['corto'])}

                    </div>

                    <div style="font-size:11px;color:{color_txt};margin-top:2px;">

                        {estado_txt}

                    </div>

                </div>

                """,

                unsafe_allow_html=True,

            )

            if st.button(

                "Ir" if not es_actual else "Aquí",

                key=f"nav_paso_{pid}",

                disabled=(not desbloqueado or es_actual),

                use_container_width=True,

                type="primary" if es_actual else "secondary",

                help=paso["nombre"],

            ):

                proyecto["paso_actual"] = pid

                guardar_sesion_proyecto(proyecto)

                st.rerun()

    st.divider()

# ---------------------------------------------------------------------------

# Sidebar: estado y reanudación de sesión

# ---------------------------------------------------------------------------

def _render_sidebar(proyecto: dict[str, Any]) -> None:

    """Adaptador: delega el panel lateral en ui.sidebar con acciones de sesión."""

    def _nuevo_guardado() -> dict[str, Any]:

        nuevo = crear_proyecto_nuevo()

        guardar_sesion_proyecto(nuevo)

        return nuevo

    _ui_sidebar.render_sidebar(

        proyecto,

        on_nuevo=_nuevo_guardado,

        on_cargar=cargar_sesion_proyecto,

        listar_sesiones=listar_sesiones_guardadas,

        sincronizar=_sincronizar_pasos_completos,

        total_pasos=len(PASOS_FLUJO),

    )


def _limpiar_claves_widgets_prefijo(prefijo: str) -> None:

    """Elimina claves de widgets en `st.session_state` para refrescar su `value`."""

    for clave in list(st.session_state.keys()):

        if clave.startswith(prefijo):

            st.session_state.pop(clave, None)





def _seleccionar_hook_p3(proyecto: dict[str, Any], hk: dict[str, Any], sid: str) -> None:

    """Callback pre-render para elegir hook y actualizar Escena 1 sin rerun extra."""

    breakdown = proyecto.get("breakdown")

    if isinstance(breakdown, dict):

        breakdown["selected_hook_id"] = hk.get("id")

        if breakdown.get("scenes"):

            breakdown["scenes"][0]["dialogues"] = copy.deepcopy(hk.get("dialogues") or [])

        proyecto["breakdown"] = breakdown

        proyecto["breakdown_editado"] = True

        marcar_paso_completo(proyecto, "desglose")

        guardar_sesion_proyecto(proyecto)

        _limpiar_claves_widgets_prefijo(f"p3_dlg_{sid}_0_")

        st.session_state["p3_hook_actualizado_aviso"] = True

def _ir_a_paso(proyecto: dict[str, Any], destino: str) -> None:

    """Callback de transición limpia de paso antes del render."""

    proyecto["paso_actual"] = destino

    guardar_sesion_proyecto(proyecto)

def _render_paso_3_desglose(proyecto: dict[str, Any]) -> None:

    sid = proyecto["session_id"]

    err_key = f"p3_error_{sid}"

    col_tit, col_reg = st.columns([4, 1])

    with col_tit:

        st.header("Paso 3 · Desglose")

        st.caption("Personajes, selector de hook de Escena 1 y guion escena por escena.")

    with col_reg:

        st.write("")

        regenerar_click = st.button(

            "🔄 Regenerar",

            key=f"p3_regenerar_{sid}",

            use_container_width=True,

        )

    if regenerar_click or (not proyecto.get("breakdown") and not st.session_state.get(err_key)):

        with st.status("Generando desglose escena por escena con IA…", expanded=True) as status:

            try:

                breakdown_dict = generar_desglose_ollama(proyecto)

                proyecto["breakdown"] = breakdown_dict

                proyecto["breakdown_editado"] = False

                marcar_paso_completo(proyecto, "desglose")

                guardar_sesion_proyecto(proyecto)

                st.session_state.pop(err_key, None)

                _limpiar_claves_widgets_prefijo(f"p3_dlg_{sid}_")

                _limpiar_claves_widgets_prefijo(f"p3_cta_toggle_{sid}")

                status.update(label="✅ Desglose generado", state="complete", expanded=False)

            except Exception as exc:  # noqa: BLE001

                st.session_state[err_key] = str(exc)

                status.update(label="❌ Error al generar desglose", state="error", expanded=True)

    if st.session_state.get(err_key) and not proyecto.get("breakdown"):

        st.error(f"No se pudo generar el desglose: {st.session_state[err_key]}")

        if st.button("🔄 Reintentar generación", type="primary", key=f"p3_retry_{sid}"):

            st.session_state.pop(err_key, None)

            st.rerun()

        return

    breakdown = proyecto.get("breakdown")

    if not isinstance(breakdown, dict) or not breakdown.get("scenes"):

        st.warning("No hay un desglose disponible todavía.")

        return

    if st.session_state.get(err_key):

        st.error(f"Error al regenerar: {st.session_state.pop(err_key)}")

    # --- Bloque 1: Tus personajes ---

    st.subheader("1. Tus personajes")

    chars = breakdown.get("characters") or []

    char_map = {c.get("id", ""): c for c in chars}

    for inicio in range(0, len(chars), 4):

        fila = chars[inicio : inicio + 4]

        cols_c = st.columns(len(fila))

        for col, ch in zip(cols_c, fila):

            with col:

                with st.container(border=True):

                    st.markdown(f"### {ch.get('nombre', 'Personaje')}")

                    st.markdown(

                        _render_chips_html([str(ch.get("rasgo") or "")], acento="#F59E0B"),

                        unsafe_allow_html=True,

                    )

                    st.caption(

                        f"**ID:** `{ch.get('id', '')}` · **Rol:** {ch.get('rol', '')} · "

                        f"**Edad:** {ch.get('edad_aparente', '—')}"

                    )

    st.info("💡 ¿Cambiar fruta, rol o añadir personaje? Escríbelo en la caja de correcciones al final.")

    # --- Bloque 2: Selector de HOOK ---

    st.subheader("2. Selector de HOOK (Escena 1)")

    if st.session_state.pop("p3_hook_actualizado_aviso", False):

        st.success("Se actualizó el diálogo de la Escena 1.")

    hooks = breakdown.get("hooks") or []

    selected_hook_id = breakdown.get("selected_hook_id")

    if hooks:

        cols_h = st.columns(len(hooks))

        for col, hk in zip(cols_h, hooks):

            es_hk = hk.get("id") == selected_hook_id

            borde = "#2563EB" if es_hk else "rgba(156, 163, 175, 0.45)"

            fondo = "rgba(37, 99, 235, 0.10)" if es_hk else "transparent"

            cat_esc = html.escape(str(hk.get("categoria") or "Hook"))

            prev_esc = html.escape(str(hk.get("texto_preview") or ""))

            with col:

                st.markdown(

                    f"""

                    <div style="border:2px solid {borde}; background:{fondo}; border-radius:10px; padding:12px; min-height:115px; margin-bottom:6px;">

                        <div style="font-weight:700;font-size:14px;color:{'#2563EB' if es_hk else 'inherit'};">

                            {cat_esc} {"✅" if es_hk else ""}

                        </div>

                        <div style="font-size:13px;margin-top:6px;">{prev_esc}</div>

                    </div>

                    """,

                    unsafe_allow_html=True,

                )

                st.button(

                    "✅ Elegido" if es_hk else "Elegir",

                    key=f"p3_btn_hook_{sid}_{hk.get('id')}",

                    type="primary" if es_hk else "secondary",

                    on_click=_seleccionar_hook_p3,

                    args=(proyecto, hk, sid),

                    use_container_width=True,

                )

    # --- Bloque 3: Tarjetas de escena ---

    st.subheader("3. Tarjetas de escena")

    scenes = breakdown.get("scenes") or []

    hubo_cambio_dialogo = False

    for i, sc in enumerate(scenes):

        titulo_exp = f"ESCENA {sc.get('id', i + 1)} → {sc.get('titulo', '')} → {sc.get('duration_sec', 8)}s"

        with st.expander(titulo_exp, expanded=(i == 0)):

            presentes = sc.get("characters_present") or []

            etiquetas_presentes = [

                f"{cid} ({char_map[cid]['nombre']})" if cid in char_map else str(cid)

                for cid in presentes

            ]

            if etiquetas_presentes:

                st.markdown(

                    _render_chips_html(etiquetas_presentes, acento="#10B981"),

                    unsafe_allow_html=True,

                )

            st.caption(

                f"Encuadre: **{sc.get('encuadre', 'plano medio')}** · "

                f"Escenario: **{sc.get('escenario', '—')}**"

            )

            st.write(sc.get("action") or "")

            dialogues = sc.get("dialogues") or []

            for j, dlg in enumerate(dialogues):

                char_id = str(dlg.get("character_id") or "P1")

                nuevo_txt = st.text_area(

                    f"{char_id}:",

                    value=str(dlg.get("text") or ""),

                    height=75,

                    key=f"p3_dlg_{sid}_{i}_{j}",

                )

                if nuevo_txt != dlg.get("text"):

                    proyecto["breakdown"]["scenes"][i]["dialogues"][j]["text"] = nuevo_txt

                    hubo_cambio_dialogo = True

    if hubo_cambio_dialogo:

        proyecto["breakdown_editado"] = True

        guardar_sesion_proyecto(proyecto)

    # --- Bloque 4: Cierre ---

    st.subheader("4. Cierre y secuencia")

    cta_actual = bool(breakdown.get("has_cta", True))

    cta_nuevo = st.toggle(

        "¿Tiene llamado a la acción al final?",

        value=cta_actual,

        key=f"p3_cta_toggle_{sid}",

    )

    if cta_nuevo != cta_actual:

        proyecto["breakdown"]["has_cta"] = cta_nuevo

        proyecto["breakdown_editado"] = True

        guardar_sesion_proyecto(proyecto)

    total_seconds = sum(int(s.get("duration_sec") or 0) for s in scenes)

    secuencia_txt = " → ".join(f"Escena {s.get('id', idx + 1)}" for idx, s in enumerate(scenes))

    breakdown["total_seconds"] = total_seconds

    breakdown["sequence_summary"] = secuencia_txt

    st.info(f"🎬 **{secuencia_txt}** · **{total_seconds}s total**")

    correcciones = st.text_area(

        "¿Algo que corregir?",

        placeholder="Ej. Cambia a P1 por una piña con gafas, o acorta la Escena 2.",

        height=90,

        key=f"p3_correcciones_{sid}",

    )

    if st.button(

        "✏️ Revisar desglose",

        key=f"p3_btn_revisar_{sid}",

        disabled=not bool(correcciones.strip()),

    ):

        with st.status("Aplicando correcciones parciales con IA…", expanded=True) as status:

            try:

                revisado = revisar_desglose_ollama(breakdown, correcciones, proyecto)

                proyecto["breakdown"] = revisado

                proyecto["breakdown_editado"] = True

                marcar_paso_completo(proyecto, "desglose")

                guardar_sesion_proyecto(proyecto)

                st.session_state.pop(err_key, None)

                _limpiar_claves_widgets_prefijo(f"p3_dlg_{sid}_")

                _limpiar_claves_widgets_prefijo(f"p3_cta_toggle_{sid}")

                status.update(label="✅ Desglose actualizado", state="complete", expanded=False)

                st.rerun()

            except Exception as exc:  # noqa: BLE001

                status.update(label="❌ Error al revisar desglose", state="error", expanded=True)

                st.error(f"No se pudo revisar el desglose: {exc}")

    st.divider()

    col_g1, col_g2 = st.columns(2)

    with col_g1:

        if st.button("💾 Guardar desglose", key=f"p3_btn_guardar_{sid}", use_container_width=True):

            proyecto["breakdown"] = breakdown

            proyecto["breakdown_editado"] = True

            marcar_paso_completo(proyecto, "desglose")

            guardar_sesion_proyecto(proyecto)

            st.success("Desglose guardado correctamente.")

    with col_g2:

        st.button(

            "Continuar a Paso 4: Personajes →",

            type="primary",

            key=f"p3_btn_continuar_{sid}",

            disabled=not validar_paso_completo(proyecto, "desglose"),

            on_click=_ir_a_paso,

            args=(proyecto, "personajes"),

            use_container_width=True,

        )

# --- NUEVO PASO 4 ---

# Paso 4 · Personajes (Biblia visual y consistencia)

# ---------------------------------------------------------------------------






def _render_placeholder_visual(

    titulo: str,

    estilo_data: Optional[dict[str, Any]],

    icono: str = "🎬",

    altura_px: int = 190,

) -> None:

    """Dibuja un placeholder con el gradiente de color de la categoría del estilo."""

    categoria = str((estilo_data or {}).get("categoria") or "Realistas")

    c1, c2, _ = _CATEGORIA_PALETAS.get(categoria, ("#1F2937", "#3B82F6", "🎨"))

    titulo_esc = html.escape(titulo)

    cat_esc = html.escape(categoria)

    st.markdown(

        f"""

        <div style="height:{altura_px}px; border-radius:12px; background:linear-gradient(135deg, {c1} 0%, {c2} 100%); display:flex; flex-direction:column; align-items:center; justify-content:center; color:#FFFFFF; text-align:center; padding:12px; margin-bottom:8px; box-shadow:inset 0 0 0 1px rgba(255,255,255,0.18);">

            <div style="font-size:52px;line-height:1.1;">{icono}</div>

            <div style="font-weight:700;font-size:17px;margin-top:8px;">{titulo_esc}</div>

            <div style="font-size:11px;opacity:0.85;margin-top:2px;">{cat_esc}</div>

        </div>

        """,

        unsafe_allow_html=True,

    )

def _render_paso_4_personajes(proyecto: dict[str, Any]) -> None:

    sid = proyecto["session_id"]

    err_key = f"p4_error_{sid}"

    estilo_data = proyecto.get("estilo_data") or {}

    col_tit, col_reg = st.columns([4, 1])

    with col_tit:

        st.header("Paso 4 · Personajes")

        st.caption("Biblia visual de personajes con ancla de consistencia y prompt listo para copiar.")

    with col_reg:

        st.write("")

        regenerar_click = st.button(

            "🔄 Regenerar",

            key=f"p4_regenerar_{sid}",

            use_container_width=True,

        )

    tiene_datos = bool(proyecto.get("personajes_completos") or proyecto.get("personajes_borrador"))

    if regenerar_click or (not tiene_datos and not st.session_state.get(err_key)):

        with st.status("Generando fichas completas de personajes con IA…", expanded=True) as status:

            try:

                fichas, nota = generar_personajes_ollama(proyecto)

                proyecto["personajes_borrador"] = fichas

                if proyecto.get("personajes_completos"):

                    proyecto["personajes_completos"] = copy.deepcopy(fichas)

                proyecto["nota_coherencia_grupal"] = nota

                guardar_sesion_proyecto(proyecto)

                st.session_state.pop(err_key, None)

                _limpiar_claves_widgets_prefijo(f"p4_")

                status.update(label="✅ Fichas de personajes generadas", state="complete", expanded=False)

            except Exception as exc:  # noqa: BLE001

                st.session_state[err_key] = str(exc)

                status.update(label="❌ Error al generar personajes", state="error", expanded=True)

    if st.session_state.get(err_key) and not tiene_datos:

        st.error(f"No se pudieron generar los personajes: {st.session_state[err_key]}")

        if st.button("🔄 Reintentar generación", type="primary", key=f"p4_retry_{sid}"):

            st.session_state.pop(err_key, None)

            st.rerun()

        return

    lista = proyecto.get("personajes_completos") or proyecto.get("personajes_borrador") or []

    if not lista:

        st.warning("No hay personajes generados todavía.")

        return

    if st.session_state.get(err_key):

        st.error(f"Error al regenerar: {st.session_state.pop(err_key)}")

    icono_estilo = _ESTILO_ICONOS.get(str(estilo_data.get("id") or ""), "🎨")

    personajes_editados: list[dict[str, Any]] = []

    for idx, p in enumerate(lista):

        nombre = str(p.get("nombre") or f"Personaje {idx + 1}")

        rol = str(p.get("rol") or "protagonista")

        with st.expander(f"{nombre} · {rol}", expanded=True):

            col_izq, col_der = st.columns([1, 2])

            with col_izq:

                _render_placeholder_visual(nombre, estilo_data, icono=icono_estilo, altura_px=210)

                st.button(

                    "Generar imagen de referencia (próximamente)",

                    key=f"p4_btn_img_{sid}_{idx}",

                    disabled=True,

                    use_container_width=True,

                )

            with col_der:

                resumen = st.text_area(

                    "Resumen narrativo",

                    value=str(p.get("resumen_narrativo") or ""),

                    height=75,

                    key=f"p4_resumen_{sid}_{idx}",

                )

                apariencia = st.text_area(

                    "Apariencia física",

                    value=str(p.get("apariencia") or ""),

                    height=90,

                    key=f"p4_apariencia_{sid}_{idx}",

                )

                vestuario = st.text_area(

                    "Vestuario y accesorios",

                    value=str(p.get("vestuario") or ""),

                    height=80,

                    key=f"p4_vestuario_{sid}_{idx}",

                )

                expresiones = st.text_area(

                    "Expresiones y gestos",

                    value=str(p.get("expresiones") or ""),

                    height=80,

                    key=f"p4_expresiones_{sid}_{idx}",

                )

                ancla_prev = str(p.get("ancla_consistencia") or "")

                ancla = st.text_area(

                    "Ancla de consistencia (35-60 palabras)",

                    value=ancla_prev,

                    height=95,

                    key=f"p4_ancla_{sid}_{idx}",

                )

                reglas_txt = st.text_area(

                    "Reglas de continuidad",

                    value="\n".join(str(r) for r in (p.get("reglas_continuidad") or [])),

                    height=85,

                    key=f"p4_reglas_{sid}_{idx}",

                )

                # Si cambió ancla_consistencia, recalcular prompt_visual_final automáticamente

                prompt_key = f"p4_prompt_{sid}_{idx}"

                if ancla != ancla_prev:

                    prompt_calculado = ensamblar_prompt_personaje(ancla, estilo_data)

                    st.session_state[prompt_key] = prompt_calculado

                else:

                    prompt_calculado = str(

                        p.get("prompt_visual_final")

                        or ensamblar_prompt_personaje(ancla, estilo_data)

                    )

                col_pr, col_cp = st.columns([5, 1])

                with col_pr:

                    prompt_final = st.text_area(

                        "🎨 Prompt visual final (listo para copiar)",

                        value=prompt_calculado,

                        height=120,

                        key=prompt_key,

                    )

                with col_cp:

                    st.write("")

                    st.write("")

                    if st.button("📋 Copiar", key=f"p4_copy_{sid}_{idx}", use_container_width=True):

                        copiar_al_portapapeles(prompt_final)

                        st.session_state[f"p4_copied_{sid}_{idx}"] = True

                if st.session_state.pop(f"p4_copied_{sid}_{idx}", False):

                    st.success("Prompt copiado al portapapeles.")

                actualizado = dict(p)

                actualizado["resumen_narrativo"] = resumen

                actualizado["apariencia"] = apariencia

                actualizado["vestuario"] = vestuario

                actualizado["expresiones"] = expresiones

                actualizado["ancla_consistencia"] = ancla

                actualizado["reglas_continuidad"] = [

                    ln.strip() for ln in reglas_txt.splitlines() if ln.strip()

                ]

                actualizado["prompt_visual_final"] = prompt_final

                personajes_editados.append(actualizado)

    proyecto["personajes_borrador"] = personajes_editados

    if proyecto.get("personajes_completos"):

        proyecto["personajes_completos"] = copy.deepcopy(personajes_editados)

    nota_grup = str(proyecto.get("nota_coherencia_grupal") or "").strip()

    if nota_grup:

        st.info(f"🎯 **Nota de coherencia grupal:** {nota_grup}")

    st.divider()

    col_g1, col_g2 = st.columns(2)

    with col_g1:

        if st.button(

            "💾 Guardar personajes",

            type="primary",

            key=f"p4_btn_guardar_{sid}",

            use_container_width=True,

        ):

            proyecto["personajes_completos"] = copy.deepcopy(personajes_editados)

            proyecto["personajes_editados"] = True

            marcar_paso_completo(proyecto, "personajes")

            guardar_sesion_proyecto(proyecto)

            st.success("Personajes guardados correctamente.")

            st.rerun()

    with col_g2:

        st.button(

            "Continuar a Paso 5: Escenarios →",

            type="primary" if validar_paso_completo(proyecto, "personajes") else "secondary",

            key=f"p4_btn_continuar_{sid}",

            disabled=not validar_paso_completo(proyecto, "personajes"),

            on_click=_ir_a_paso,

            args=(proyecto, "escenarios"),

            use_container_width=True,

        )

# --- NUEVO PASO 5 ---

# Paso 5 · Escenarios (Extracción sin LLM + prompts ensamblados)

# ---------------------------------------------------------------------------




def _render_paso_5_escenarios(proyecto: dict[str, Any]) -> None:

    sid = proyecto["session_id"]

    estilo_data = proyecto.get("estilo_data") or {}

    scenes = (proyecto.get("breakdown") or {}).get("scenes") or []

    col_tit, col_reg = st.columns([4, 1])

    with col_tit:

        st.header("Paso 5 · Escenarios")

        st.caption("Escenarios únicos extraídos automáticamente del desglose.")

    with col_reg:

        st.write("")

        regenerar_click = st.button(

            "🔄 Regenerar",

            key=f"p5_regenerar_{sid}",

            use_container_width=True,

        )

    tiene_esc = bool(proyecto.get("escenarios") or proyecto.get("escenarios_borrador"))

    if regenerar_click or not tiene_esc:

        extraidos = extraer_escenarios_unicos(scenes, estilo_data=estilo_data)

        if regenerar_click:

            with st.status("✨ Enriqueciendo escenarios con IA", expanded=True) as status_esc:

                try:

                    extraidos = enriquecer_escenarios_ollama(

                        extraidos, estilo_data=estilo_data,

                        idioma=str(proyecto.get("idioma") or "es-419"),

                    )

                    status_esc.update(label="✨ Escenarios enriquecidos", state="complete", expanded=False)

                except Exception as exc_esc:  # noqa: BLE001

                    status_esc.update(label=f"⚠️ Usando extracción básica ({exc_esc})", state="error", expanded=False)

        proyecto["escenarios_borrador"] = extraidos

        if regenerar_click and proyecto.get("escenarios"):

            proyecto["escenarios"] = copy.deepcopy(extraidos)

        guardar_sesion_proyecto(proyecto)

        _limpiar_claves_widgets_prefijo(f"p5_desc_{sid}_")

        _limpiar_claves_widgets_prefijo(f"p5_prompt_{sid}_")

        if regenerar_click:

            st.rerun()

    lista_esc = proyecto.get("escenarios") or proyecto.get("escenarios_borrador") or []

    if not lista_esc:

        st.warning("No se encontraron escenarios en el desglose.")

        return

    escenarios_editados: list[dict[str, Any]] = []

    for idx, esc in enumerate(lista_esc):

        nombre_esc = str(esc.get("nombre") or f"Escenario {idx + 1}")

        with st.container(border=True):

            col_izq, col_der = st.columns([1, 2])

            with col_izq:

                _render_placeholder_visual(nombre_esc, estilo_data, icono="🎬", altura_px=195)

                st.button(

                    "Generar imagen de referencia (próximamente)",

                    key=f"p5_btn_img_{sid}_{idx}",

                    disabled=True,

                    use_container_width=True,

                )

            with col_der:

                st.subheader(f"{esc.get('id', f'E{idx + 1}')} → {nombre_esc}")

                planos_tags = [f"Escena {pid}" for pid in (esc.get("planos_que_lo_usan") or [])]

                if planos_tags:

                    st.markdown(

                        _render_chips_html(planos_tags, acento="#2563EB"),

                        unsafe_allow_html=True,

                    )

                desc_prev = str(esc.get("descripcion_visual") or "")

                desc_nueva = st.text_area(

                    "Descripción visual",

                    value=desc_prev,

                    height=95,

                    key=f"p5_desc_{sid}_{idx}",

                )

                prompt_key = f"p5_prompt_{sid}_{idx}"

                if desc_nueva != desc_prev:

                    prompt_calc = ensamblar_prompt_escenario(desc_nueva, estilo_data)

                    st.session_state[prompt_key] = prompt_calc

                else:

                    prompt_calc = str(

                        esc.get("prompt_visual_final")

                        or ensamblar_prompt_escenario(desc_nueva, estilo_data)

                    )

                col_pr, col_cp = st.columns([5, 1])

                with col_pr:

                    prompt_final = st.text_area(

                        "🎨 Prompt visual final",

                        value=prompt_calc,

                        height=100,

                        key=prompt_key,

                    )

                with col_cp:

                    st.write("")

                    st.write("")

                    if st.button("📋 Copiar", key=f"p5_copy_{sid}_{idx}", use_container_width=True):

                        copiar_al_portapapeles(prompt_final)

                        st.session_state[f"p5_copied_{sid}_{idx}"] = True

                if st.session_state.pop(f"p5_copied_{sid}_{idx}", False):

                    st.success("Prompt copiado al portapapeles.")

                actualizado = dict(esc)

                actualizado["descripcion_visual"] = desc_nueva

                actualizado["prompt_visual_final"] = prompt_final

                escenarios_editados.append(actualizado)

    proyecto["escenarios_borrador"] = escenarios_editados

    if proyecto.get("escenarios"):

        proyecto["escenarios"] = copy.deepcopy(escenarios_editados)

    st.divider()

    col_g1, col_g2 = st.columns(2)

    with col_g1:

        if st.button(

            "💾 Guardar escenarios",

            type="primary",

            key=f"p5_btn_guardar_{sid}",

            use_container_width=True,

        ):

            proyecto["escenarios"] = copy.deepcopy(escenarios_editados)

            marcar_paso_completo(proyecto, "escenarios")

            guardar_sesion_proyecto(proyecto)

            st.success("Escenarios guardados correctamente.")

            st.rerun()

    with col_g2:

        st.button(

            "Continuar a Paso 6: Animación →",

            type="primary" if validar_paso_completo(proyecto, "escenarios") else "secondary",

            key=f"p5_btn_continuar_{sid}",

            disabled=not validar_paso_completo(proyecto, "escenarios"),

            on_click=_ir_a_paso,

            args=(proyecto, "animacion"),

            use_container_width=True,

        )

# --- NUEVO PASO 6 ---

# Paso 6 · Animación (Ensamblado local + enriquecimiento de prompts con Ollama)

# ---------------------------------------------------------------------------





def _buscar_frame_mas_cercano(

    proyecto: dict[str, Any],

    inicio_s: float,

    duracion_total_s: float,

) -> Optional[Path]:

    """Busca en `data/preprocessed/<video_stem>/frames/frame_NNNN.jpg` el frame más cercano a `inicio_s`."""

    video_ref = proyecto.get("video_referencia")

    if not video_ref:

        return None

    stem = Path(str(video_ref)).stem

    carpeta = get_preprocessed_dir() / stem / "frames"

    if not carpeta.is_dir():

        carpeta = get_preprocessed_dir() / stem / "frames_gemini"

    if not carpeta.is_dir():

        return None

    archivos = sorted(carpeta.glob("frame_*.jpg"))

    if not archivos:

        return None

    n = len(archivos)

    cache_dur_key = f"p6_dur_{stem}"

    if cache_dur_key not in st.session_state:

        st.session_state[cache_dur_key] = obtener_duracion_video_s(Path(str(video_ref)))

    dur_video = float(st.session_state.get(cache_dur_key) or 0.0) or float(duracion_total_s or n * 1.5)

    mejor_path = archivos[0]

    mejor_dist = float("inf")

    for idx, img_path in enumerate(archivos, start=1):

        ts = dur_video * (idx - 0.5) / n

        dist = abs(ts - inicio_s)

        if dist < mejor_dist:

            mejor_dist = dist

            mejor_path = img_path

    return mejor_path

def _guardar_y_continuar_p6(proyecto: dict[str, Any]) -> None:

    """Sincroniza edits de planos desde `session_state` y avanza al Paso 7."""

    planos = proyecto.get("planos_con_prompts") or []

    for pl in planos:

        pid = pl.get("id")

        pkey = f"prompt_plano_{pid}"

        ekey = f"estado_plano_{pid}"

        if pkey in st.session_state:

            pl["prompt_completo"] = str(st.session_state[pkey])

        if ekey in st.session_state:

            pl["estado"] = str(st.session_state[ekey])

    proyecto["planos_con_prompts"] = planos

    marcar_paso_completo(proyecto, "animacion")

    proyecto["paso_actual"] = "titulo_portada"

    guardar_sesion_proyecto(proyecto)

def _render_paso_6_animacion(proyecto: dict[str, Any]) -> None:

    sid = proyecto["session_id"]

    estilo_data = proyecto.get("estilo_data") or {}

    scenes = (proyecto.get("breakdown") or {}).get("scenes") or []

    personajes = proyecto.get("personajes_completos") or []

    char_map = {str(p.get("id") or ""): p for p in personajes}

    col_tit, col_reg = st.columns([4, 1])

    with col_tit:

        st.header("Paso 6 · Animación")

        st.caption("Revisión plano por plano con prompts ensamblados desde personajes, escenario y estilo.")

    with col_reg:

        st.write("")

        reensamblar = st.button(

            "🔄 Reensamblar",

            key=f"p6_reensamblar_{sid}",

            use_container_width=True,

        )

    if reensamblar or not proyecto.get("planos_con_prompts"):

        planos_base = construir_planos_con_prompts(proyecto)

        if reensamblar:

            with st.status("✨ Enriqueciendo prompts de animación con IA", expanded=True) as status_p6:

                try:

                    planos_base = enriquecer_prompts_animacion_ollama(

                        planos_base, estilo_data=estilo_data,

                        idioma=str(proyecto.get("idioma") or "es-419"),

                    )

                    status_p6.update(label="✨ Prompts de animación enriquecidos", state="complete", expanded=False)

                except Exception as exc_p6:  # noqa: BLE001

                    status_p6.update(label=f"⚠️ Usando prompts básicos ({exc_p6})", state="error", expanded=False)

        proyecto["planos_con_prompts"] = planos_base

        marcar_paso_completo(proyecto, "animacion")

        guardar_sesion_proyecto(proyecto)

        _limpiar_claves_widgets_prefijo("prompt_plano_")

        _limpiar_claves_widgets_prefijo("estado_plano_")

        if reensamblar:

            st.rerun()

    planos = proyecto.get("planos_con_prompts") or []

    if not planos:

        st.warning("No hay escenas en el desglose para construir los planos.")

        return

    total_s_ref = sum(int(s.get("duration_sec") or 6) for s in scenes) or sum(

        int(pl.get("duracion_s") or 6) for pl in planos

    )

    acum_s = 0.0

    hubo_cambio = False

    for i, pl in enumerate(planos):

        pid = pl["id"]

        dur_s = int(pl.get("duracion_s") or 6)

        inicio_plano_s = acum_s

        acum_s += dur_s

        with st.expander(f"ESCENA {pid} → {pl.get('titulo', '')} → {dur_s}s", expanded=False):

            col_izq, col_der = st.columns([2, 3])

            with col_izq:

                frame_path = _buscar_frame_mas_cercano(proyecto, inicio_plano_s, float(total_s_ref))

                if frame_path is not None and frame_path.is_file():

                    st.image(str(frame_path), caption=f"Frame ref · Escena {pid}", use_column_width=True)

                else:

                    categoria = str(estilo_data.get("categoria") or "Realistas")

                    c1, c2, _ = _CATEGORIA_PALETAS.get(categoria, ("#1F2937", "#3B82F6", "🎨"))

                    st.markdown(

                        f"""

                        <div style="height:175px; border-radius:12px; background:linear-gradient(135deg, {c1} 0%, {c2} 100%); display:flex; flex-direction:column; align-items:center; justify-content:center; color:#FFFFFF; margin-bottom:8px; box-shadow:inset 0 0 0 1px rgba(255,255,255,0.18);">

                            <div style="font-size:46px;font-weight:800;line-height:1;">#{pid}</div>

                            <div style="font-size:12px;opacity:0.85;margin-top:6px;">ESCENA {pid}</div>

                        </div>

                        """,

                        unsafe_allow_html=True,

                    )

                presentes = [

                    f"{cid} ({char_map[cid]['nombre']})" if cid in char_map else str(cid)

                    for cid in (pl.get("characters_present") or [])

                ]

                if presentes:

                    st.markdown(

                        _render_chips_html(presentes, acento="#10B981"),

                        unsafe_allow_html=True,

                    )

                st.caption(f"Escenario: {pl.get('escenario', '—')}")

                st.caption(f"Encuadre: {pl.get('encuadre', '—')}")

            with col_der:

                nuevo_prompt = st.text_area(

                    "🎬 Prompt completo",

                    value=str(pl.get("prompt_completo") or ""),

                    height=160,

                    key=f"prompt_plano_{pid}",

                )

                if st.button("📋 Copiar", key=f"p6_copy_{sid}_{pid}"):

                    copiar_al_portapapeles(nuevo_prompt)

                    st.session_state[f"p6_copied_{sid}_{pid}"] = True

                if st.session_state.pop(f"p6_copied_{sid}_{pid}", False):

                    st.success("Prompt copiado al portapapeles.")

                if pl.get("director_notes"):

                    st.caption(f"🎥 Dirección: {pl['director_notes']}")

                estados_opts = ["pendiente", "generado", "aprobado"]

                estado_actual = str(pl.get("estado") or "pendiente")

                idx_est = estados_opts.index(estado_actual) if estado_actual in estados_opts else 0

                nuevo_estado = st.selectbox(

                    "Estado",

                    options=estados_opts,

                    index=idx_est,

                    key=f"estado_plano_{pid}",

                )

                st.button(

                    "🖼️ Generar imagen (próximamente)",

                    key=f"p6_btn_gen_{sid}_{pid}",

                    disabled=True,

                )

                if nuevo_prompt != pl.get("prompt_completo") or nuevo_estado != pl.get("estado"):

                    proyecto["planos_con_prompts"][i]["prompt_completo"] = nuevo_prompt

                    proyecto["planos_con_prompts"][i]["estado"] = nuevo_estado

                    hubo_cambio = True

    if hubo_cambio:

        guardar_sesion_proyecto(proyecto)

    st.divider()

    aprobados = sum(1 for p in planos if p.get("estado") == "aprobado")

    total_s = sum(int(p.get("duracion_s") or 0) for p in planos)

    c_m1, c_m2 = st.columns(2)

    c_m1.metric("Planos aprobados", f"{aprobados}/{len(planos)}")

    c_m2.metric("Duración total", f"{total_s}s")

    st.button(

        "Guardar y continuar →",

        type="primary",

        key=f"p6_btn_continuar_{sid}",

        on_click=_guardar_y_continuar_p6,

        args=(proyecto,),

        use_container_width=True,

    )

# --- NUEVO PASO 7 ---

# Paso 7 · Título y Portada

# ---------------------------------------------------------------------------



def _elegir_titulo_p7(proyecto: dict[str, Any], titulo_n: str) -> None:

    """Callback pre-render al elegir una de las 3 tarjetas de título."""

    proyecto["titulo_elegido"] = titulo_n

    st.session_state["titulo_editado"] = titulo_n

    marcar_paso_completo(proyecto, "titulo_portada")

    guardar_sesion_proyecto(proyecto)

def _guardar_y_continuar_p7(proyecto: dict[str, Any]) -> None:

    """Guarda título, descripción y hashtags desde `session_state` y avanza al Paso 8."""

    titulo = str(st.session_state.get("titulo_editado") or proyecto.get("titulo_elegido") or "").strip()

    if not titulo:

        st.session_state["p7_aviso_titulo_vacio"] = True

        return

    proyecto["titulo_elegido"] = titulo

    proyecto["descripcion_portada"] = str(st.session_state.get("desc_portada_input") or "").strip()

    proyecto["hashtags"] = [

        h.strip()

        for h in str(st.session_state.get("hashtags_input") or "").split("\n")

        if h.strip()

    ]

    marcar_paso_completo(proyecto, "titulo_portada")

    proyecto["paso_actual"] = "publicacion"

    guardar_sesion_proyecto(proyecto)

def _render_paso_7_titulo_portada(proyecto: dict[str, Any]) -> None:

    sid = proyecto["session_id"]

    err_key = f"p7_error_{sid}"

    col_tit, col_reg = st.columns([4, 1])

    with col_tit:

        st.header("Paso 7 · Título y Portada")

        st.caption("Elige o edita el título final, descripción de portada, hashtags y vista previa 9:16.")

    with col_reg:

        st.write("")

        regenerar_tit = st.button(

            "🔄 Regenerar",

            key=f"p7_regenerar_{sid}",

            use_container_width=True,

        )

    titulos_actuales = proyecto.get("l7a_titulos") or {}

    if not regenerar_tit and not titulos_actuales.get("titulo_1"):

        cp = leer_checkpoint(proyecto.get("run_id") or "")

        titulos_cp = cp.get("titulos") or {}

        if isinstance(titulos_cp, dict) and titulos_cp.get("titulo_1"):

            titulos_actuales = titulos_cp

            proyecto["l7a_titulos"] = titulos_actuales

            if not proyecto.get("descripcion_portada"):

                proyecto["descripcion_portada"] = str(titulos_cp.get("descripcion_portada") or "")

            if not proyecto.get("hashtags"):

                proyecto["hashtags"] = list(titulos_cp.get("hashtags") or [])

            guardar_sesion_proyecto(proyecto)

    if regenerar_tit or (not titulos_actuales.get("titulo_1") and not st.session_state.get(err_key)):

        with st.status("Generando opciones de título y portada con IA…", expanded=True) as status:

            try:

                nuevos_tit = generar_titulos_ollama(proyecto)

                proyecto["l7a_titulos"] = nuevos_tit

                if regenerar_tit or not proyecto.get("descripcion_portada"):

                    proyecto["descripcion_portada"] = nuevos_tit.get("descripcion_portada", "")

                    st.session_state["desc_portada_input"] = proyecto["descripcion_portada"]

                if regenerar_tit or not proyecto.get("hashtags"):

                    proyecto["hashtags"] = list(nuevos_tit.get("hashtags") or [])

                    st.session_state["hashtags_input"] = "\n".join(proyecto["hashtags"])

                guardar_sesion_proyecto(proyecto)

                st.session_state.pop(err_key, None)

                status.update(label="✅ Títulos generados", state="complete", expanded=False)

                titulos_actuales = nuevos_tit

            except Exception as exc:  # noqa: BLE001

                st.session_state[err_key] = str(exc)

                status.update(label="❌ Error al generar títulos", state="error", expanded=True)

    if st.session_state.get(err_key):

        st.warning(f"No se pudieron generar sugerencias automáticas ({st.session_state.pop(err_key)}). Puedes escribir tu título manualmente.")

    if st.session_state.pop("p7_aviso_titulo_vacio", False):

        st.error("Elige una opción o escribe un título antes de continuar.")

    col_izq, col_der = st.columns([55, 45])

    with col_izq:

        st.markdown("### Elige un título")

        titulo_elegido_actual = str(

            st.session_state.get("titulo_editado") or proyecto.get("titulo_elegido") or ""

        )

        opciones_tit = [

            str(titulos_actuales.get(k) or "").strip()

            for k in ("titulo_1", "titulo_2", "titulo_3")

            if str(titulos_actuales.get(k) or "").strip()

        ]

        for idx, titulo_n in enumerate(opciones_tit, start=1):

            es_sel = titulo_elegido_actual.strip() == titulo_n

            with st.container(border=True):

                if es_sel:

                    st.markdown(

                        "<div style='border:2px solid #2563EB;border-radius:8px;padding:6px 10px;background:rgba(37,99,235,0.10);margin-bottom:6px;color:#2563EB;font-weight:700;font-size:12px;'>✓ Título seleccionado</div>",

                        unsafe_allow_html=True,

                    )

                st.markdown(f"**{titulo_n}**")

                st.button(

                    "✅ Elegido" if es_sel else "Elegir este título",

                    key=f"p7_btn_titulo_{sid}_{idx}",

                    type="primary" if es_sel else "secondary",

                    on_click=_elegir_titulo_p7,

                    args=(proyecto, titulo_n),

                )

        titulo_elegido_key = str(

            st.session_state.get("titulo_editado", proyecto.get("titulo_elegido") or "")

        )

        titulo_editado = st.text_input(

            "✏️ Editar título elegido",

            value=titulo_elegido_key,

            key="titulo_editado",

        )

        desc_portada = st.text_area(

            "Descripción de portada",

            value=str(proyecto.get("descripcion_portada") or ""),

            key="desc_portada_input",

            height=80,

        )

        hashtags_txt = st.text_area(

            "Hashtags (uno por línea)",

            value="\n".join(str(h) for h in (proyecto.get("hashtags") or [])),

            key="hashtags_input",

            height=80,

        )

        # Sincronizar cambios en tiempo real al dict del proyecto

        hashtags_list = [h.strip() for h in hashtags_txt.split("\n") if h.strip()]

        if (

            titulo_editado != proyecto.get("titulo_elegido")

            or desc_portada != proyecto.get("descripcion_portada")

            or hashtags_list != (proyecto.get("hashtags") or [])

        ):

            proyecto["titulo_elegido"] = titulo_editado.strip()

            proyecto["descripcion_portada"] = desc_portada.strip()

            proyecto["hashtags"] = hashtags_list

            marcar_paso_completo(proyecto, "titulo_portada")

            guardar_sesion_proyecto(proyecto)

    with col_der:

        st.markdown("### Vista previa TikTok 9:16")

        titulo_preview = html.escape(

            (st.session_state.get("titulo_editado") or proyecto.get("titulo_elegido") or "Tu título aquí")[:80]

        )

        hashtags_preview = [

            html.escape(h.strip()) for h in hashtags_txt.split("\n") if h.strip()

        ][:5]

        estilo_icono = _ESTILO_ICONOS.get(str(proyecto.get("estilo_id") or ""), "🎨")

        st.markdown(

            f"""

            <div style="width:200px; height:355px; background:#000; border-radius:12px; margin:0 auto; position:relative; overflow:hidden; display:flex; flex-direction:column; justify-content:flex-end; padding:12px; box-shadow:0 4px 20px rgba(0,0,0,0.5);">

                <div style="font-size:48px;text-align:center;position:absolute;top:40%;left:50%;transform:translate(-50%,-50%)">{estilo_icono}</div>

                <div style="color:#fff;font-size:12px;opacity:0.7;margin-bottom:4px">@usuario</div>

                <div style="color:#fff;font-weight:700;font-size:13px;margin-bottom:6px;line-height:1.3">{titulo_preview}</div>

                <div style="color:#fff;font-size:11px;opacity:0.85">{" ".join(hashtags_preview)}</div>

                <div style="display:flex;justify-content:space-around;margin-top:8px;color:#fff;font-size:11px">

                    <span>❤️ 0</span><span>💬 0</span><span>↗️ 0</span>

                </div>

            </div>

            """,

            unsafe_allow_html=True,

        )

    st.divider()

    st.button(

        "Guardar y continuar →",

        type="primary",

        key=f"p7_btn_continuar_{sid}",

        on_click=_guardar_y_continuar_p7,

        args=(proyecto,),

        use_container_width=True,

    )

# --- NUEVO PASO 8 ---

# Paso 8 → Publicación y Exportación de Kit Completo

# ---------------------------------------------------------------------------



def _render_paso_8_publicacion(proyecto: dict[str, Any]) -> None:

    sid = proyecto.get("session_id") or "kit"

    if "publicacion" not in (proyecto.get("pasos_completos") or []):

        marcar_paso_completo(proyecto, "publicacion")

        guardar_sesion_proyecto(proyecto)

    st.header("Paso 8 → Publicación y Exportación")

    st.caption("Tu kit de producción completo está listo para copiar o descargar en ZIP.")

    # Sección 1 → Resumen en 4 métricas

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Estilo", str(proyecto.get("estilo_id") or "—"))

    c2.metric("Duración", f"{proyecto.get('duracion_s', 72)}s")

    c3.metric("Escenas", str(len((proyecto.get("breakdown") or {}).get("scenes", []))))

    c4.metric("Personajes", str(len(proyecto.get("personajes_completos") or [])))

    st.divider()

    # Sección 2 · Kit completo en tabs

    guion_txt = generar_guion_md(proyecto)

    personajes_txt = json.dumps(

        proyecto.get("personajes_completos", []), ensure_ascii=False, indent=2

    )

    escenarios_txt = json.dumps(

        proyecto.get("escenarios", []), ensure_ascii=False, indent=2

    )

    planos_txt = json.dumps(

        proyecto.get("planos_con_prompts", []), ensure_ascii=False, indent=2

    )

    metadata_txt = json.dumps(

        {

            "titulo": proyecto.get("titulo_elegido", ""),

            "descripcion_portada": proyecto.get("descripcion_portada", ""),

            "hashtags": proyecto.get("hashtags", []),

            "estilo": proyecto.get("estilo_id", ""),

            "duracion_s": proyecto.get("duracion_s", 72),

            "idioma": proyecto.get("idioma", "es-419"),

        },

        ensure_ascii=False,

        indent=2,

    )

    tab_specs = [

        ("📝 Guion", "guion", guion_txt, "markdown"),

        ("👤 Personajes", "personajes", personajes_txt, "json"),

        ("🏞️ Escenarios", "escenarios", escenarios_txt, "json"),

        ("🎬 Planos", "planos", planos_txt, "json"),

        ("📦 Metadata", "metadata", metadata_txt, "json"),

    ]

    tabs = st.tabs([t[0] for t in tab_specs])

    for tab, (_, clave_tab, contenido, lenguaje) in zip(tabs, tab_specs):

        with tab:

            if st.button("📋 Copiar", key=f"p8_copy_{sid}_{clave_tab}"):

                copiar_al_portapapeles(contenido)

                st.success("Contenido copiado al portapapeles.")

            st.code(contenido, language=lenguaje)

    st.divider()

    zip_buf = generar_zip_kit(proyecto)

    st.download_button(

        "📦 Exportar kit completo (.zip)",

        data=zip_buf,

        file_name=f"kit_{sid}.zip",

        mime="application/zip",

        type="primary",

        use_container_width=True,

    )

    if st.button("✨ Nuevo proyecto", key=f"p8_nuevo_proyecto_{sid}", use_container_width=True):

        nuevo = crear_proyecto_nuevo()

        st.session_state["proyecto"] = nuevo

        _limpiar_claves_ui_sesion()

        guardar_sesion_proyecto(nuevo)

        st.rerun()

# ---------------------------------------------------------------------------

# Vista de respaldo (en caso de paso desconocido)

# ---------------------------------------------------------------------------

def _render_paso_pendiente(proyecto: dict[str, Any]) -> None:

    paso_id = proyecto.get("paso_actual") or "inicio"

    st.header(f"Paso desconocido · {paso_id}")

    if st.button("⬅️ Volver a Inicio", key="btn_volver_inicio"):

        proyecto["paso_actual"] = "inicio"

        guardar_sesion_proyecto(proyecto)

        st.rerun()

# ---------------------------------------------------------------------------

# Punto de entrada principal

# ---------------------------------------------------------------------------

def main() -> None:

    """Punto de entrada de la interfaz Streamlit V2."""

    st.set_page_config(page_title="TikTok AI Kit V2", layout="wide")

    inyectar_tema()

    st.title("TikTok AI Kit · Estudio V2")

    if "proyecto" not in st.session_state or not isinstance(st.session_state["proyecto"], dict):

        proyecto = crear_proyecto_nuevo()

        st.session_state["proyecto"] = proyecto

        guardar_sesion_proyecto(proyecto)

    else:

        proyecto = st.session_state["proyecto"]

        _sincronizar_pasos_completos(proyecto)

    _render_sidebar(proyecto)

    _render_barra_progreso(proyecto)

    paso_actual = proyecto.get("paso_actual") or "inicio"

    banner_de_paso(paso_actual)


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

