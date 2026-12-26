"""Pasos 0-2 del Estudio V2: inicio, estilo e historia (solo presentación).

Contiene las funciones de render y sus helpers visuales. No importa ``app_v2``.
La lógica de negocio vive en el backend; aquí solo se invoca.
"""

from __future__ import annotations

import html
import json
import os
import subprocess
from pathlib import Path
from typing import Any, Optional

import streamlit as st
from pydantic import ValidationError

from session_store import (  # noqa: E402
    cargar_catalogo_estilos,
    guardar_archivo_subido,
    guardar_sesion_proyecto,
    listar_videos_disponibles,
)
import storage as _storage  # noqa: E402
from pipeline_utils import (  # noqa: E402
    asociar_encuadre_a_frame,
    aplanar_estilos_regulares,
    buscar_imagen_estilo,
    calcular_sugerencia_duracion,
    construir_comando_run,
    construir_ficha_desde_pipeline,
    boton_copiar,
    leer_checkpoint,
    limpiar_y_parsear_json_gemini,
    marcar_paso_completo,
    obtener_estilo_personalizado,
    obtener_historial_runs,
    obtener_o_extraer_frames,
    obtener_resultado_bd,
    parsear_linea_pipeline,
    validar_paso_completo,
    invalidar_desde,
    _entorno_subproceso,
)
from constants import (  # noqa: E402
    DURACION_DEFAULT_S,
    DURACION_MAX_S,
    DURACION_MIN_S,
    ESTILOS_CATALOGO_PATH,
    ESTILOS_NARRATIVOS,
    GEMINI_EXTRACTION_PROMPT,
    HOOK_CATEGORIAS_VALIDAS,
    IMAGE_EXTENSIONS,
    MODOS_INFO,
    PLAN_OPCIONES,
    ROOT_DIR,
    VIDEO_EXTENSIONS,
    _CATEGORIA_PALETAS,
    _ESTILO_ICONOS,
    get_input_videos_dir,
    get_sessions_dir,
)
from historia import (  # noqa: E402
    generar_3_versiones_ollama,
    sintetizar_versiones_base_desde_ficha,
    _generar_3_ideas,
)
from schemas_v2 import PersonajeVersion, VersionHistoria  # noqa: E402
from ui.theme import (  # noqa: E402
    md_html,
    limpiar_claves_ui_sesion as _limpiar_claves_ui_sesion,
    render_chips_html as _render_chips_html,
    render_hero_inicio,
)
from ui.chat_asistente import render_chat_asistente  # noqa: E402


def _render_preview_estilo(estilo: dict[str, Any], altura_px: int = 135) -> None:

    """Muestra la imagen de referencia si existe en disco, o un arte placeholder estilizado."""

    ruta = buscar_imagen_estilo(estilo.get("preview_ref"))

    if ruta is not None:

        st.image(str(ruta), use_column_width=True)

        return

    categoria = str(estilo.get("categoria") or "Realistas")

    c1, c2, icono_cat = _CATEGORIA_PALETAS.get(categoria, ("#1F2937", "#6366F1", "🎬"))

    icono = _ESTILO_ICONOS.get(str(estilo.get("id") or ""), icono_cat)

    nombre = html.escape(str(estilo.get("nombre") or "Estilo"))

    cat_esc = html.escape(categoria)

    st.markdown(md_html(f"""

        <div style="height:{altura_px}px; border-radius:10px; background:linear-gradient(135deg, {c1} 0%, {c2} 100%); display:flex; flex-direction:column; align-items:center; justify-content:center; color:#FFFFFF; text-align:center; padding:12px; margin-bottom:8px; box-shadow:inset 0 0 0 1px rgba(255,255,255,0.18);">

            <div style="font-size:{38 if altura_px < 180 else 64}px;line-height:1.1;">{icono}</div>

            <div style="font-weight:700;font-size:{15 if altura_px < 180 else 20}px;margin-top:6px;">{nombre}</div>

            <div style="font-size:var(--k-fs-xs);opacity:0.9;letter-spacing:0.4px;text-transform:uppercase;margin-top:2px;">{cat_esc}</div>

        </div>

        """), unsafe_allow_html=True)

# ---------------------------------------------------------------------------

# Archivos subidos, pipeline CLI, BD y checkpoints (compatibles con app.py)

# ---------------------------------------------------------------------------

def _guardar_upload_si_cambia(

    uploaded_file: Any,

    destino_dir: Path,

    cache_key: str,

    nombre_override: Optional[str] = None,

) -> Path:

    """Evita reescribir archivos grandes en disco en cada rerun si firma no cambió."""

    nombre = nombre_override or Path(uploaded_file.name).name

    firma = (nombre, int(uploaded_file.size), str(destino_dir))

    ruta_previa = st.session_state.get(f"{cache_key}_path")

    if (

        st.session_state.get(f"{cache_key}_firma") == firma

        and ruta_previa

        and Path(str(ruta_previa)).is_file()

    ):

        return Path(str(ruta_previa))

    ruta = guardar_archivo_subido(

        nombre,

        bytes(uploaded_file.getbuffer()),

        destino_dir,

    )

    st.session_state[f"{cache_key}_firma"] = firma

    st.session_state[f"{cache_key}_path"] = str(ruta)

    return ruta

def _ejecutar_pipeline_en_ui(cmd: list[str]) -> tuple[bool, Optional[str], list[str]]:

    """Ejecuta `main.py run` vía Popen con progreso y log en tiempo real."""

    lineas_log: list[str] = []

    run_id_detectado: Optional[str] = None

    progreso_actual = 0.0

    with st.status("Iniciando pipeline Ollama ⚙️", expanded=True) as status:

        barra = st.progress(0.0)

        log_placeholder = st.empty()

        proc = subprocess.Popen(

            cmd,

            stdout=subprocess.PIPE,

            stderr=subprocess.STDOUT,

            text=True,

            encoding="utf-8",

            errors="replace",

            bufsize=1,

            cwd=str(ROOT_DIR),

            env=_entorno_subproceso(),

        )

        assert proc.stdout is not None

        for linea_raw in proc.stdout:

            linea = linea_raw.rstrip("\r\n")

            if linea:

                lineas_log.append(linea)

                log_placeholder.code("\n".join(lineas_log[-25:]), language="text")

            info = parsear_linea_pipeline(linea)

            if info["run_id"]:

                run_id_detectado = info["run_id"]

            if info["progress"] is not None:

                progreso_actual = max(progreso_actual, float(info["progress"]))

                barra.progress(min(progreso_actual, 1.0))

            if info["step"] is not None and not info["completed"]:

                etiqueta = f"Paso {info['step']}/{info['total_steps']}: {info['message']}"

                status.update(label=etiqueta, state="running")

        returncode = proc.wait()

        if returncode == 0:

            barra.progress(1.0)

            status.update(label="✅ Pipeline completado", state="complete", expanded=False)

            return True, run_id_detectado, lineas_log

        status.update(

            label=f"❌ Error en el pipeline (código {returncode})",

            state="error",

            expanded=True,

        )

        return False, run_id_detectado, lineas_log

# ---------------------------------------------------------------------------

# Frames de video y helpers de Tab Gemini

# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------

# Unificación de ficha maestra y generación de 3 versiones (1 llamado JSON)

# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------

# Paso 0 · Inicio

# ---------------------------------------------------------------------------

def _seleccionar_video_en_tarjeta(modo: str, key_prefix: str, proyecto: dict[str, Any]) -> Optional[str]:

    """Renderiza uploader + selector opcional de video existente para Remake / Segunda parte."""

    video_subido = st.file_uploader(

        "Sube video (.mp4, .mov, .webm)",

        type=VIDEO_EXTENSIONS,

        key=f"{key_prefix}_uploader",

    )

    if video_subido is not None:

        guardado = _guardar_upload_si_cambia(

            video_subido,

            get_input_videos_dir(),

            cache_key=f"upload_cache_{key_prefix}",

        )

        return str(guardado)

    existentes = listar_videos_disponibles()

    if existentes:

        nombres = ["(Ninguno seleccionado)"] + [p.name for p in existentes]

        actual_name = (

            Path(proyecto["video_referencia"]).name

            if proyecto.get("video_referencia") and proyecto.get("modo") == modo

            else "(Ninguno seleccionado)"

        )

        idx_default = nombres.index(actual_name) if actual_name in nombres else 0

        elegido = st.selectbox(

            "O usa un video ya guardado",

            options=nombres,

            index=idx_default,

            key=f"{key_prefix}_existente",

        )

        if elegido != "(Ninguno seleccionado)":

            return str(get_input_videos_dir() / elegido)

    if proyecto.get("modo") == modo and proyecto.get("video_referencia"):

        return str(proyecto["video_referencia"])

    return None

def _render_paso_0_inicio(proyecto: dict[str, Any]) -> None:

    render_hero_inicio()

    st.write("Configura tu video en 3 pasos (todo visible):")

    col1, col2, col3 = st.columns(3, gap="large")

    # Tarjeta 1: Nueva historia

    with col1:

        info = MODOS_INFO["nueva_historia"]

        es_activo = proyecto.get("modo") == "nueva_historia"

        with st.container(border=True):

            st.subheader(f"{info['icono']} {info['titulo']}")

            st.write(info["descripcion"])

            st.caption(f"Requisito: **{info['requiere']}**")

            if es_activo:

                st.success("Modo seleccionado actualmente")

            idea = st.text_area(

                "Tu idea (obligatoria sin video)",

                value=str(proyecto.get("idea_inicial") or ""),

                placeholder="Ej. Una zanahoria descubre que su vecino es espía...",

                height=95,

                key="paso0_idea_inicial",

            )

            # Botón de sugerencias de ideas
            if st.button(
                "💡 Sugiéreme 3 ideas",
                key="btn_sugerir_ideas",
                use_container_width=True,
                help="Genera 3 premisas de ejemplo para inspirarte",
            ):
                estilo_data = proyecto.get("estilo_data") or {}
                estilo_nombre = estilo_data.get("nombre") or "cualquier estilo"
                with st.spinner("Generando ideas…"):
                    try:
                        ideas = _generar_3_ideas(estilo_nombre)
                        st.session_state["sugerencias_ideas"] = ideas
                    except Exception as exc:
                        st.error(f"No se pudieron generar ideas: {exc}")

            sugerencias = st.session_state.get("sugerencias_ideas") or []
            if sugerencias:
                st.markdown("**Elige una idea:**")
                for idx_s, idea_s in enumerate(sugerencias):
                    if st.button(idea_s, key=f"btn_idea_{idx_s}", use_container_width=True):
                        proyecto["idea_inicial"] = idea_s
                        st.session_state["sugerencias_ideas"] = []
                        try:
                            st.session_state.pop("paso0_idea_inicial", None)
                        except Exception:  # noqa: BLE001
                            pass
                        guardar_sesion_proyecto(proyecto)
                        st.rerun()

            if st.button(

                "Elegir Nueva historia",

                key="btn_modo_nueva_historia",

                type="primary" if es_activo else "secondary",

                use_container_width=True,

            ):

                if not idea.strip():

                    st.warning("⚠️ Escribe una idea antes de continuar. Sin idea no hay historia.")

                else:

                    if proyecto.get("modo") != "nueva_historia":
                        invalidar_desde(proyecto, "inicio")

                    proyecto["modo"] = "nueva_historia"

                    proyecto["idea_inicial"] = idea.strip()

                    # NO marcar paso completo aquí, solo guardar el modo
                    guardar_sesion_proyecto(proyecto)

                    st.rerun()

            # --- Botón Expandir idea (solo en modo nueva_historia con idea escrita) ---
            if es_activo and idea.strip():
                if st.button(
                    "✨ Expandir idea → ficha",
                    key="btn_expandir_idea",
                    use_container_width=True,
                    help="Genera personajes, hook, arco y beats desde tu premisa",
                ):
                    proyecto["idea_inicial"] = idea.strip()
                    guardar_sesion_proyecto(proyecto)
                    with st.spinner("Expandiendo idea con IA…"):
                        try:
                            from historia import generar_ficha_desde_idea
                            ficha = generar_ficha_desde_idea(
                                idea=idea.strip(),
                                estilo_data=proyecto.get("estilo_data"),
                                duracion_s=int(proyecto.get("duracion_s") or 60),
                            )
                            proyecto["ficha_expandida"] = ficha
                            guardar_sesion_proyecto(proyecto)
                            st.rerun()
                        except Exception as exc:
                            st.error(f"No se pudo expandir la idea: {exc}")

            # --- Formulario editable de ficha expandida ---
            ficha_exp = proyecto.get("ficha_expandida")
            if ficha_exp and es_activo:
                st.divider()
                st.markdown("**📋 Ficha generada** *(edita antes de continuar)*")

                with st.expander("Tesis y estructura narrativa", expanded=True):
                    tesis_e = st.text_area(
                        "Tesis central",
                        value=str(ficha_exp.get("tesis_central") or ""),
                        height=70,
                        key="exp_tesis_central",
                    )
                    arco_e = st.text_input(
                        "Arco emocional",
                        value=str(ficha_exp.get("arco_emocional") or ""),
                        key="exp_arco_emocional",
                    )
                    mecanismo_e = st.text_input(
                        "Mecanismo",
                        value=str(ficha_exp.get("mecanismo") or ""),
                        key="exp_mecanismo",
                    )
                    regla_e = st.text_input(
                        "Regla central",
                        value=str(ficha_exp.get("regla_central") or ""),
                        key="exp_regla_central",
                    )

                with st.expander("Hook de apertura", expanded=True):
                    hook_cats = list(HOOK_CATEGORIAS_VALIDAS)
                    cat_actual = str(ficha_exp.get("hook_categoria") or "conflicto")
                    idx_cat = hook_cats.index(cat_actual) if cat_actual in hook_cats else hook_cats.index("conflicto")
                    hook_cat_e = st.selectbox(
                        "Categoría del hook",
                        options=hook_cats,
                        index=idx_cat,
                        key="exp_hook_categoria",
                    )
                    hook_txt_e = st.text_input(
                        "Frase del hook",
                        value=str(ficha_exp.get("hook_texto") or ""),
                        key="exp_hook_texto",
                    )

                with st.expander("Personajes", expanded=True):
                    personajes_e = []
                    for idx_p, p in enumerate(ficha_exp.get("personajes") or []):
                        st.markdown(f"**Personaje {idx_p + 1}**")
                        c1, c2 = st.columns(2)
                        with c1:
                            nombre_p = st.text_input("Nombre", value=str(p.get("nombre") or ""), key=f"exp_p{idx_p}_nombre")
                            especie_p = st.text_input("Especie / tipo", value=str(p.get("especie") or ""), key=f"exp_p{idx_p}_especie")
                        with c2:
                            roles_validos = ["protagonista", "antagonista", "apoyo", "neutro"]
                            rol_actual = str(p.get("rol") or "protagonista")
                            idx_rol = roles_validos.index(rol_actual) if rol_actual in roles_validos else 0
                            rol_p = st.selectbox("Rol", options=roles_validos, index=idx_rol, key=f"exp_p{idx_p}_rol")
                            id_p = str(p.get("id") or f"P{idx_p + 1}")
                        desc_p = st.text_input("Descripción visual", value=str(p.get("descripcion_visual") or ""), key=f"exp_p{idx_p}_desc")
                        personajes_e.append({
                            "id": id_p,
                            "nombre": nombre_p,
                            "especie": especie_p,
                            "tipo": especie_p,
                            "rol": rol_p,
                            "descripcion_visual": desc_p,
                        })

                with st.expander("Beats / Planos", expanded=False):
                    beats_e = []
                    for idx_b, b in enumerate(ficha_exp.get("planos") or []):
                        c1, c2 = st.columns([4, 1])
                        with c1:
                            accion_b = st.text_input(
                                f"Beat {idx_b + 1}",
                                value=str(b.get("accion") or ""),
                                key=f"exp_b{idx_b}_accion",
                            )
                        with c2:
                            dur_b = st.selectbox(
                                "s",
                                options=[4, 6, 8],
                                index=[4, 6, 8].index(int(b.get("duracion_s") or 6)),
                                key=f"exp_b{idx_b}_dur",
                            )
                        beats_e.append({"orden": idx_b + 1, "accion": accion_b, "duracion_s": dur_b,
                                        "inicio": b.get("inicio", 0), "fin": b.get("fin", 0)})

                if st.button("💾 Guardar cambios en ficha", key="btn_guardar_ficha_exp", use_container_width=True):
                    ficha_exp["tesis_central"] = tesis_e.strip()
                    ficha_exp["arco_emocional"] = arco_e.strip()
                    ficha_exp["mecanismo"] = mecanismo_e.strip()
                    ficha_exp["regla_central"] = regla_e.strip()
                    ficha_exp["hook_texto"] = hook_txt_e.strip()
                    ficha_exp["hook_apertura"] = hook_txt_e.strip()
                    ficha_exp["hook_categoria"] = hook_cat_e
                    ficha_exp["personajes"] = personajes_e
                    ficha_exp["planos"] = beats_e
                    ficha_exp["total_planos"] = len(beats_e)
                    proyecto["ficha_expandida"] = ficha_exp
                    # Propagar como ficha_maestra para que el pipeline la use
                    proyecto["ficha_maestra"] = ficha_exp
                    guardar_sesion_proyecto(proyecto)
                    st.success("Ficha guardada. Ya puedes generar las versiones de historia.")

    # Tarjeta 2: Remake

    with col2:

        info = MODOS_INFO["remake"]

        es_activo = proyecto.get("modo") == "remake"

        with st.container(border=True):

            st.subheader(f"{info['icono']} {info['titulo']}")

            st.write(info["descripcion"])

            st.caption(f"Requisito: **{info['requiere']}**")

            if es_activo:

                st.success("Modo seleccionado actualmente")

            video_remake = _seleccionar_video_en_tarjeta("remake", "paso0_remake", proyecto)

            # MEJORA 3: Indicador visual de requisito
            video_ok = video_remake is not None
            
            if video_ok:
                st.success("✅ Video listo")
            else:
                st.error("⚠️ Falta video (obligatorio para Remake)")

            if st.button(

                "Elegir Remake",

                key="btn_modo_remake",

                type="primary" if es_activo else "secondary",

                disabled=not video_ok,  # ✅ MEJORA 3: Deshabilitar sin video

                use_container_width=True,
                
                help="Sube un video primero" if not video_ok else "Haz clic para elegir este modo",

            ):

                # Ya no necesita if video_remake (siempre True aquí por disabled)
                # Limpiar datos del pipeline si cambió el video o el modo
                if proyecto.get("video_referencia") != video_remake or proyecto.get("modo") != "remake":
                    invalidar_desde(proyecto, "inicio")

                proyecto["modo"] = "remake"

                proyecto["video_referencia"] = video_remake

                # NO marcar paso completo aquí, solo guardar el modo
                guardar_sesion_proyecto(proyecto)

                st.rerun()

    # Tarjeta 3: Segunda parte

    with col3:

        info = MODOS_INFO["segunda_parte"]

        es_activo = proyecto.get("modo") == "segunda_parte"

        with st.container(border=True):

            st.subheader(f"{info['icono']} {info['titulo']}")

            st.write(info["descripcion"])

            st.caption(f"Requisito: **{info['requiere']}**")

            if es_activo:

                st.success("Modo seleccionado actualmente")

            video_parte2 = _seleccionar_video_en_tarjeta("segunda_parte", "paso0_parte2", proyecto)

            # MEJORA 3: Indicador visual de requisito
            video_ok = video_parte2 is not None
            
            if video_ok:
                st.success("✅ Video listo")
            else:
                st.error("⚠️ Falta video (obligatorio para Segunda parte)")

            if st.button(

                "Elegir Segunda parte",

                key="btn_modo_segunda_parte",

                type="primary" if es_activo else "secondary",

                disabled=not video_ok,  # ✅ MEJORA 3: Deshabilitar sin video

                use_container_width=True,
                
                help="Sube el video de la primera parte primero" if not video_ok else "Haz clic para elegir este modo",

            ):

                # Ya no necesita if video_parte2 (siempre True aquí por disabled)
                # Limpiar datos del pipeline si cambió el video o el modo
                if proyecto.get("video_referencia") != video_parte2 or proyecto.get("modo") != "segunda_parte":
                    invalidar_desde(proyecto, "inicio")

                proyecto["modo"] = "segunda_parte"

                proyecto["video_referencia"] = video_parte2

                # NO marcar paso completo aquí, solo guardar el modo
                guardar_sesion_proyecto(proyecto)

                st.rerun()

    # --- Idioma (siempre visible, NO depende de validar_paso_completo) ---
    st.divider()
    st.markdown("### 2️⃣ ¿En qué idioma quieres tu TikTok?")
    st.caption("Diálogos, voces y publicación. El video original puede estar en cualquier idioma.")

    IDIOMAS_V2 = {
        "es-419": ("🇲🇽", "Español",  "🤔 ¡Neta, en serio? ¡Ese es MI pastel! 😤"),
        "en-US":  ("🇺🇸", "Inglés",   "😂 Bro, for real? That's MY cake! 😤"),
        "fr-FR":  ("🇫🇷", "Francés",  "😅 T'es sérieux, là ? C'est mon gâteau ! 😤"),
        "de-DE":  ("🇩🇪", "Alemán",   "😤 Alter, echt jetzt? Das ist MEIN Kuchen! 😤"),
    }

    idioma_actual = proyecto.get("idioma") or "es-419"
    cols_idioma = st.columns(len(IDIOMAS_V2))

    for col, (codigo, (bandera, nombre, frase)) in zip(cols_idioma, IDIOMAS_V2.items()):
        elegido = idioma_actual == codigo
        borde = "var(--k-accent)" if elegido else "var(--k-line-strong)"
        fondo = "rgba(99,102,241,0.12)" if elegido else "var(--k-surface-2)"
        sombra = "0 0 20px rgba(99,102,241,0.16)" if elegido else "none"

        with col:
            st.markdown(md_html(f"""<div style="border:1.5px solid {borde};background:{fondo};border-radius:var(--k-radius);
                padding:12px 8px;text-align:center;margin-bottom:6px;box-shadow:{sombra};
                animation:kFadeInUp 340ms var(--k-ease) both;
                transition:border-color var(--k-dur) var(--k-ease), box-shadow var(--k-dur) var(--k-ease);">
                <div style="font-size:28px;line-height:1.2">{bandera}</div>
                <div style="font-family:var(--k-font-display);font-weight:700;font-size:var(--k-fs-base);color:var(--k-text);margin-top:4px">{nombre}</div>
                <div style="font-size:var(--k-fs-xs);color:var(--k-text-soft);font-style:italic;margin-top:3px">{frase}</div>
                {"<div style='color:var(--k-accent-text);font-weight:700;font-size:var(--k-fs-xs);margin-top:6px'>✓ ELEGIDO</div>" if elegido else ""}
                </div>"""), unsafe_allow_html=True)

            if st.button("Elegir" if not elegido else "✅", key=f"v2_idioma_{codigo}", use_container_width=True):
                proyecto["idioma"] = codigo
                guardar_sesion_proyecto(proyecto)
                st.rerun()

    st.markdown("---")

    # --- Duración con slider HTML fluido (MEJORA 1) ---
    st.markdown("### 3️⃣ ¿Qué duración objetivo para tu video?")
    
    # Inicializar valor en session_state si no existe
    if "duracion_temp" not in st.session_state:
        st.session_state.duracion_temp = int(proyecto.get("duracion_s", 72))
    
    # Renderizar slider HTML custom fluido
    duracion_actual = int(proyecto.get("duracion_s", 72))
    
    html_slider = f"""
    <div style="margin: 20px 0;">
        <div style="text-align: center; margin-bottom: 15px;">
            <span style="font-size: 48px; font-weight: bold; color: #0068C9; font-family: monospace;" id="timeDisplay">
                {duracion_actual // 60}:{duracion_actual % 60:02d}
            </span>
        </div>
        
        <div style="position: relative; margin: 20px 0;">
            <div style="height: 60px; background: linear-gradient(to right, #1f1f1f 0%, #1f1f1f 100%); border-radius: 8px; position: relative; overflow: hidden; box-shadow: inset 0 2px 8px rgba(0,0,0,0.3);">
                <div style="position: absolute; top: 0; left: 0; width: 100%; height: 8px; background: repeating-linear-gradient(to right, #333 0px, #333 10px, transparent 10px, transparent 20px);"></div>
                <div style="position: absolute; bottom: 0; left: 0; width: 100%; height: 8px; background: repeating-linear-gradient(to right, #333 0px, #333 10px, transparent 10px, transparent 20px);"></div>
                <div id="filmProgress" style="position: absolute; top: 0; left: 0; height: 100%; background: linear-gradient(135deg, #0068C9 0%, #00A4E4 100%); width: {((duracion_actual - 40) / 80) * 100}%; transition: width 0.05s linear; box-shadow: 2px 0 8px rgba(0, 104, 201, 0.5);"></div>
            </div>
        </div>
        
        <input 
            type="range" 
            id="durationSlider" 
            min="40" 
            max="120" 
            step="1" 
            value="{duracion_actual}"
            style="width: 100%; height: 8px; -webkit-appearance: none; appearance: none; background: #e0e0e0; border-radius: 4px; outline: none; cursor: pointer;"
        >
        
        <div style="display: flex; justify-content: space-between; font-size: 14px; color: #666; margin-top: 8px;">
            <span>Mínimo 0:40</span>
            <span style="font-weight: 500;" id="currentLabel">Arrastra para ajustar</span>
            <span>Máximo 2:00</span>
        </div>
        
        <div id="contextBox" style="background: #f0f2f6; border-radius: 8px; padding: 12px 16px; margin-top: 16px;">
            <div style="display: flex; align-items: center; gap: 8px; margin: 4px 0; font-size: 14px; color: #262730;">
                <span style="font-size: 16px;">🎯</span>
                <span id="contextText" style="font-weight: 500;">Duración clásica de TikTok</span>
            </div>
        </div>
        
        <div id="suggestionBox" style="background: #E3F2FD; border-left: 4px solid #0068C9; padding: 12px 16px; margin-top: 12px; border-radius: 4px;">
            <div style="font-size: 14px; color: #0068C9; font-weight: 500;" id="suggestionText">
                💡 Sugerencia: 1 parte
            </div>
        </div>
        
        <style>
            #durationSlider::-webkit-slider-thumb {{
                -webkit-appearance: none;
                appearance: none;
                width: 24px;
                height: 24px;
                background: #0068C9;
                border: 3px solid white;
                border-radius: 50%;
                cursor: grab;
                box-shadow: 0 2px 8px rgba(0,0,0,0.2);
                transition: transform 0.1s ease;
            }}
            
            #durationSlider:active::-webkit-slider-thumb {{
                cursor: grabbing;
                transform: scale(1.2);
            }}
            
            #durationSlider::-moz-range-thumb {{
                width: 24px;
                height: 24px;
                background: #0068C9;
                border: 3px solid white;
                border-radius: 50%;
                cursor: grab;
                box-shadow: 0 2px 8px rgba(0,0,0,0.2);
            }}
        </style>
        
        <script>
            const slider = document.getElementById('durationSlider');
            const filmProgress = document.getElementById('filmProgress');
            const timeDisplay = document.getElementById('timeDisplay');
            const contextText = document.getElementById('contextText');
            const suggestionText = document.getElementById('suggestionText');
            const currentLabel = document.getElementById('currentLabel');
            
            let isDragging = false;
            let finalValue = {duracion_actual};
            
            function formatTime(seconds) {{
                const mins = Math.floor(seconds / 60);
                const secs = seconds % 60;
                return mins + ':' + (secs < 10 ? '0' : '') + secs;
            }}
            
            function getContext(seconds) {{
                if (seconds <= 50) {{
                    return 'Video corto, ideal para un único gancho directo';
                }} else if (seconds <= 90) {{
                    return 'Duración clásica de TikTok, versátil y efectiva';
                }} else {{
                    return 'Video largo, ideal para historias complejas';
                }}
            }}
            
            function suggestParts(seconds) {{
                const umbral = 72 * 1.15;
                return seconds <= umbral ? 1 : 2;
            }}
            
            function updateUI(value) {{
                const percentage = ((value - 40) / 80) * 100;
                filmProgress.style.width = percentage + '%';
                timeDisplay.textContent = formatTime(value);
                contextText.textContent = getContext(value);
                currentLabel.textContent = formatTime(value);
                
                const parts = suggestParts(value);
                if (parts === 1) {{
                    suggestionText.textContent = '💡 Sugerencia: 1 parte (video completo en un solo TikTok)';
                }} else {{
                    suggestionText.textContent = '💡 Sugerencia: ' + parts + ' partes (dividir en mini-series)';
                }}
            }}
            
            slider.addEventListener('mousedown', () => {{ isDragging = true; }});
            slider.addEventListener('touchstart', () => {{ isDragging = true; }});
            
            slider.addEventListener('input', (e) => {{
                updateUI(parseInt(e.target.value));
            }});
            
            slider.addEventListener('mouseup', (e) => {{
                if (isDragging) {{
                    finalValue = parseInt(e.target.value);
                    isDragging = false;
                    // Redondear a múltiplo de 6
                    finalValue = Math.round(finalValue / 6) * 6;
                    slider.value = finalValue;
                    updateUI(finalValue);
                    
                    // Trigger rerun con el valor final
                    const form = document.createElement('form');
                    form.style.display = 'none';
                    const input = document.createElement('input');
                    input.type = 'hidden';
                    input.name = 'duracion_final';
                    input.value = finalValue;
                    form.appendChild(input);
                    document.body.appendChild(form);
                    
                    // Forzar cambio en query params para trigger rerun
                    window.parent.postMessage({{
                        type: 'streamlit:setComponentValue',
                        key: 'duracion_slider_value',
                        value: finalValue
                    }}, '*');
                }}
            }});
            
            slider.addEventListener('touchend', (e) => {{
                if (isDragging) {{
                    finalValue = parseInt(slider.value);
                    isDragging = false;
                    finalValue = Math.round(finalValue / 6) * 6;
                    slider.value = finalValue;
                    updateUI(finalValue);
                }}
            }});
            
            updateUI({duracion_actual});
        </script>
    </div>
    """
    
    st.markdown(html_slider, unsafe_allow_html=True)
    
    # Detectar cambio manual con botón oculto
    col1, col2 = st.columns([3, 1])
    with col2:
        nueva_duracion = st.number_input(
            "Ajuste fino",
            min_value=40,
            max_value=120,
            value=duracion_actual,
            step=6,
            key="duracion_ajuste_fino",
            label_visibility="collapsed"
        )
        
        if nueva_duracion != proyecto.get("duracion_s"):
            proyecto["duracion_s"] = nueva_duracion
            proyecto["duracion_modo"] = "corto" if nueva_duracion <= 50 else "largo"
            
            from pipeline_utils import sugerir_partes_paso_0
            proyecto["num_partes"] = sugerir_partes_paso_0(nueva_duracion)
            
            guardar_sesion_proyecto(proyecto)
            st.rerun()
    
    with col1:
        st.caption("⬅️ Usa el número si prefieres valor exacto")

    st.markdown("---")

    # --- Validación para continuar (todo debe estar completo) ---
    modo_ok = proyecto.get("modo") is not None
    idioma_ok = proyecto.get("idioma") is not None
    duracion_ok = proyecto.get("duracion_s") is not None
    
    # Para nueva_historia, verificar que haya idea
    if proyecto.get("modo") == "nueva_historia":
        idea_ok = bool(proyecto.get("idea_inicial") and proyecto["idea_inicial"].strip())
    else:
        idea_ok = True  # remake/segunda_parte no requieren idea
    
    todo_ok = modo_ok and idioma_ok and duracion_ok and idea_ok

    if todo_ok:
        if st.button("Continuar a Paso 1: Estilo →", type="primary", key="paso0_continuar"):
            marcar_paso_completo(proyecto, "inicio")
            proyecto["paso_actual"] = "estilo"
            guardar_sesion_proyecto(proyecto)
            st.rerun()
    else:
        st.caption("⚠️ Completa los 3 campos (modo, idioma y duración) para continuar")
        if proyecto.get("modo") == "nueva_historia" and not idea_ok:
            st.caption("⚠️ Nueva historia requiere una idea escrita")

# ---------------------------------------------------------------------------

# Paso 1 · Estilo

# ---------------------------------------------------------------------------

@st.dialog("Detalle del estilo visual", width="large")
def _dialog_estilo(estilos_regulares: list[dict[str, Any]], proyecto: dict[str, Any]) -> None:

    """Diálogo de nivel de módulo para mantener estable el fragment_id en Streamlit."""

    total = len(estilos_regulares)

    if total == 0:

        st.warning("No hay estilos disponibles en el catálogo.")

        return

    idx = int(st.session_state.get("estilo_modal_idx", 0)) % total

    estilo = estilos_regulares[idx]

    col_head, col_pos = st.columns([4, 1])

    with col_head:

        st.subheader(estilo["nombre"])

        st.caption(f"Categoría: **{estilo.get('categoria', '')}**")

    with col_pos:

        st.markdown(

            f"<div style='text-align:right;font-weight:700;padding-top:12px;'>{idx + 1} / {total}</div>",

            unsafe_allow_html=True,

        )

    _render_preview_estilo(estilo, altura_px=250)

    st.markdown("**Descripción**")

    st.write(estilo.get("descripcion") or "—")

    ideal = estilo.get("ideal_para") or []

    if ideal:

        st.markdown("**Ideal para:**")

        st.markdown(_render_chips_html(ideal), unsafe_allow_html=True)

    st.markdown("**Descripción técnica (`style_prompt`)**")

    st.code(str(estilo.get("style_prompt") or "—"), language="text")

    if estilo.get("negative_rules"):

        st.markdown("**Reglas negativas (`negative_rules`)**")

        st.code(str(estilo["negative_rules"]), language="text")

    st.divider()

    col_prev, col_choose, col_next = st.columns([1, 2, 1])

    def _anterior() -> None:

        st.session_state["estilo_modal_idx"] = (idx - 1) % total

    def _siguiente() -> None:

        st.session_state["estilo_modal_idx"] = (idx + 1) % total

    with col_prev:

        st.button(

            "⬅ Anterior",

            key="modal_estilo_anterior",

            on_click=_anterior,

            use_container_width=True,

        )

    with col_next:

        st.button(

            "Siguiente ➡",

            key="modal_estilo_siguiente",

            on_click=_siguiente,

            use_container_width=True,

        )

    with col_choose:

        if st.button(

            "✓ Elegir este estilo",

            key="modal_estilo_elegir",

            type="primary",

            use_container_width=True,

        ):

            proyecto["estilo_id"] = estilo["id"]

            proyecto["estilo_custom_imagen"] = None

            proyecto["estilo_data"] = estilo

            marcar_paso_completo(proyecto, "estilo")

            proyecto["paso_actual"] = "historia"

            guardar_sesion_proyecto(proyecto)

            st.rerun()


def _mostrar_modal_estilo(estilos_regulares: list[dict[str, Any]], proyecto: dict[str, Any]) -> None:

    """Modal interactivo con imagen grande, descripción técnica, chips y Anterior/Siguiente."""

    _dialog_estilo(estilos_regulares, proyecto)

def _render_paso_1_estilo(proyecto: dict[str, Any]) -> None:

    st.write("Explora el catálogo agrupado por categoría, inspecciona cada estilo en detalle o sube el tuyo.")

    catalogo = cargar_catalogo_estilos()

    if not catalogo:

        st.error(f"No se encontró el catálogo de estilos en `{ESTILOS_CATALOGO_PATH}`.")

        return

    estilos_regulares = aplanar_estilos_regulares(catalogo)

    indice_por_id = {est["id"]: i for i, est in enumerate(estilos_regulares)}

    if proyecto.get("estilo_id") and proyecto.get("estilo_data"):

        est_sel = proyecto["estilo_data"]

        st.success(f"Estilo seleccionado actualmente: **{est_sel.get('nombre', proyecto['estilo_id'])}**")

    for cat in catalogo:

        regulares_cat = [

            e for e in (cat.get("estilos") or [])

            if isinstance(e, dict) and not e.get("requiere_imagen")

        ]

        if not regulares_cat:

            continue

        st.subheader(str(cat.get("categoria") or "Estilos"))

        if cat.get("descripcion_categoria"):

            st.caption(str(cat["descripcion_categoria"]))

        for inicio_fila in range(0, len(regulares_cat), 3):

            fila = regulares_cat[inicio_fila : inicio_fila + 3]

            cols = st.columns(3)

            for col, est in zip(cols, fila):

                est_view = dict(est)

                est_view["categoria"] = str(cat.get("categoria") or "")

                es_elegido = proyecto.get("estilo_id") == est["id"]

                with col:

                    with st.container(border=True):

                        _render_preview_estilo(est_view, altura_px=135)

                        titulo_card = f"**{est['nombre']}**"

                        if es_elegido:

                            titulo_card += " ⭐"

                        st.markdown(titulo_card)

                        st.caption(str(est.get("descripcion") or ""))

                        ideal = est.get("ideal_para") or []

                        if ideal:

                            st.markdown(

                                _render_chips_html(ideal),

                                unsafe_allow_html=True,

                            )

                        if st.button(

                            "🔍 Ver estilo",

                            key=f"btn_ver_estilo_{est['id']}",

                            type="primary" if es_elegido else "secondary",

                            use_container_width=True,

                        ):

                            st.session_state["estilo_modal_idx"] = indice_por_id.get(est["id"], 0)

                            _mostrar_modal_estilo(estilos_regulares, proyecto)

    # Tarjeta especial al final de la rejilla: "Tu propio estilo"

    st.divider()

    custom_info = obtener_estilo_personalizado(catalogo)

    es_custom_elegido = proyecto.get("estilo_id") == "estilo_propio"

    st.subheader("Personalizado")

    with st.container(border=True):

        col_izq, col_der = st.columns([2, 1])

        with col_izq:

            st.markdown(f"### 🎨 {custom_info['nombre']}" + (" ✅" if es_custom_elegido else ""))

            st.write(custom_info.get("descripcion") or "")

            st.markdown(

                _render_chips_html(custom_info.get("ideal_para") or ["cualquier género"], acento="#8B5CF6"),

                unsafe_allow_html=True,

            )

            img_subida = st.file_uploader(

                "Sube una imagen de referencia para tu propio estilo (.png, .jpg, .jpeg, .webp)",

                type=IMAGE_EXTENSIONS,

                key="uploader_estilo_propio",

            )

            ruta_custom: Optional[str] = proyecto.get("estilo_custom_imagen")

            if img_subida is not None:

                nombre_unico = f"{proyecto['session_id']}_{Path(img_subida.name).name}"

                guardada = _guardar_upload_si_cambia(

                    img_subida,

                    get_sessions_dir() / "custom_styles",

                    cache_key="upload_cache_estilo_custom",

                    nombre_override=nombre_unico,

                )

                ruta_custom = str(guardada)

                if proyecto.get("estilo_custom_imagen") != ruta_custom:

                    proyecto["estilo_custom_imagen"] = ruta_custom

                    guardar_sesion_proyecto(proyecto)

            notas_custom = st.text_input(

                "Descripción breve opcional del estilo (útil para el generador de historias)",

                value=str(proyecto.get("estilo_custom_notas") or ""),

                placeholder="Ej. Ilustración acuarela pastel con bordes dorados",

                key="input_estilo_custom_notas",

            )

        with col_der:

            if ruta_custom and Path(ruta_custom).is_file():

                st.image(ruta_custom, caption="Imagen de referencia cargada", use_column_width=True)

            else:

                _render_preview_estilo(custom_info, altura_px=165)

        if st.button(

            "✏️ Elegir Tu propio estilo",

            key="btn_elegir_estilo_propio",

            disabled=not bool(ruta_custom),

            type="primary" if es_custom_elegido else "secondary",

        ):

            custom_data = dict(custom_info)

            custom_data["custom_notas"] = notas_custom.strip()

            custom_data["style_prompt"] = (

                notas_custom.strip()

                or "Custom visual style extracted from user reference image"

            )

            proyecto["estilo_id"] = "estilo_propio"

            proyecto["estilo_custom_imagen"] = ruta_custom

            proyecto["estilo_custom_notas"] = notas_custom.strip()

            proyecto["estilo_data"] = custom_data

            marcar_paso_completo(proyecto, "estilo")

            proyecto["paso_actual"] = "historia"

            guardar_sesion_proyecto(proyecto)

            st.rerun()

    if validar_paso_completo(proyecto, "estilo"):

        st.divider()

        if st.button("Continuar a Paso 2: Historia →", type="primary", key="paso1_continuar"):

            proyecto["paso_actual"] = "historia"

            guardar_sesion_proyecto(proyecto)

            st.rerun()

# ---------------------------------------------------------------------------

# Paso 2 · Historia (Tab Ollama, Tab Gemini, Grid 2×2 + Crear mi historia)

# ---------------------------------------------------------------------------

def _elegir_estilo_narrativo_default(proyecto: dict[str, Any]) -> int:

    ideal = [str(x).upper() for x in ((proyecto.get("estilo_data") or {}).get("ideal_para") or [])]

    for tag in ideal:

        if tag in ESTILOS_NARRATIVOS:

            return ESTILOS_NARRATIVOS.index(tag)

    return ESTILOS_NARRATIVOS.index("HISTORIA")

def _render_tab_ollama(proyecto: dict[str, Any]) -> None:
    """Tab Ollama - DESHABILITADO (no se usa en producción, solo APIs Gemini/Groq).
    
    Esta función existe para uso futuro local pero actualmente NO se integra
    en el flujo principal. NO agregar sugerencia de partes aquí (Fase 2).
    """
    _modo = str(proyecto.get("modo") or "")

    st.subheader("Modo Ollama (gratis, local)")

    if _modo == "nueva_historia":
        st.caption(
            "Para **Nueva historia** el video es **opcional**. "
            "Si lo subes, el pipeline extrae contexto visual; si no, usa solo tu idea."
        )
    else:
        st.caption(

            "Ejecuta el pipeline local (`main.py run`) para extraer contexto y luego genera "

            "3 versiones con distintos ángulos en un único llamado JSON a `qwen3:4b`."

        )

    video_subido = st.file_uploader(

        "Sube un video (.mp4, .mov, .webm)" if _modo != "nueva_historia" else "Video de referencia (opcional)",

        type=VIDEO_EXTENSIONS,

        key="ollama_uploader_video",

    )

    ruta_video: Optional[Path] = None

    if video_subido is not None:

        ruta_video = _guardar_upload_si_cambia(

            video_subido,

            get_input_videos_dir(),

            cache_key="upload_cache_ollama_video",

        )

        if proyecto.get("video_referencia") != str(ruta_video):

            invalidar_desde(proyecto, "inicio")

            proyecto["video_referencia"] = str(ruta_video)

            guardar_sesion_proyecto(proyecto)

        st.success(f"Video guardado en `{ruta_video}`")

    elif proyecto.get("video_referencia"):

        candidato = Path(str(proyecto["video_referencia"]))

        if candidato.is_file():

            ruta_video = candidato

            st.info(f"Usando video de referencia del proyecto: `{ruta_video.name}`")

    col1, col2 = st.columns(2)

    with col1:

        duracion = st.slider(

            "Duración objetivo (s)",

            min_value=DURACION_MIN_S,

            max_value=DURACION_MAX_S,

            value=max(DURACION_MIN_S, min(DURACION_MAX_S, int(proyecto.get("duracion_s") or DURACION_DEFAULT_S))),

            key="ollama_duracion_slider",

        )

        # Fuente única: el slider es la fuente de verdad para duracion_s
        if proyecto.get("duracion_s") != duracion:
            proyecto["duracion_s"] = duracion

        estilo_narrativo = st.selectbox(

            "Estilo narrativo del guion",

            options=ESTILOS_NARRATIVOS,

            index=_elegir_estilo_narrativo_default(proyecto),

            key="ollama_estilo_selectbox",

        )

    with col2:

        tesis_input = st.text_input(

            "Idea o tesis central",

            value=str(proyecto.get("idea_inicial") or ""),

            placeholder="Ej. Una zanahoria descubre que su vecino es espía...",

            key="ollama_tesis_input",

        )

        plan = st.radio(

            "Plan de extracción visual",

            options=list(PLAN_OPCIONES.keys()),

            format_func=lambda k: PLAN_OPCIONES[k],

            index=0,

            horizontal=True,

            key="ollama_plan_radio",

        )

    corriendo = bool(st.session_state.get("pipeline_corriendo", False))

    col_btn1, col_btn2 = st.columns([2, 2])

    with col_btn1:

        generar_video = st.button(

            "🚀 Generar",

            type="primary",

            disabled=(ruta_video is None or corriendo),

            key="btn_ollama_generar",

            use_container_width=True,

        )

    with col_btn2:

        generar_solo_idea = False

        if proyecto.get("modo") == "nueva_historia":

            generar_solo_idea = st.button(

                "💡 Generar 3 versiones desde idea (sin video)",

                disabled=(not tesis_input.strip() or corriendo),

                key="btn_ollama_solo_idea",

                use_container_width=True,

            )

    if generar_video and ruta_video is not None:

        st.session_state["pipeline_corriendo"] = True

        cmd = construir_comando_run(

            video_path=ruta_video,

            duracion=duracion,

            estilo=estilo_narrativo,

            plan=plan,

            tesis=tesis_input,

        )

        ok, run_id, _logs = _ejecutar_pipeline_en_ui(cmd)

        st.session_state["pipeline_corriendo"] = False

        if not ok or not run_id:

            st.error("El pipeline Ollama falló o no devolvió un `run_id`. Revisa el log arriba.")

            return

        datos_bd = obtener_resultado_bd(run_id)

        cp = leer_checkpoint(run_id)

        ficha = construir_ficha_desde_pipeline(run_id, datos_bd, cp, duracion)

        proyecto["motor"] = "ollama"

        proyecto["run_id"] = run_id

        proyecto["ficha_maestra"] = ficha

        proyecto["l7a_titulos"] = cp.get("titulos") or {}

        with st.spinner("Generando 3 versiones de historia (3 ángulos distintos) en un llamado JSON…"):

            try:

                versiones = generar_3_versiones_ollama(

                    ficha_maestra=ficha,

                    estilo_data=proyecto.get("estilo_data"),

                    excluded_angles=proyecto.get("excluded_angles") or [],

                    motor="ollama",

                    modo=proyecto.get("modo"),

                    version=proyecto.get("version_elegida"),

                )

                proyecto["versiones_generadas"] = versiones

                guardar_sesion_proyecto(proyecto)

                st.success("¡3 versiones generadas correctamente!")

                st.rerun()

            except Exception as exc:  # noqa: BLE001

                guardar_sesion_proyecto(proyecto)

                st.error(f"El pipeline terminó (`run_id={run_id}`), pero falló la generación de las 3 versiones: {exc}")

    if generar_solo_idea and tesis_input.strip():

        _ficha_exp = proyecto.get("ficha_expandida")
        if isinstance(_ficha_exp, dict) and (_ficha_exp.get("personajes") or _ficha_exp.get("planos")):
            ficha_idea = dict(_ficha_exp)
            ficha_idea["duracion_s"] = duracion
            if not ficha_idea.get("tesis_central"):
                ficha_idea["tesis_central"] = tesis_input.strip()
        else:
            from historia import _resumir_tesis_corta
            ficha_idea = {

                "idioma": "es-419",

                "duracion_s": duracion,

                "total_planos": 0,

                "tesis_central": _resumir_tesis_corta(tesis_input.strip()),

                "hook_texto": _resumir_tesis_corta(tesis_input.strip(), max_chars=100),

                "hook_categoria": "conflicto",

                "cta_texto": "Sígueme para la siguiente parte",

                "personajes": [],

                "audio_timeline": [],

                "planos": [],

            }

        proyecto["motor"] = "ollama"

        proyecto["idea_inicial"] = tesis_input.strip()

        proyecto["ficha_maestra"] = ficha_idea

        with st.spinner("Generando 3 versiones de historia desde tu idea…"):

            try:

                versiones = generar_3_versiones_ollama(

                    ficha_maestra=ficha_idea,

                    estilo_data=proyecto.get("estilo_data"),

                    excluded_angles=proyecto.get("excluded_angles") or [],

                    motor="ollama",

                    modo=proyecto.get("modo"),

                    version=proyecto.get("version_elegida"),

                )

                proyecto["versiones_generadas"] = versiones

                guardar_sesion_proyecto(proyecto)

                st.rerun()

            except Exception as exc:  # noqa: BLE001

                st.error(f"Error al generar versiones con Ollama: {exc}")

    # Atajo opcional para reutilizar un run completado existente en BD

    runs_previos = obtener_historial_runs(limit=8)

    if runs_previos:

        with st.expander("Reutilizar un run completado existente (opcional)"):

            opciones = {

                r["run_id"]: f"{r['run_id']} → {r['estilo']} → {r['duracion_s']}s → {r['created_at']}"

                for r in runs_previos

            }

            rid_elegido = st.selectbox(

                "Runs completados en viral.db",

                options=list(opciones.keys()),

                format_func=lambda rid: opciones[rid],

                key="ollama_select_run_previo",

            )

            if st.button("Cargar run y generar 3 versiones", key="btn_cargar_run_previo"):

                datos_bd = obtener_resultado_bd(rid_elegido)

                cp = leer_checkpoint(rid_elegido)

                ficha = construir_ficha_desde_pipeline(rid_elegido, datos_bd, cp, duracion)

                proyecto["motor"] = "ollama"

                proyecto["run_id"] = rid_elegido

                proyecto["ficha_maestra"] = ficha

                proyecto["l7a_titulos"] = cp.get("titulos") or {}

                with st.spinner("Generando 3 versiones desde el run seleccionado…"):

                    try:

                        proyecto["versiones_generadas"] = generar_3_versiones_ollama(

                            ficha_maestra=ficha,

                            estilo_data=proyecto.get("estilo_data"),

                            excluded_angles=proyecto.get("excluded_angles") or [],

                            motor="ollama",

                            modo=proyecto.get("modo"),

                            version=proyecto.get("version_elegida"),

                        )

                        guardar_sesion_proyecto(proyecto)

                        st.rerun()

                    except Exception as exc:  # noqa: BLE001

                        st.error(f"Error al generar versiones: {exc}")

def _generar_3_versiones_con_reintento(
    ficha: dict[str, Any],
    estilo_data: Optional[dict[str, Any]],
    excluded_angles: list[str],
    motor: str = "gemini",
    modo: str = "nueva_historia",
) -> list[dict[str, Any]]:
    """Genera 3 versiones con un reintento breve ante rate-limit/503 transitorio."""
    try:
        return generar_3_versiones_ollama(
            ficha_maestra=ficha, estilo_data=estilo_data,
            excluded_angles=excluded_angles, motor=motor, modo=modo, version=None,
        )
    except Exception:
        import time as _time
        _time.sleep(1.5)
        return generar_3_versiones_ollama(
            ficha_maestra=ficha, estilo_data=estilo_data,
            excluded_angles=excluded_angles, motor=motor, modo=modo, version=None,
        )


def _render_tab_gemini(proyecto: dict[str, Any]) -> None:

    # ── Rama exclusiva para nueva_historia: no hay video que extraer ──────────
    if str(proyecto.get("modo") or "") == "nueva_historia":
        st.subheader("Modo Gemini (preciso) · Nueva historia")
        st.caption(
            "No necesitas un video. Escribe tu idea y Gemini genera los personajes, "
            "el arco y los beats de tu historia original."
        )
        idea_actual = str(proyecto.get("idea_inicial") or "")
        tesis_gemini = st.text_area(
            "Tu idea o premisa",
            value=idea_actual,
            placeholder="Ej. Una zanahoria descubre que su vecino es espía...",
            height=100,
            key="gemini_nueva_historia_tesis",
        )
        duracion_g = st.slider(
            "Duración objetivo (s)",
            min_value=DURACION_MIN_S,
            max_value=DURACION_MAX_S,
            value=max(DURACION_MIN_S, min(DURACION_MAX_S, int(proyecto.get("duracion_s") or DURACION_DEFAULT_S))),
            key="gemini_nueva_historia_duracion",
        )
        
        # ✅ Sugerencia de partes (Fase 2)
        if duracion_g:
            from pipeline_utils import sugerir_partes_paso_0
            partes_sug = sugerir_partes_paso_0(duracion_g)
            st.caption(f"💡 Con {duracion_g}s, recomendamos **{partes_sug} parte{'s' if partes_sug > 1 else ''}**")
        
        if st.button(
            "✨ Generar ficha y 3 versiones con Gemini",
            type="primary",
            disabled=not tesis_gemini.strip(),
            key="btn_gemini_nueva_historia_generar",
            use_container_width=True,
        ):
            proyecto["idea_inicial"] = tesis_gemini.strip()
            proyecto["duracion_s"] = duracion_g
            guardar_sesion_proyecto(proyecto)
            with st.spinner("Generando ficha desde tu idea con Gemini…"):
                try:
                    from historia import generar_ficha_desde_idea
                    _ficha_exp = proyecto.get("ficha_expandida")
                    if isinstance(_ficha_exp, dict) and (_ficha_exp.get("personajes") or _ficha_exp.get("planos")):
                        ficha = dict(_ficha_exp)
                        ficha["duracion_s"] = int(duracion_g)
                    else:
                        ficha = generar_ficha_desde_idea(
                            idea=tesis_gemini.strip(),
                            estilo_data=proyecto.get("estilo_data"),
                            duracion_s=int(duracion_g),
                        )
                    proyecto["motor"] = "gemini"
                    if isinstance(ficha, dict) and not ficha.get("idea_inicial") and tesis_gemini.strip():
                        ficha["idea_inicial"] = tesis_gemini.strip()
                    proyecto["ficha_maestra"] = ficha
                    guardar_sesion_proyecto(proyecto)
                    with st.spinner("Generando 3 versiones de historia…"):
                        versiones = _generar_3_versiones_con_reintento(
                            ficha,
                            proyecto.get("estilo_data"),
                            proyecto.get("excluded_angles") or [],
                        )
                    proyecto["versiones_generadas"] = versiones
                    guardar_sesion_proyecto(proyecto)
                    st.success("¡Ficha y 3 versiones generadas!")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Error al generar con Gemini: {exc}")
        return

    st.subheader("Modo Gemini (más preciso, anélisis visual por frames)")

    st.caption(

        "Revisa los micro-fotogramas del video, copia el prompt de extracción, ejecútalo en Gemini "

        "adjuntando el video y pega el JSON resultante (editable antes de continuar)."

    )

    video_gemini = st.file_uploader(

        "Sube o cambia el video para extraer frames (.mp4, .mov, .webm)",

        type=VIDEO_EXTENSIONS,

        key="gemini_uploader_video",

    )

    ruta_video: Optional[Path] = None

    if video_gemini is not None:

        ruta_video = _guardar_upload_si_cambia(

            video_gemini,

            get_input_videos_dir(),

            cache_key="upload_cache_gemini_video",

        )

        if proyecto.get("video_referencia") != str(ruta_video):

            invalidar_desde(proyecto, "inicio")

            proyecto["video_referencia"] = str(ruta_video)

            guardar_sesion_proyecto(proyecto)

    elif proyecto.get("video_referencia"):

        candidato = Path(str(proyecto["video_referencia"]))

        if candidato.is_file():

            ruta_video = candidato

    # Paso B1: Grilla de frames

    st.markdown("#### 1. Grilla de micro-fotogramas del video")

    if ruta_video is None:

        st.info("Sube un video para visualizar la grilla de frames (cada 1-2 segundos).")

    else:

        with st.spinner(f"Cargando micro-fotogramas de `{ruta_video.name}`…"):

            # Si el path no existe en disco (ej: key de R2 en cloud), descargarlo primero
            _ruta_local = ruta_video
            if not ruta_video.exists():
                _ruta_local = _storage.local_path(str(ruta_video)) or ruta_video
            frames = obtener_o_extraer_frames(_ruta_local)

        if not frames:

            st.warning("No se pudieron extraer frames del video con ffmpeg.")

        else:

            planos_actuales = (proyecto.get("ficha_maestra") or {}).get("planos") or []

            st.caption(f"{len(frames)} frames detectados en `{ruta_video.name}`")

            with st.expander(f"Ver grilla completa ({len(frames)} frames)", expanded=True):

                n_cols = 5

                for inicio in range(0, len(frames), n_cols):

                    fila = frames[inicio : inicio + n_cols]

                    cols = st.columns(n_cols)

                    for col, fr in zip(cols, fila):

                        tipo_plano = asociar_encuadre_a_frame(fr["timestamp_s"], planos_actuales)

                        etiqueta = f"#{fr['index']:02d} → {fr['timestamp_fmt']} → {tipo_plano}"

                        with col:

                            st.image(str(fr["path"]), caption=etiqueta, use_column_width=True)

    # Paso B2: Prompt + Copiar + Textarea JSON + Continuar

    st.markdown("#### 2. Prompt de extracción para Gemini")

    col_copy, col_hint = st.columns([1, 3])

    with col_copy:

        boton_copiar(GEMINI_EXTRACTION_PROMPT, key="btn_copiar_prompt_gemini")

    with col_hint:

        st.caption("Copia el prompt, adjunta el video en Gemini Pro/Thinking y pega el JSON abajo.")

    with st.expander("Ver prompt completo de extracción (SPEC)", expanded=False):

        st.code(GEMINI_EXTRACTION_PROMPT, language="text")

    st.markdown("#### 3. Pega y revisa la ficha JSON de Gemini")

    valor_inicial = ""

    if proyecto.get("ficha_maestra") and proyecto.get("motor") == "gemini":

        valor_inicial = json.dumps(proyecto["ficha_maestra"], indent=2, ensure_ascii=False)

    ficha_texto = st.text_area(

        "Ficha JSON de Gemini (editable para corregir nombres, diálogos o planos)",

        value=valor_inicial,

        height=260,

        placeholder='{\n  "idioma": "es-419",\n  "duracion_s": 60,\n  "total_planos": 8,\n  ...\n}',

        key="gemini_ficha_textarea",

    )

    if st.button("Continuar", type="primary", key="btn_gemini_continuar"):

        try:

            ficha_validada = limpiar_y_parsear_json_gemini(ficha_texto)

        except ValueError as exc:

            st.error(str(exc))

            return

        ficha_dict = ficha_validada.model_dump()

        proyecto["motor"] = "gemini"

        proyecto["ficha_maestra"] = ficha_dict

        st.info(

            "⏳ Generando 3 versiones (Groq -> Gemini -> Ollama). "

            "Si se queda colgado más de 2 minutos, libera RAM desde el sidebar → **🧠 Liberar RAM de Ollama**."

        )

        with st.spinner("Generando 3 versiones adaptadas a tu estilo desde la ficha de Gemini…"):

            try:

                versiones = generar_3_versiones_ollama(

                    ficha_maestra=ficha_dict,

                    estilo_data=proyecto.get("estilo_data"),

                    excluded_angles=proyecto.get("excluded_angles") or [],

                    motor="gemini",

                    modo=proyecto.get("modo"),

                    version=proyecto.get("version_elegida"),

                )

            except Exception as exc:  # noqa: BLE001

                st.warning(

                    f"Ollama no respondió para enriquecer las 3 variaciones ({exc}). "

                    "Se generaron 3 propuestas base directamente desde tu ficha de Gemini."

                )

                versiones = sintetizar_versiones_base_desde_ficha(

                    ficha_dict,

                    proyecto.get("estilo_data"),

                    motor="gemini",

                    modo=proyecto.get("modo"),

                )

        proyecto["versiones_generadas"] = versiones

        guardar_sesion_proyecto(proyecto)

        st.success("Ficha de Gemini validada correctamente.")

        st.rerun()

def _render_editor_historia_manual(proyecto: dict[str, Any]) -> None:

    """Modo editable para la tarjeta 4 ('Crear mi historia')."""

    st.divider()

    st.subheader("✏️ Crear mi historia (edición manual)")

    versiones = proyecto.get("versiones_generadas") or []

    ficha = proyecto.get("ficha_maestra") or {}

    fuentes: dict[str, dict[str, Any]] = {}

    for v in versiones:

        fuentes[f"v{v['id']}"] = {

            "label": f"Partir de Versión {v['id']}: {v['titulo']}",

            "data": v,

        }

    fuentes["base"] = {

        "label": "Partir desde cero / ficha base",

        "data": {

            "titulo": "Mi historia personalizada",

            "angulo": "Versión creada manualmente por el autor",

            "tesis_central": ficha.get("tesis_central") or proyecto.get("idea_inicial") or "",

            "hook_categoria": ficha.get("hook_categoria") or "conflicto",

            "sinopsis": ficha.get("hook_texto") or "",

            "gancho_final": "¿Qué pasará al final?",

            "personajes": [

                {

                    "id": p.get("id") or f"P{idx}",

                    "nombre": p.get("nombre") or f"Personaje {idx}",

                    "rol": p.get("rol") or "protagonista",

                    "rasgo_visual": p.get("descripcion_visual") or p.get("descripcion") or "rasgo principal",

                    "descripcion_completa": p.get("descripcion_visual") or p.get("descripcion") or "",

                }

                for idx, p in enumerate(ficha.get("personajes") or [], start=1)

            ],

        },

    }

    plantilla_key = st.selectbox(

        "Base inicial para editar",

        options=list(fuentes.keys()),

        format_func=lambda k: fuentes[k]["label"],

        key="manual_base_select",

    )

    base_data = fuentes[plantilla_key]["data"]

    with st.form("form_crear_mi_historia"):

        titulo = st.text_input("Título de tu historia", value=str(base_data.get("titulo") or ""))

        angulo = st.text_input("🎯 Ángulo narrativo", value=str(base_data.get("angulo") or "Versión manual"))

        tesis = st.text_input("Tesis central", value=str(base_data.get("tesis_central") or ""))

        hook_cat_actual = str(base_data.get("hook_categoria") or "conflicto")

        idx_hook = (

            HOOK_CATEGORIAS_VALIDAS.index(hook_cat_actual)

            if hook_cat_actual in HOOK_CATEGORIAS_VALIDAS

            else 2

        )

        hook_categoria = st.selectbox(

            "Categoría de hook",

            options=HOOK_CATEGORIAS_VALIDAS,

            index=idx_hook,

        )

        sinopsis = st.text_area(

            "Sinopsis completa",

            value=str(base_data.get("sinopsis") or ""),

            height=130,

        )

        gancho_final = st.text_input(

            "Gancho final / cierre de tensión",

            value=str(base_data.get("gancho_final") or ""),

        )

        personajes_texto = st.text_area(

            "Personajes (una línea por personaje: Nombre | Rol | Rasgo visual)",

            value="\n".join(

                f"{p.get('nombre', '')} | {p.get('rol', 'protagonista')} | {p.get('rasgo_visual', '')}"

                for p in (base_data.get("personajes") or [])

            )

            or "Protagonista | protagonista | rasgo visual principal",

            height=100,

        )

        guardar_manual = st.form_submit_button("💾 Guardar mi historia", type="primary")

    if guardar_manual:

        personajes_editados: list[dict[str, str]] = []

        for idx, linea in enumerate(personajes_texto.splitlines(), start=1):

            limpia = linea.strip()

            if not limpia:

                continue

            partes = [pt.strip() for pt in limpia.split("|")]

            nombre_p = partes[0] if len(partes) > 0 and partes[0] else f"Personaje {idx}"

            rol_p = partes[1] if len(partes) > 1 and partes[1] else "protagonista"

            rasgo_p = partes[2] if len(partes) > 2 and partes[2] else "rasgo distintivo"

            personajes_editados.append(

                {

                    "id": f"P{idx}",

                    "nombre": nombre_p,

                    "rol": rol_p,

                    "rasgo_visual": rasgo_p,

                    "descripcion_completa": f"{nombre_p} ({rol_p}): {rasgo_p}",

                }

            )

        try:

            version_manual = VersionHistoria(

                id=4,

                titulo=titulo.strip(),

                angulo=angulo.strip(),

                source="manual",

                personajes=[PersonajeVersion(**p) for p in personajes_editados],

                sinopsis=sinopsis.strip(),

                gancho_final=gancho_final.strip(),

                tesis_central=tesis.strip(),

                hook_categoria=hook_categoria,  # type: ignore[arg-type]

            ).model_dump()

        except ValidationError as exc:

            st.error(f"Completa todos los campos requeridos de tu historia: {exc.errors()[0]['msg']}")

            return

        proyecto["version_elegida"] = version_manual

        proyecto["tesis_editada"] = version_manual["tesis_central"]

        marcar_paso_completo(proyecto, "historia")

        guardar_sesion_proyecto(proyecto)

        st.session_state["modo_historia_manual"] = False

        st.success("Tu historia personalizada ha sido guardada.")

        st.rerun()

def _render_grid_versiones_historia(proyecto: dict[str, Any]) -> None:

    """Grid 2×2 compartido: 3 versiones generadas + tarjeta 'Crear mi historia'."""

    versiones = proyecto.get("versiones_generadas") or []

    if not versiones:

        return

    st.divider()

    motor = str(proyecto.get("motor") or "ollama").upper()

    st.subheader(f"Propuestas de historia (Motor: {motor})")

    elegida = proyecto.get("version_elegida") or {}

    elegida_id = elegida.get("id")

    elegida_titulo = elegida.get("titulo")

    elegida_source = elegida.get("source")

    # Grid 2x2: tarjetas 1, 2 arriba; tarjeta 3 y "Crear mi historia" abajo

    fila1 = st.columns(2)

    fila2 = st.columns(2)

    celdas = [fila1[0], fila1[1], fila2[0], fila2[1]]

    for idx in range(3):

        if idx >= len(versiones):

            continue

        v = versiones[idx]

        es_elegida = (

            elegida_id == v.get("id")

            and elegida_titulo == v.get("titulo")

            and elegida_source != "manual"

        )

        with celdas[idx]:

            with st.container(border=True):

                st.markdown(

                    f"#### Versión {v['id']}: {v['titulo']}" + (" ✅" if es_elegida else "")

                )

                if v.get("id") == 1 and str(proyecto.get("modo") or "") != "segunda_parte":
                    st.caption("📌 **Base fiel · tal cual tu historia** (referencia para comparar con V2 y V3)")

                _tono_v = str(v.get("tono") or "").strip()
                _tono_txt = f" · Tono: `{_tono_v}`" if _tono_v else ""
                st.caption(f"🎯 Ángulo: **{v['angulo']}** · Hook: `{v.get('hook_categoria', 'conflicto')}`{_tono_txt}")

                # Campos nuevos: qué cambia y ambientación
                if v.get("que_cambia"):
                    st.caption(f"🔀 **Qué cambia:** {v['que_cambia']}")
                if v.get("ambientacion"):
                    st.caption(f"🌊 **Ambientación:** {v['ambientacion']}")
                if v.get("como_sirve_a_la_tesis"):
                    st.caption(f"💡 {v['como_sirve_a_la_tesis']}")

                _obj_card = int(proyecto.get("duracion_s") or DURACION_DEFAULT_S)
                _sug_card = calcular_sugerencia_duracion(_obj_card, v.get("duracion_sugerida_s"))
                if _sug_card is not None:
                    _mot_card = str(v.get("duracion_motivo") or "mejor ritmo").strip()
                    st.caption(f"⏱️ **Ritmo sugerido:** {_sug_card}s ({_mot_card})")

                # Personajes: una sola vez, con especie si existe
                personajes_v = v.get("personajes") or []
                if personajes_v:
                    chips_personajes = [
                        f"{p.get('nombre', '')} ({p.get('especie') or p.get('rol', '')}): {p.get('rasgo_visual', '')}"
                        for p in personajes_v
                    ]
                    st.markdown("**Personajes:**")
                    st.markdown(
                        _render_chips_html(chips_personajes, acento="#10B981"),
                        unsafe_allow_html=True,
                    )

                # Hook de apertura separado del gancho final
                if v.get("hook_apertura"):
                    st.markdown(f"**Hook apertura:** _{v['hook_apertura']}_")

                st.markdown("**Sinopsis**")
                st.write(v.get("sinopsis") or "")

                st.markdown(f"**Gancho final:** _{v.get('gancho_final') or ''}_")
                st.caption(f"Tesis: {v.get('tesis_central') or ''}")

                if st.button(

                    "✓ Elegir esta versión",

                    key=f"btn_elegir_version_{v['id']}",

                    type="primary" if es_elegida else "secondary",

                    use_container_width=True,

                ):

                    proyecto["version_elegida"] = v

                    proyecto["tesis_editada"] = str(v.get("tesis_central") or "")

                    marcar_paso_completo(proyecto, "historia")

                    guardar_sesion_proyecto(proyecto)

                    st.session_state["modo_historia_manual"] = False

                    st.rerun()

    # Tarjeta 4: Crear mi historia

    with celdas[3]:

        es_manual_elegida = elegida_source == "manual"

        with st.container(border=True):

            st.markdown("#### Versión 4: Crear mi historia" + (" ✏" if es_manual_elegida else ""))

            st.caption("Edición manual completa")

            st.write(

                "Parte de la historia base o de cualquiera de las 3 propuestas y edita "

                "manualmente el título, los personajes, la tesis, la sinopsis y el gancho."

            )

            if es_manual_elegida and elegida.get("sinopsis"):

                st.info(f"Versión manual guardada: **{elegida.get('titulo')}**")

            if st.button(

                "✏️ Crear mi historia",

                key="btn_abrir_crear_historia",

                type="primary" if es_manual_elegida else "secondary",

                use_container_width=True,

            ):

                st.session_state["modo_historia_manual"] = True

    if st.session_state.get("modo_historia_manual"):

        _render_editor_historia_manual(proyecto)

    # Botón inferior: Generar otras 3 versiones

    st.write("")

    if st.button("🔄 Generar otras 3 versiones", key="btn_regenerar_3_versiones", use_container_width=True):

        ficha = proyecto.get("ficha_maestra")

        if not isinstance(ficha, dict):

            st.error("No hay una ficha maestra activa para regenerar.")

            return

        excluidos = list(proyecto.get("excluded_angles") or [])

        for v in versiones:

            tit = str(v.get("titulo") or "").strip()

            if tit and tit not in excluidos:

                excluidos.append(tit)

        proyecto["excluded_angles"] = excluidos

        with st.spinner("Generando 3 versiones nuevas evitando ángulos anteriores…"):

            try:

                nuevas = generar_3_versiones_ollama(

                    ficha_maestra=ficha,

                    estilo_data=proyecto.get("estilo_data"),

                    excluded_angles=excluidos,

                    motor=str(proyecto.get("motor") or "ollama"),

                    modo=proyecto.get("modo"),

                    version=proyecto.get("version_elegida"),

                )

                proyecto["versiones_generadas"] = nuevas

                guardar_sesion_proyecto(proyecto)

                st.rerun()

            except Exception as exc:  # noqa: BLE001

                st.error(f"No se pudieron regenerar 3 versiones nuevas: {exc}")

def _render_paso_2_historia(proyecto: dict[str, Any]) -> None:

    estilo_nombre = (proyecto.get("estilo_data") or {}).get("nombre") or proyecto.get("estilo_id") or "🎬"

    modo_titulo = MODOS_INFO.get(str(proyecto.get("modo") or ""), {}).get("titulo", "—")

    st.caption(f"Modo: **{modo_titulo}** • Estilo visual: **{estilo_nombre}**")

    # ── Botón "Completar final del video" para fichas antiguas (segunda_parte) ────
    if str(proyecto.get("modo") or "") == "segunda_parte":
        _ficha_p2 = proyecto.get("ficha_maestra") or {}
        _en = _ficha_p2.get("estructura_narrativa") or {}
        _tiene_cliff = bool(str(_en.get("cliffhanger") or "").strip())
        if not _tiene_cliff and _ficha_p2.get("planos"):
            st.warning(
                "⚠️ Esta ficha no tiene **cliffhanger** registrado. "
                "El prompt de segunda parte necesita el punto exacto donde termina el video anterior."
            )
            if st.button(
                "🔍 Completar final del video",
                key="btn_completar_final_video",
                help="Analiza los últimos planos con IA para detectar el cliffhanger y el remate visual.",
            ):
                with st.spinner("Analizando los últimos planos del video…"):
                    try:
                        from historia import completar_final_video as _completar_final
                        _ficha_actualizada = _completar_final(dict(_ficha_p2))
                        _cliff_nuevo = ((_ficha_actualizada.get("estructura_narrativa") or {})
                                        .get("cliffhanger") or "")
                        if _cliff_nuevo:
                            proyecto["ficha_maestra"] = _ficha_actualizada
                            guardar_sesion_proyecto(proyecto)
                            st.success(f"✅ Cliffhanger detectado: *{_cliff_nuevo[:120]}*")
                            st.rerun()
                        else:
                            st.error(
                                "El modelo no pudo detectar el cliffhanger. "
                                "Puedes escribirlo manualmente en la ficha."
                            )
                    except Exception as _e_cf:
                        st.error(f"Error al completar el final: {_e_cf}")

    tab_ollama, tab_gemini = st.tabs(["🦙 Ollama (gratis)", "✨ Gemini (preciso)"])

    with tab_ollama:

        _render_tab_ollama(proyecto)

    with tab_gemini:

        _render_tab_gemini(proyecto)

    # Si el motor es gemini pero nunca se completó (sin ficha), mostrar aviso de rescate

    if proyecto.get("motor") == "gemini" and not proyecto.get("ficha_maestra"):

        st.info(

            "💡 Puedes usar **Ollama (gratis)** para generar las 3 versiones sin necesidad del JSON de Gemini. "

            "Cambia al tab Ollama y presiona **🚀 Generar**."

        )

    if proyecto.get("ficha_maestra") and not proyecto.get("versiones_generadas"):

        st.divider()

        st.warning(

            "Ya existe una ficha maestra guardada para este proyecto, pero aún no se generaron "

            "las 3 versiones de historia."

        )

        if st.button("🔄 Generar 3 versiones desde la ficha guardada", type="primary", key="btn_reintentar_3_versiones"):

            with st.spinner("Generando 3 versiones con Ollama…"):

                try:

                    proyecto["versiones_generadas"] = generar_3_versiones_ollama(

                        ficha_maestra=proyecto["ficha_maestra"],

                        estilo_data=proyecto.get("estilo_data"),

                        excluded_angles=proyecto.get("excluded_angles") or [],

                        motor=str(proyecto.get("motor") or "ollama"),

                        modo=proyecto.get("modo"),

                        version=proyecto.get("version_elegida"),

                    )

                    guardar_sesion_proyecto(proyecto)

                    st.rerun()

                except Exception as exc:  # noqa: BLE001

                    st.error(f"Error al generar las 3 versiones: {exc}")

    _render_grid_versiones_historia(proyecto)

    if validar_paso_completo(proyecto, "historia"):

        st.divider()

        elegida = proyecto["version_elegida"]

        st.success(f"Historia seleccionada: **{elegida.get('titulo') or 'Sin título'}** (tesis: {proyecto.get('tesis_editada', '')})")

        _obj_dur = int(proyecto.get("duracion_s") or DURACION_DEFAULT_S)
        _sug_dur = calcular_sugerencia_duracion(_obj_dur, elegida.get("duracion_sugerida_s"))
        if _sug_dur is not None and not elegida.get("_duracion_sugerida_resuelta"):
            _motivo_dur = str(elegida.get("duracion_motivo") or "mejor ritmo y claridad narrativa").strip()
            st.info(
                f"⏱️ **Sugerencia de duración:** Pediste **{_obj_dur}s**, pero la IA estima que esta historia "
                f"se entiende mejor en **{_sug_dur}s** ({_motivo_dur})."
            )
            _cd1, _cd2 = st.columns(2)
            with _cd1:
                if st.button(f"✅ Usar {_sug_dur}s sugeridos", key="paso2_aceptar_duracion", use_container_width=True):
                    proyecto["duracion_s"] = _sug_dur
                    elegida["_duracion_sugerida_resuelta"] = True
                    guardar_sesion_proyecto(proyecto)
                    st.rerun()
            with _cd2:
                if st.button(f"Mantener {_obj_dur}s", key="paso2_mantener_duracion", use_container_width=True):
                    elegida["_duracion_sugerida_resuelta"] = True
                    guardar_sesion_proyecto(proyecto)
                    st.rerun()
        else:
            st.caption(f"⏱️ Duración evaluada: **{_obj_dur}s** es adecuada para el ritmo de esta historia.")

        if st.button("Continuar a Paso 3: Desglose →", type="primary", key="paso2_continuar"):

            proyecto["paso_actual"] = "desglose"

            guardar_sesion_proyecto(proyecto)

            st.rerun()


    render_chat_asistente(proyecto, 'historia')
# --- NUEVO PASO 3 ---

# Paso 3 · Desglose escena por escena

# ---------------------------------------------------------------------------


