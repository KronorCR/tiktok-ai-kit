"""Pasos 3-8 del Estudio V2: desglose a publicación (solo presentación).

Render de los pasos productivos y sus helpers de navegación/estado.
No importa ``app_v2``; la lógica de negocio vive en el backend.
"""

from __future__ import annotations

import copy
import html
import json
import os
from pathlib import Path
from typing import Any, Optional

import streamlit as st
try:
    from streamlit_paste_button import paste_image_button as _paste_btn
    _PASTE_DISPONIBLE = True
except ImportError:
    _PASTE_DISPONIBLE = False

from session_store import (  # noqa: E402
    crear_proyecto_nuevo,
    guardar_sesion_proyecto,
    rellenar_nombre_desde_breakdown,
)
from pipeline_utils import (  # noqa: E402
    asegurar_imagen_local,
    boton_copiar,
    boton_copiar_imagen,
    calcular_sugerencia_duracion,
    imagen_uri,
    leer_checkpoint,
    marcar_paso_completo,
    obtener_duracion_video_s,
    validar_paso_completo,
)
from constants import (  # noqa: E402
    _CATEGORIA_PALETAS,
    _ESTILO_ICONOS,
    get_preprocessed_dir,
)
from historia import ensamblar_prompt_escenario  # noqa: E402
from pasos_llm import (  # noqa: E402
    enriquecer_escenarios_ollama,
    ensamblar_prompt_personaje,
    extraer_escenarios_unicos,
    generar_desglose_ollama,
    generar_clips_veo,
    preparar_clips_input,
    generar_personajes_ollama,
    revisar_desglose_ollama,
)
from produccion import (  # noqa: E402
    construir_planos_con_prompts,
    enriquecer_prompts_animacion_ollama,
    generar_guion_md,
    generar_titulos_ollama,
)
from ui.theme import (  # noqa: E402
    md_html,
    limpiar_claves_ui_sesion as _limpiar_claves_ui_sesion,
    render_chips_html as _render_chips_html,
)
from llm.imagen import imagen_existente  # noqa: E402
from llm.types import AllProvidersFailedError  # noqa: E402
from ui.chat_asistente import render_chat_asistente  # noqa: E402

from ui.estilo_g import (  # noqa: E402
    franja_ok_g,
    grid_g,
    inyectar_css_g as _inyectar_css_g,
    render_galeria_g,
    render_strip_g,
)


def _mostrar_error_llm(exc: Exception, mensaje: str, use_expander: bool = True) -> None:
    """Muestra un error LLM legible. Si es AllProvidersFailedError, ofrece el detalle técnico.
    
    Args:
        exc: Excepción a mostrar
        mensaje: Mensaje principal del error
        use_expander: Si True, usa expander para detalles (default). Si False, muestra directo con st.caption.
    """
    if isinstance(exc, AllProvidersFailedError):
        st.error(mensaje)
        if use_expander:
            with st.expander("Ver detalle técnico", expanded=False):
                st.code(exc.detalle_tecnico, language=None)
        else:
            # Cuando no podemos usar expander (ej. dentro de st.status), mostrar como caption colapsable
            st.caption("Detalle técnico:")
            st.code(exc.detalle_tecnico, language=None)
    else:
        st.error(f"{mensaje}: {exc}")


def _limpiar_claves_widgets_prefijo(prefijo: str) -> None:

    """Elimina claves de widgets en `st.session_state` para refrescar su `value`."""

    for clave in list(st.session_state.keys()):

        if clave.startswith(prefijo):

            st.session_state.pop(clave, None)


def _render_bloque_prompt_imagen(
    prompt: str | None,
    titulo: str,
    key: str,
    nota_extra: str = "",
) -> None:
    """Muestra el prompt de imagen listo para copiar y generar con otra IA."""
    if not prompt:
        return
    with st.expander(f"📋 {titulo}", expanded=False):
        st.caption(
            "La generación por API está desactivada. Copia este prompt, "
            "genera la imagen con tu herramienta y súbela o pégala arriba." + nota_extra
        )
        st.code(prompt, language=None)


def _guardar_imagen_subida(
    uploaded_file: Any,
    session_id: str,
    prefijo: str,
) -> Optional[Path]:
    """Guarda un archivo subido por st.file_uploader en data/imagenes/<sid>/ y sube a R2."""
    if uploaded_file is None:
        return None
    try:
        from llm import config as _cfg
        directorio = _cfg.IMAGENES_DIR / session_id
        directorio.mkdir(parents=True, exist_ok=True)
        nombre_limpio = f"{prefijo}_{uploaded_file.name}"
        ruta = directorio / nombre_limpio
        data = uploaded_file.getvalue()
        ruta.write_bytes(data)
        # Subir también a R2 para sobrevivir reinicios de Railway
        try:
            from llm.imagen import _subir_imagen_r2
            _subir_imagen_r2(session_id, ruta.name, data)
        except Exception:
            pass
        return ruta
    except Exception:  # noqa: BLE001
        return None


def _guardar_imagen_pegada(
    pil_image: Any,
    session_id: str,
    prefijo: str,
) -> Optional[str]:
    """Guarda una imagen PIL (del portapapeles) en R2 y retorna la key relativa.
    
    Returns:
        Key de R2 (ej: 'imagenes/44653a440f04/personaje_frutimelón_paste.png') o None
    """
    if pil_image is None:
        return None
    try:
        import io
        from llm.imagen import _subir_imagen_r2, _r2_key_imagen
        
        nombre = f"{prefijo}_paste.png"
        buf = io.BytesIO()
        pil_image.save(buf, format="PNG")
        data = buf.getvalue()
        
        # Subir a R2 (persistente)
        _subir_imagen_r2(session_id, nombre, data)
        
        # También guardar localmente para acceso inmediato
        from llm import config as _cfg
        directorio = _cfg.IMAGENES_DIR / session_id
        directorio.mkdir(parents=True, exist_ok=True)
        ruta_local = directorio / nombre
        ruta_local.write_bytes(data)
        
        # Retornar key de R2 (no Path local)
        return _r2_key_imagen(session_id, nombre)
    except Exception:  # noqa: BLE001
        return None


def _render_uploader_con_paste(
    label: str,
    upload_key: str,
    paste_key: str,
    session_id: str,
    prefijo: str,
) -> Optional[str]:
    """Botón 📋 Pegar imagen desde portapapeles. Devuelve la key de R2 guardada o None."""
    if not _PASTE_DISPONIBLE:
        st.caption("paste N/A")
        return None
    
    try:
        resultado = _paste_btn(
            label="📋 Pegar imagen",
            key=paste_key,
            background_color="#1e293b",
            hover_background_color="#6366F1",
            errors="raise",
        )
        if resultado is not None and resultado.image_data is not None:
            return _guardar_imagen_pegada(resultado.image_data, session_id, prefijo)
    except Exception as exc:
        # NotAllowedError, SecurityError y otros errores de Clipboard API
        error_msg = str(exc)
        if "NotAllowedError" in error_msg or "not allowed" in error_msg.lower():
            st.warning(
                "⚠️ **No se pudo pegar desde portapapeles**\n\n"
                "Posibles causas:\n"
                "- Navegador bloqueó el acceso al portapapeles\n"
                "- Permisos de clipboard denegados\n"
                "- Conexión HTTP sin TLS (necesita HTTPS o localhost)\n\n"
                "**Alternativa:** usa el botón ⬆️ Subir para seleccionar archivo."
            )
        elif "SecurityError" in error_msg:
            st.warning(
                "⚠️ **Contexto inseguro detectado**\n\n"
                "El portapapeles solo funciona en HTTPS o localhost.\n"
                "**Alternativa:** usa el botón ⬆️ Subir."
            )
        else:
            # Otro tipo de error: mostrar pero sin crashear UI
            st.error(f"Error al pegar imagen: {exc}")
    
    return None


def _refs_personajes(proyecto: dict[str, Any], sid: str) -> list[Path]:
    """Devuelve hasta MAX_CHAR_REFS rutas de imágenes de personajes ya generadas.

    Busca primero en proyecto['imagenes_personaje'] (dict nombre->key_r2),
    luego en proyecto['imagenes_plano'] para los primeros planos generados.
    Omite archivos inexistentes o vacíos.
    """
    from llm.providers.gemini_images import MAX_CHAR_REFS

    rutas: list[Path] = []

    # 1. Imágenes de personajes explícitas (Paso 4) -- refs de personaje (hasta 4)
    for key_r2 in (proyecto.get("imagenes_personaje") or {}).values():
        # Convertir key de R2 a Path local (descarga si es necesario)
        p = asegurar_imagen_local(sid, str(key_r2))
        if p and p.is_file() and p.stat().st_size > 0:
            rutas.append(p)
        if len(rutas) >= MAX_CHAR_REFS:
            return rutas

    # 2. Fallback: primeras imágenes de planos ya generadas (misma sesión = consistencia aproximada)
    if len(rutas) < MAX_CHAR_REFS:
        imagenes_plano = proyecto.get("imagenes_plano") or {}
        for key_r2 in imagenes_plano.values():
            p = asegurar_imagen_local(sid, str(key_r2))
            if p and p.is_file() and p.stat().st_size > 0 and p not in rutas:
                rutas.append(p)
            if len(rutas) >= MAX_CHAR_REFS:
                break

    return rutas





def _sincronizar_raiz_a_parte_activa(proyecto: dict[str, Any]) -> None:
    """Escribe los campos del breakdown raíz de vuelta en partes[parte_activa-1].

    Debe llamarse inmediatamente después de cualquier modificación al breakdown raíz
    cuando el desglose es multipart, para que las ediciones persistan al cambiar de parte.
    """
    bd = proyecto.get("breakdown")
    if not isinstance(bd, dict):
        return
    partes = bd.get("partes")
    if not partes:
        return
    p_idx = int(bd.get("parte_activa", 1)) - 1
    p_idx = max(0, min(p_idx, len(partes) - 1))
    # Si partes[p_idx] apuntaba al mismo dict raíz (sesiones antiguas), clonar para evitar ciclos
    if partes[p_idx] is bd:
        partes[p_idx] = {k: v for k, v in bd.items() if k not in ("partes", "num_partes", "parte_activa")}
    for _k in ("scenes", "hooks", "selected_hook_id", "has_cta",
               "characters", "total_seconds", "sequence_summary"):
        if _k in bd:
            partes[p_idx][_k] = copy.deepcopy(bd[_k])


def _seleccionar_hook_p3(proyecto: dict[str, Any], hk: dict[str, Any], sid: str) -> None:

    """Callback pre-render para elegir hook y actualizar Escena 1 sin rerun extra."""

    breakdown = proyecto.get("breakdown")

    if isinstance(breakdown, dict):

        breakdown["selected_hook_id"] = hk.get("id")

        if breakdown.get("scenes"):

            breakdown["scenes"][0]["dialogues"] = copy.deepcopy(hk.get("dialogues") or [])

        proyecto["breakdown"] = breakdown

        proyecto["breakdown_editado"] = True

        _sincronizar_raiz_a_parte_activa(proyecto)

        rellenar_nombre_desde_breakdown(proyecto)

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

        st.caption("Personajes, selector de hook de Escena 1 y guion escena por escena.")

    with col_reg:

        st.write("")

        regenerar_click = st.button(

            "🔄 Regenerar",

            key=f"p3_regenerar_{sid}",

            use_container_width=True,

        )

    # Reintentos automáticos (máximo 2 intentos adicionales)
    max_auto_retries = 2
    retry_count_key = f"p3_retry_count_{sid}"

    if regenerar_click or (not proyecto.get("breakdown") and 
                           st.session_state.get(retry_count_key, 0) < max_auto_retries):

        # Resetear circuit breakers antes de cada intento
        from llm.orchestrator import reset_breaker
        for provider in ["deepseek", "gemini", "groq", "cohere", "openrouter"]:
            reset_breaker(provider)

        with st.status("Generando desglose escena por escena con IA…", expanded=True) as status:

            try:

                breakdown_dict = generar_desglose_ollama(proyecto)

                proyecto["breakdown"] = breakdown_dict

                proyecto["breakdown_editado"] = False

                rellenar_nombre_desde_breakdown(proyecto)

                marcar_paso_completo(proyecto, "desglose")

                guardar_sesion_proyecto(proyecto)

                st.session_state.pop(err_key, None)
                st.session_state.pop(retry_count_key, None)  # reset contador al éxito

                _limpiar_claves_widgets_prefijo(f"p3_dlg_{sid}_")

                _limpiar_claves_widgets_prefijo(f"p3_cta_toggle_{sid}")

                status.update(label="✅ Desglose generado", state="complete", expanded=False)
                
                # FASE 4: Mostrar divergencias detectadas
                divergencias = breakdown_dict.get("_divergencias") or []
                if divergencias:
                    from ui_warnings import mostrar_divergencias_en_ui
                    mostrar_divergencias_en_ui(divergencias)

            except Exception as exc:  # noqa: BLE001

                current_retry = st.session_state.get(retry_count_key, 0)
                st.session_state[retry_count_key] = current_retry + 1

                if st.session_state[retry_count_key] < max_auto_retries:
                    # Reintentar automáticamente
                    import time
                    status.update(
                        label=f"⚠️ Intento {current_retry + 1} falló, reintentando en 2s...",
                        state="running", expanded=True
                    )
                    time.sleep(2)
                    st.rerun()
                else:
                    # Agotar reintentos: mostrar error final
                    st.session_state[err_key] = str(exc)
                    st.session_state[err_key + "_detalle"] = getattr(exc, "detalle_tecnico", None)
                    status.update(label="❌ Error al generar desglose", state="error", expanded=True)

    if st.session_state.get(err_key) and not proyecto.get("breakdown"):

        st.error(f"No se pudo generar el desglose: {st.session_state[err_key]}")

        _detalle = st.session_state.get(err_key + "_detalle")

        if _detalle:

            with st.expander("Ver detalle técnico", expanded=False):

                st.code(_detalle, language=None)

        if st.button("🔄 Reintentar generación", type="primary", key=f"p3_retry_{sid}"):

            st.session_state.pop(err_key, None)
            st.session_state.pop(f"p3_retry_count_{sid}", None)  # resetear contador

            st.rerun()

        return

    breakdown = proyecto.get("breakdown")

    if not isinstance(breakdown, dict) or not breakdown.get("scenes"):

        st.warning("No hay un desglose disponible todavía.")

        return

    if st.session_state.get(err_key):

        st.error(f"Error al regenerar: {st.session_state.pop(err_key)}")

    _obj_dur_p3 = int(proyecto.get("duracion_s") or 60)
    _sug_dur_p3 = calcular_sugerencia_duracion(_obj_dur_p3, breakdown.get("duracion_sugerida_s"))
    if _sug_dur_p3 is not None and not breakdown.get("_duracion_sugerida_resuelta"):
        _motivo_p3 = str(breakdown.get("duracion_motivo") or "diálogos y pausas más naturales").strip()
        st.info(
            f"⏱️ **Ajuste de duración sugerido:** Tu objetivo actual es **{_obj_dur_p3}s**, pero al armar los "
            f"diálogos reales la IA recomienda **{_sug_dur_p3}s** ({_motivo_p3})."
        )
        _c3d1, _c3d2 = st.columns(2)
        with _c3d1:
            if st.button(f"✅ Usar {_sug_dur_p3}s y reajustar desglose", key=f"p3_aceptar_dur_{sid}", use_container_width=True):
                proyecto["duracion_s"] = _sug_dur_p3
                proyecto["breakdown"] = None
                guardar_sesion_proyecto(proyecto)
                st.rerun()
        with _c3d2:
            if st.button(f"Mantener {_obj_dur_p3}s", key=f"p3_mantener_dur_{sid}", use_container_width=True):
                breakdown["_duracion_sugerida_resuelta"] = True
                guardar_sesion_proyecto(proyecto)
                st.rerun()
    else:
        _total_real_p3 = sum(int(s.get("duration_sec") or 0) for s in (breakdown.get("scenes") or []))
        st.caption(
            f"⏱️ Duración evaluada: **{_obj_dur_p3}s** objetivo · suma real del desglose: **{_total_real_p3}s** (ritmo adecuado)."
        )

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

            borde = "var(--k-accent)" if es_hk else "var(--k-line-strong)"

            fondo = "rgba(99, 102, 241, 0.12)" if es_hk else "var(--k-surface-2)"

            cat_esc = html.escape(str(hk.get("categoria") or "Hook"))

            prev_esc = html.escape(str(hk.get("texto_preview") or ""))

            with col:

                st.markdown(md_html(f"""

                    <div style="border:1.5px solid {borde}; background:{fondo}; border-radius:var(--k-radius); padding:12px; min-height:115px; margin-bottom:6px; animation:kFadeInUp 340ms var(--k-ease) both; transition:border-color var(--k-dur) var(--k-ease);">

                        <div style="font-weight:700;font-size:var(--k-fs-base);color:{'var(--k-accent-text)' if es_hk else 'var(--k-text)'};">

                            {cat_esc} {"✅" if es_hk else ""}

                        </div>

                        <div style="font-size:13px;margin-top:6px;">{prev_esc}</div>

                    </div>

                    """), unsafe_allow_html=True)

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

                    # Si hay partes, escribir también en la parte activa para no perder al cambiar
                    _partes = proyecto["breakdown"].get("partes")
                    if _partes:
                        _p_idx = int(proyecto["breakdown"].get("parte_activa", 1)) - 1
                        _p_idx = max(0, min(_p_idx, len(_partes) - 1))
                        try:
                            _partes[_p_idx]["scenes"][i]["dialogues"][j]["text"] = nuevo_txt
                        except (IndexError, KeyError, TypeError):
                            pass

                    hubo_cambio_dialogo = True

    if hubo_cambio_dialogo:

        proyecto["breakdown_editado"] = True

        guardar_sesion_proyecto(proyecto)

    # --- Bloque 4: Cierre ---

    # --- Bloque 4: Cierre y secuencia ---
    st.subheader("4. Cierre y secuencia")

    # ── Selector de pestaña de partes (si el desglose es multipart) ──────────
    partes_lista = breakdown.get("partes")
    num_partes_bd = int(breakdown.get("num_partes") or 1)

    if partes_lista and num_partes_bd > 1:
        # La parte activa se guarda en breakdown para que el chat y pasos siguientes la lean.
        parte_actual_idx = int(breakdown.get("parte_activa", 1)) - 1  # 0-based para la lista
        parte_actual_idx = max(0, min(parte_actual_idx, num_partes_bd - 1))

        labels_tabs = [f"Parte {i + 1}" for i in range(num_partes_bd)]
        tabs = st.tabs(labels_tabs)

        for t_idx, tab in enumerate(tabs):
            with tab:
                bd_parte = partes_lista[t_idx]
                scenes_parte = bd_parte.get("scenes") or []
                total_s_parte = sum(int(s.get("duration_sec") or 0) for s in scenes_parte)
                seq_parte = " → ".join(f"E{s.get('id', j + 1)}" for j, s in enumerate(scenes_parte))

                # Parte pendiente: mostrar aviso y botón para generar
                if bd_parte.get("_estado") == "pendiente":
                    st.info(f"⏳ Parte {t_idx + 1} aún no ha sido generada.")
                    st.caption("Esta parte se generará cuando la solicites para mantener tiempos óptimos.")
                    if st.button(
                        f"▶️ Generar Parte {t_idx + 1}",
                        key=f"p3_gen_parte_{sid}_{t_idx}",
                        use_container_width=True,
                        type="primary",
                    ):
                        with st.spinner(f"Generando Parte {t_idx + 1} con Gemini…"):
                            try:
                                from pasos_llm import regenerar_parte as _regen_parte
                                _bd_nuevo = _regen_parte(proyecto, t_idx + 1)
                                _bd_nuevo["_estado"] = "ok"
                                proyecto["breakdown"]["partes"][t_idx] = _bd_nuevo
                                guardar_sesion_proyecto(proyecto)
                                st.success(f"✅ Parte {t_idx + 1} generada exitosamente.")
                                st.rerun()
                            except Exception as _e_gen:
                                st.error(f"No se pudo generar la Parte {t_idx + 1}: {_e_gen}")
                    continue  # no mostrar tarjetas (no hay escenas aún)
                
                # Parte fallida: mostrar aviso y botón de regenerar
                if bd_parte.get("_estado") == "fallida":
                    err_msg = bd_parte.get("_error", "El LLM no devolvió escenas válidas.")
                    st.error(f"⚠️ Parte {t_idx + 1} falló: {err_msg[:200]}")
                    if st.button(
                        f"🔄 Regenerar Parte {t_idx + 1}",
                        key=f"p3_regen_parte_{sid}_{t_idx}",
                        use_container_width=True,
                    ):
                        with st.spinner(f"Regenerando Parte {t_idx + 1}…"):
                            try:
                                from pasos_llm import regenerar_parte as _regen_parte
                                _bd_nuevo = _regen_parte(proyecto, t_idx + 1)
                                _bd_nuevo["_estado"] = "ok"
                                proyecto["breakdown"]["partes"][t_idx] = _bd_nuevo
                                # Si era la parte activa (o la única fallida), actualizar raíz
                                if int(proyecto["breakdown"].get("parte_activa", 1)) - 1 == t_idx:
                                    for _k in ("scenes", "hooks", "selected_hook_id", "has_cta",
                                               "characters", "total_seconds", "sequence_summary"):
                                        if _k in _bd_nuevo:
                                            proyecto["breakdown"][_k] = _bd_nuevo[_k]
                                # Si no hay parte activa válida, activar esta
                                _parte_activa_actual = int(proyecto["breakdown"].get("parte_activa", 1)) - 1
                                if not (proyecto["breakdown"].get("partes") or [{}])[_parte_activa_actual].get("scenes"):
                                    proyecto["breakdown"]["parte_activa"] = t_idx + 1
                                    for _k in ("scenes", "hooks", "selected_hook_id", "has_cta",
                                               "characters", "total_seconds", "sequence_summary"):
                                        if _k in _bd_nuevo:
                                            proyecto["breakdown"][_k] = _bd_nuevo[_k]
                                guardar_sesion_proyecto(proyecto)
                                st.success(f"✅ Parte {t_idx + 1} regenerada.")
                                st.rerun()
                            except Exception as _e_regen:
                                st.error(f"No se pudo regenerar: {_e_regen}")
                    continue  # no mostrar tarjetas de escena (no hay)

                st.info(f"🎬 **{seq_parte}** · **{total_s_parte}s**")

                # Tarjetas de escena de esta parte
                for i, sc in enumerate(scenes_parte):
                    titulo_exp = f"ESCENA {sc.get('id', i + 1)} → {sc.get('titulo', '')} → {sc.get('duration_sec', 8)}s"
                    with st.expander(titulo_exp, expanded=(i == 0 and t_idx == parte_actual_idx)):
                        presentes = sc.get("characters_present") or []
                        etiquetas_p = [
                            f"{cid} ({char_map[cid]['nombre']})" if cid in char_map else str(cid)
                            for cid in presentes
                        ]
                        if etiquetas_p:
                            st.markdown(_render_chips_html(etiquetas_p, acento="#10B981"), unsafe_allow_html=True)
                        st.caption(
                            f"Encuadre: **{sc.get('encuadre', 'plano medio')}** · "
                            f"Escenario: **{sc.get('escenario', '—')}**"
                        )
                        st.write(sc.get("action") or "")
                        for dlg in (sc.get("dialogues") or []):
                            st.markdown(f"**{dlg.get('character_id', '')}:** {dlg.get('text', '')}")

                # Botón para activar esta parte en el pipeline
                if t_idx != parte_actual_idx:
                    if st.button(
                        f"▶ Trabajar con Parte {t_idx + 1}",
                        key=f"p3_activar_parte_{sid}_{t_idx}",
                        use_container_width=True,
                    ):
                        # Antes de cambiar, guardar el estado actual del raíz en la parte que se deja
                        # para no perder ediciones hechas mientras esa parte estaba activa.
                        for _k in ("scenes", "hooks", "selected_hook_id", "has_cta",
                                   "characters", "total_seconds", "sequence_summary"):
                            if _k in proyecto["breakdown"]:
                                partes_lista[parte_actual_idx][_k] = proyecto["breakdown"][_k]

                        proyecto["breakdown"]["parte_activa"] = t_idx + 1
                        # Propagar scenes/hooks/has_cta de la parte activa al nivel raíz
                        # para que el chat y pasos siguientes no necesiten saber de partes.
                        bd_act = partes_lista[t_idx]
                        for _k in ("scenes", "hooks", "selected_hook_id", "has_cta",
                                   "characters", "total_seconds", "sequence_summary"):
                            if _k in bd_act:
                                proyecto["breakdown"][_k] = bd_act[_k]
                        proyecto["breakdown_editado"] = True
                        guardar_sesion_proyecto(proyecto)
                        # Limpiar widgets de diálogos y toggles antes de cambiar de parte
                        _limpiar_claves_widgets_prefijo(f"p3_dlg_{sid}_")
                        _limpiar_claves_widgets_prefijo(f"p3_cta_toggle_{sid}")
                        st.rerun()
                else:
                    st.success(f"✅ Parte {t_idx + 1} activa en el pipeline")

        # Resumen global
        total_global = sum(
            sum(int(s.get("duration_sec") or 0) for s in (p.get("scenes") or []))
            for p in partes_lista
        )
        st.info(f"📊 Total global: **{num_partes_bd} partes** · **{total_global}s**")

    else:
        # ── Desglose de una sola parte (flujo original) ───────────────────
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

        # Aviso multipart: viene del breakdown (calculado en pasos_llm.py con total_sec real).
        # Si no viene (proyectos guardados antes de esta versión), recalcula con la misma fórmula.
        _aviso_mp = breakdown.get("aviso_multipart")
        _partes_mp = int(breakdown.get("partes_sugeridas") or 1)
        if not _aviso_mp:
            _dur_obj = int(proyecto.get("duracion_s") or 0)
            _n_sc = len(scenes)
            if _dur_obj > 0 and _n_sc > 0:
                _dur_real = int(total_seconds) if total_seconds else _n_sc * 6
                if _dur_real > _dur_obj * 1.15:
                    _partes_mp = max(2, -(-_dur_real // _dur_obj))
                    _aviso_mp = (
                        f"Esta historia tiene {_n_sc} escenas "
                        f"({_dur_real}s duración estimada). "
                        f"Tu objetivo es {_dur_obj}s. "
                        f"Se recomienda dividirla en {_partes_mp} partes con continuidad "
                        f"para mantener escenas de 6-8s."
                    )
        if _aviso_mp:
            st.warning(
                f"⚠️ **Historia larga — se recomienda {_partes_mp} partes**\n\n"
                f"{_aviso_mp}\n\n"
                "Regenera el desglose para obtener las partes separadas automáticamente."
            )

        # Aviso tope corto: el guard de 8s recortó escenas y el total quedó por debajo del objetivo.
        _aviso_tope = breakdown.get("aviso_tope_corto")
        if _aviso_tope:
            _dur_obj_tc = int(proyecto.get("duracion_s") or 0)
            st.warning(
                f"⚠️ **Desglose corto** — suma {total_seconds}s de {_dur_obj_tc}s objetivo\n\n"
                f"{_aviso_tope}"
            )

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

                _sincronizar_raiz_a_parte_activa(proyecto)

                rellenar_nombre_desde_breakdown(proyecto)

                marcar_paso_completo(proyecto, "desglose")

                guardar_sesion_proyecto(proyecto)

                st.session_state.pop(err_key, None)

                _limpiar_claves_widgets_prefijo(f"p3_dlg_{sid}_")

                _limpiar_claves_widgets_prefijo(f"p3_cta_toggle_{sid}")

                status.update(label="✅ Desglose actualizado", state="complete", expanded=False)

                st.rerun()

            except Exception as exc:  # noqa: BLE001

                status.update(label="❌ Error al revisar desglose", state="error", expanded=True)

                _mostrar_error_llm(exc, "No se pudo revisar el desglose", use_expander=False)

    st.divider()

    col_g1, col_g2 = st.columns(2)

    with col_g1:

        if st.button("💾 Guardar desglose", key=f"p3_btn_guardar_{sid}", use_container_width=True):

            proyecto["breakdown"] = breakdown

            proyecto["breakdown_editado"] = True

            _sincronizar_raiz_a_parte_activa(proyecto)

            rellenar_nombre_desde_breakdown(proyecto)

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

    render_chat_asistente(proyecto, 'desglose')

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

    c1, c2, _ = _CATEGORIA_PALETAS.get(categoria, ("#1F2937", "#6366F1", "🎨"))

    titulo_esc = html.escape(titulo)

    subtitulo = str((estilo_data or {}).get("nombre") or categoria)

    cat_esc = html.escape(subtitulo)

    st.markdown(md_html(f"""

        <div style="height:{altura_px}px; border-radius:var(--k-radius); background:linear-gradient(135deg, {c1} 0%, {c2} 100%); display:flex; flex-direction:column; align-items:center; justify-content:center; color:#FFFFFF; text-align:center; padding:12px; margin-bottom:8px; box-shadow:inset 0 0 0 1px rgba(255,255,255,0.18);">

            <div style="font-size:52px;line-height:1.1;">{icono}</div>

            <div style="font-weight:700;font-size:var(--k-fs-md);margin-top:8px;">{titulo_esc}</div>

            <div style="font-size:var(--k-fs-xs);opacity:0.9;margin-top:2px;">{cat_esc}</div>

        </div>

        """), unsafe_allow_html=True)

def _render_paso_4_personajes(proyecto: dict[str, Any]) -> None:

    sid = proyecto["session_id"]

    err_key = f"p4_error_{sid}"

    estilo_data = proyecto.get("estilo_data") or {}

    col_tit, col_reg = st.columns([4, 1])

    with col_tit:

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

                st.session_state[err_key + "_detalle"] = getattr(exc, "detalle_tecnico", None)

                status.update(label="❌ Error al generar personajes", state="error", expanded=True)

    if st.session_state.get(err_key) and not tiene_datos:

        st.error(f"No se pudieron generar los personajes: {st.session_state[err_key]}")

        _detalle = st.session_state.get(err_key + "_detalle")

        if _detalle:

            with st.expander("Ver detalle técnico", expanded=False):

                st.code(_detalle, language=None)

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

    def _img_p4(q: dict[str, Any], q_idx: int) -> Optional[Path]:
        _nombre = str(q.get("nombre") or f"Personaje {q_idx + 1}")
        _nombre_key = _nombre.lower().replace(" ", "_")
        _pid = str(q.get("id") or "")
        
        # Buscar imagen en proyecto["imagenes_personaje"] con múltiples claves
        _imgs = proyecto.get("imagenes_personaje") or {}
        _ruta = (
            _imgs.get(_nombre)  # Por nombre exacto
            or _imgs.get(_nombre_key)  # Por nombre normalizado
            or _imgs.get(_pid)  # Por ID del personaje
        )
        
        if _ruta:
            p = asegurar_imagen_local(sid, str(_ruta))
            if p:
                return p
        
        # Fallback: buscar por prompt en imágenes ya generadas
        _pref = str(q.get("prompt_visual_final") or q.get("ancla_consistencia") or "").strip()
        if _pref:
            return imagen_existente(_pref, sid, f"personaje_{_nombre_key}")
        return None

    def _limpiar_keys_p4(q_idx: int) -> None:
        for _k in ("resumen", "apariencia", "vestuario", "expresiones", "ancla", "reglas"):
            st.session_state.pop(f"p4_{_k}_{sid}_{q_idx}", None)
        st.session_state.pop(f"p4_prompt_{sid}_{q_idx}", None)

    _inyectar_css_g()
    sel_key = f"p4sel_{sid}"
    galeria_items = []
    for _gi, _g in enumerate(lista):
        _gimg = _img_p4(_g, _gi)
        galeria_items.append({
            "nombre": str(_g.get("nombre") or f"Personaje {_gi + 1}"),
            "rol": str(_g.get("rol") or "protagonista"),
            "img": str(_gimg) if _gimg else None,
        })
    col_gal, col_ed = st.columns([1, 5], gap="small")
    with col_gal:
        idx = render_galeria_g(galeria_items, sel_key, f"p4_{sid}", emoji=icono_estilo)
    with col_ed:
        p = lista[idx]
        nombre = str(p.get("nombre") or f"Personaje {idx + 1}")
        rol = str(p.get("rol") or "protagonista")
        nombre_key = nombre.lower().replace(" ", "_")
        img_ref_previa = _img_p4(p, idx)
        prompt_ref = str(p.get("prompt_visual_final") or p.get("ancla_consistencia") or "").strip()

        with st.container(border=True, key=f"p4_card_{sid}_{idx}"):
            render_strip_g(
                nombre, rol,
                spec=f"{idx + 1}/{len(lista)} · {icono_estilo}",
                resumen=str(p.get("resumen_narrativo") or "")[:140],
                completado=img_ref_previa is not None,
            )
            col_img, col_a, col_b = grid_g()
            with col_img:
                if img_ref_previa is not None:
                    st.image(str(img_ref_previa), use_column_width=True)
                    _vis_k4 = f"p4_vis_{sid}_{idx}"
                    _vval_map = proyecto.setdefault("validaciones_visuales", {})
                    _p4_id = f"pers_{p.get('id') or idx}"
                    if st.button("🔍 Verificar coherencia", key=f"p4_verif_{sid}_{idx}", use_container_width=True):
                        with st.spinner("Verificando imagen con Gemini…"):
                            from produccion import verificar_coherencia_imagen
                            _res4 = verificar_coherencia_imagen(
                                img_ref_previa,
                                "personaje",
                                f"{nombre} ({rol}) — {prompt_ref}",
                                str(estilo_data.get("nombre") or ""),
                            )
                            st.session_state[_vis_k4] = _res4
                            _vval_map[_p4_id] = _res4
                            guardar_sesion_proyecto(proyecto)
                    _res_v4 = st.session_state.get(_vis_k4) or _vval_map.get(_p4_id)
                    if isinstance(_res_v4, dict):
                        if _res_v4.get("coherente"):
                            st.success(f"✅ {_res_v4.get('resumen') or 'Coherente con la ficha.'}")
                        else:
                            _probs4 = "; ".join(_res_v4.get("problemas") or [])
                            st.warning(f"⚠️ {_res_v4.get('resumen') or 'Posible incoherencia'}" + (f": {_probs4}" if _probs4 else ""))
                else:
                    _render_placeholder_visual(nombre, estilo_data, icono=icono_estilo, altura_px=210)
                st.caption(franja_ok_g(img_ref_previa is not None))
                if prompt_ref:
                    boton_copiar(prompt_ref, key=f"p4_btn_copy_{sid}_{idx}")
                st.text_input(
                    "✏️ Qué cambiar (opcional)",
                    key=f"p4_instr_{sid}_{idx}",
                    placeholder="Ej: que sea delfín, no pulpo",
                )
                if st.button(f"🔄 Regenerar {nombre}", key=f"p4_btn_regen_{sid}_{idx}", use_container_width=True):
                    _pid = str(p.get("id") or "")
                    import copy as _copy
                    _instr = str(st.session_state.get(f"p4_instr_{sid}_{idx}") or "").strip()
                    _proyecto_mini = _copy.deepcopy(proyecto)
                    if _instr:
                        _proyecto_mini["regen_instruccion"] = _instr

                    def _solo_p(lst):
                        lst = lst or []
                        if not _pid:
                            return lst
                        _m = [q for q in lst if str(q.get("id") or "") == _pid]
                        return _m or lst

                    if _proyecto_mini.get("breakdown"):
                        _proyecto_mini["breakdown"]["characters"] = _solo_p(_proyecto_mini["breakdown"].get("characters"))
                    if _proyecto_mini.get("version_elegida"):
                        _proyecto_mini["version_elegida"]["personajes"] = _solo_p(_proyecto_mini["version_elegida"].get("personajes"))
                    if _proyecto_mini.get("ficha_maestra"):
                        _proyecto_mini["ficha_maestra"]["personajes"] = _solo_p(_proyecto_mini["ficha_maestra"].get("personajes"))
                    _proyecto_mini["personajes_borrador"] = [p]
                    _proyecto_mini["personajes_completos"] = None
                    with st.spinner(f"Regenerando {nombre}..."):
                        try:
                            _fichas, _ = generar_personajes_ollama(_proyecto_mini)
                            _ficha_nueva = None
                            for _f in (_fichas or []):
                                _fn = str(_f.get("nombre") or "")
                                _fid = str(_f.get("id") or "")
                                if (_pid and _fid == _pid) or _fn.lower() == nombre.lower():
                                    _ficha_nueva = _f
                                    break
                            if _ficha_nueva is None and _fichas:
                                _ficha_nueva = _fichas[0]
                                _ficha_nueva["nombre"] = nombre
                                if _pid:
                                    _ficha_nueva["id"] = _pid
                            if _ficha_nueva is not None:
                                _lista = list(proyecto.get("personajes_completos") or proyecto.get("personajes_borrador") or [])
                                _sustituido = False
                                for _i, _pl in enumerate(_lista):
                                    _plid = str(_pl.get("id") or "")
                                    _pln = str(_pl.get("nombre", "")).lower()
                                    if (_pid and _plid == _pid) or _pln == nombre.lower():
                                        _lista[_i] = _ficha_nueva
                                        _sustituido = True
                                        break
                                if not _sustituido and idx < len(_lista):
                                    _lista[idx] = _ficha_nueva
                                if proyecto.get("personajes_completos"):
                                    proyecto["personajes_completos"] = _lista
                                else:
                                    proyecto["personajes_borrador"] = _lista
                                _limpiar_keys_p4(idx)
                                st.session_state[sel_key] = min(idx, len(_lista) - 1)
                                guardar_sesion_proyecto(proyecto)
                                st.rerun()
                            else:
                                st.error("El LLM no devolvió ficha para este personaje.")
                        except Exception as _exc:
                            st.error(f"Error: {_exc}")
                if st.button(f"🗑️ Eliminar {nombre}", key=f"p4_btn_del_{sid}_{idx}", use_container_width=True):
                    _lista = list(proyecto.get("personajes_completos") or proyecto.get("personajes_borrador") or [])
                    _pid = str(p.get("id") or "")
                    _lista = [
                        _pl for _i, _pl in enumerate(_lista)
                        if not (
                            (_i == idx)
                            or (_pid and str(_pl.get("id") or "") == _pid)
                            or str(_pl.get("nombre", "")).lower() == nombre.lower()
                        )
                    ]
                    if proyecto.get("personajes_completos"):
                        proyecto["personajes_completos"] = _lista
                    else:
                        proyecto["personajes_borrador"] = _lista
                    proyecto.setdefault("imagenes_personaje", {}).pop(nombre, None)
                    _limpiar_claves_widgets_prefijo(f"p4_")
                    st.session_state[sel_key] = 0
                    guardar_sesion_proyecto(proyecto)
                    st.rerun()
                ruta_nueva = _render_uploader_con_paste(
                    "⬆️ Subir / 📋 Pegar imagen",
                    upload_key=f"p4_upload_{sid}_{idx}",
                    paste_key=f"p4_paste_{sid}_{idx}",
                    session_id=sid,
                    prefijo=f"personaje_{nombre_key}",
                )
                if ruta_nueva:
                    proyecto.setdefault("imagenes_personaje", {})[nombre] = ruta_nueva
                    guardar_sesion_proyecto(proyecto)
                    # Mostrar imagen: traer de R2 si es necesario
                    ruta_local = asegurar_imagen_local(sid, ruta_nueva)
                    if ruta_local and ruta_local.exists():
                        st.image(str(ruta_local), caption=f"Ref · {nombre}", use_column_width=True)
                    st.success("Imagen guardada.")
                _render_bloque_prompt_imagen(
                    prompt_ref,
                    titulo="Prompt para la imagen de referencia",
                    key=f"p4_prompt_img_{sid}_{idx}",
                )
            with col_a:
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
            with col_b:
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
                boton_copiar(prompt_final, etiqueta="📋 Copiar", key=f"p4_copy_{sid}_{idx}")

    # Reconstruir los edits de TODOS los personajes desde session_state
    def _edit_p4(q_idx: int, q: dict[str, Any]) -> dict[str, Any]:
        actualizado = dict(q)
        _sk = st.session_state
        actualizado["resumen_narrativo"] = str(_sk.get(f"p4_resumen_{sid}_{q_idx}", q.get("resumen_narrativo") or ""))
        actualizado["apariencia"] = str(_sk.get(f"p4_apariencia_{sid}_{q_idx}", q.get("apariencia") or ""))
        actualizado["vestuario"] = str(_sk.get(f"p4_vestuario_{sid}_{q_idx}", q.get("vestuario") or ""))
        actualizado["expresiones"] = str(_sk.get(f"p4_expresiones_{sid}_{q_idx}", q.get("expresiones") or ""))
        ancla_q = str(_sk.get(f"p4_ancla_{sid}_{q_idx}", q.get("ancla_consistencia") or ""))
        actualizado["ancla_consistencia"] = ancla_q
        reglas_q = str(_sk.get(
            f"p4_reglas_{sid}_{q_idx}",
            "\n".join(str(r) for r in (q.get("reglas_continuidad") or [])),
        ))
        actualizado["reglas_continuidad"] = [ln.strip() for ln in reglas_q.splitlines() if ln.strip()]
        prompt_q = _sk.get(f"p4_prompt_{sid}_{q_idx}")
        if prompt_q is None:
            prompt_q = str(q.get("prompt_visual_final") or ensamblar_prompt_personaje(ancla_q, estilo_data))
        actualizado["prompt_visual_final"] = str(prompt_q)
        return actualizado

    personajes_editados = [_edit_p4(_i, _q) for _i, _q in enumerate(lista)]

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

    render_chat_asistente(proyecto, 'personajes')

# --- NUEVO PASO 5 ---

# Paso 5 · Escenarios (Extracción sin LLM + prompts ensamblados)

# ---------------------------------------------------------------------------


def _personajes_por_escenario(proyecto: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Mapea escena_id (str) -> fichas de personajes que aparecen en ella."""
    scenes = (proyecto.get("breakdown") or {}).get("scenes") or []
    fichas = list(proyecto.get("personajes_completos") or proyecto.get("personajes_borrador") or [])
    ficha_por_id = {str(f.get("id") or "").lower(): f for f in fichas}
    ficha_por_nombre = {str(f.get("nombre") or "").lower(): f for f in fichas}
    out: dict[str, list[dict[str, Any]]] = {}
    for sc in scenes:
        sc_id = str(sc.get("id") or "").strip()
        if not sc_id:
            continue
        presentes = [str(x).strip() for x in (sc.get("characters_present") or []) if str(x).strip()]
        for d in (sc.get("dialogues") or []):
            _h = str(d.get("character_id") or "").strip()
            if _h and _h not in presentes:
                presentes.append(_h)
        bucket = out.setdefault(sc_id, [])
        for pid in presentes:
            f = ficha_por_id.get(pid.lower()) or ficha_por_nombre.get(pid.lower())
            if f and not any(str(x.get("id") or "") == str(f.get("id") or "") for x in bucket):
                bucket.append(f)
    return out


def _bloque_personajes_escena(fichas: list[dict[str, Any]]) -> str:
    """Texto listo para copiar: quién es cada personaje de la escena, por nombre.

    Formato optimizado para Gemini:
    - Usa prompt_visual_final del personaje si está disponible (generado en paso 4)
    - Fallback a ancla_consistencia, luego apariencia
    - Incluye instrucción para referenciar la imagen adjunta si el personaje tiene imagen
    """
    lineas = ["CHARACTERS IN THIS SCENE"]
    for f in fichas:
        nombre = str(f.get("nombre") or "")
        pid = str(f.get("id") or "")
        rol = str(f.get("rol") or "")
        # Prioridad: ancla_consistencia (rasgos puros del personaje, sin marco de fondo blanco/reference sheet) > apariencia > prompt_visual_final
        ancla = str(f.get("ancla_consistencia") or "").strip()
        ap_es = str(f.get("apariencia") or "").strip()
        pvf = str(f.get("prompt_visual_final") or "").strip()
        desc = ancla
        if not desc and ap_es:
            desc = ap_es.encode("utf-8", errors="replace").decode("utf-8")[:200]
        if not desc:
            desc = pvf
        linea = f"- {nombre} ({pid}), {rol}"
        if desc:
            # Truncar a 300 chars para no sobrecargar el prompt
            linea += f": {desc[:300]}"
        lineas.append(linea)
    return "\n".join(lineas) if len(lineas) > 1 else ""


def _reemplazar_ids_personaje(texto: str, fichas: list[dict[str, Any]]) -> str:
    """Reemplaza P1, P2... en el texto por el nombre real del personaje.

    Ejemplo: "P1 está sentado..." -> "Leo (diamond head) está sentado..."
    Solo reemplaza IDs que coincidan con fichas reales.
    """
    import re
    resultado = texto
    for f in fichas:
        pid = str(f.get("id") or "").strip()
        nombre = str(f.get("nombre") or "").strip()
        if pid and nombre and re.match(r"^P\d+$", pid):
            # Reemplaza "P1 " al inicio o precedido de espacio, coma, etc.
            resultado = re.sub(
                rf"\b{re.escape(pid)}\b",
                nombre,
                resultado,
            )
    return resultado


def _render_paso_5_escenarios(proyecto: dict[str, Any]) -> None:

    sid = proyecto["session_id"]

    estilo_data = proyecto.get("estilo_data") or {}

    scenes = (proyecto.get("breakdown") or {}).get("scenes") or []

    col_tit, col_reg = st.columns([4, 1])

    with col_tit:

        _n_esc = len(proyecto.get("escenarios") or proyecto.get("escenarios_borrador") or [])
        st.caption(f"{_n_esc} escenas · cada una con su prompt visual individual")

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

        # Enriquecer SIEMPRE con IA (tanto primera vez como regenerar)
        with st.status("✨ Enriqueciendo escenarios con IA", expanded=True) as status_esc:

            try:

                _ver_p5 = proyecto.get("version_elegida") or {}
                _ctx_p5 = f"{_ver_p5.get('titulo','')}: {_ver_p5.get('sinopsis','')[:240]}".strip(": ")
                extraidos = enriquecer_escenarios_ollama(

                    extraidos, estilo_data=estilo_data,

                    idioma=str(proyecto.get("idioma") or "es-419"),

                    contexto_historia=_ctx_p5,

                    personajes_fichas=proyecto.get("personajes_completos") or [],

                    tono=str(_ver_p5.get("tono") or ""),

                )

                status_esc.update(label="✨ Escenarios enriquecidos", state="complete", expanded=False)

            except Exception as exc_esc:  # noqa: BLE001

                status_esc.update(label=f"⚠️ Usando extracción básica ({exc_esc})", state="error", expanded=False)

        # Siempre reemplaza ambas claves al regenerar para evitar que datos viejos persistan
        proyecto["escenarios_borrador"] = extraidos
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

    def _img_p5(esc: dict[str, Any], q_idx: int) -> Optional[Path]:
        esc_id_str = str(esc.get("id") or q_idx)
        _ruta = (proyecto.get("imagenes_escenario") or {}).get(esc_id_str)
        if _ruta:
            p = asegurar_imagen_local(sid, str(_ruta))
            if p:
                return p
        esc_key = str(esc.get("id") or f"esc_{q_idx}").lower().replace(" ", "_")
        _pref = str(esc.get("prompt_visual_final") or esc.get("descripcion_visual") or "").strip()
        if _pref:
            return imagen_existente(_pref, sid, f"escenario_{esc_key}")
        return None

    _inyectar_css_g()
    sel_key = f"p5sel_{sid}"
    galeria_items = []
    for _gi, _g in enumerate(lista_esc):
        _gimg = _img_p5(_g, _gi)
        galeria_items.append({
            "nombre": str(_g.get("nombre") or f"Escenario {_gi + 1}"),
            "rol": str(_g.get("id") or f"E{_gi + 1}"),
            "img": str(_gimg) if _gimg else None,
        })
    col_gal, col_ed = st.columns([1, 5], gap="small")
    with col_gal:
        idx = render_galeria_g(galeria_items, sel_key, f"p5_{sid}", emoji="🎬")
    with col_ed:
        esc = lista_esc[idx]
        nombre_esc = str(esc.get("nombre") or f"Escenario {idx + 1}")
        esc_key = str(esc.get("id") or f"esc_{idx}").lower().replace(" ", "_")
        esc_id_str = str(esc.get("id") or idx)
        img_esc_previa = _img_p5(esc, idx)
        prompt_esc_ref = str(esc.get("prompt_visual_final") or esc.get("descripcion_visual") or "").strip()
        _fichas_esc = _personajes_por_escenario(proyecto).get(
            str(esc.get("escena_id") or esc.get("id") or ""), []
        )

        with st.container(border=True, key=f"p5_card_{sid}_{idx}"):
            render_strip_g(
                f"{esc.get('id', f'E{idx + 1}')} · {nombre_esc}",
                str(esc.get("lugar_base") or ""),
                spec=f"{idx + 1}/{len(lista_esc)}",
                resumen=str(esc.get("descripcion_visual") or "")[:140],
                completado=img_esc_previa is not None,
            )
            col_img, col_a, col_b = grid_g()
            with col_img:
                if img_esc_previa is not None:
                    st.image(str(img_esc_previa), use_column_width=True)
                    _vis_k5 = f"p5_vis_{sid}_{idx}"
                    _vval_map5 = proyecto.setdefault("validaciones_visuales", {})
                    _p5_id = f"esc_{esc.get('id') or idx}"
                    if st.button("🔍 Verificar coherencia", key=f"p5_verif_{sid}_{idx}", use_container_width=True):
                        with st.spinner("Verificando escenario con Gemini…"):
                            from produccion import verificar_coherencia_imagen
                            _res5 = verificar_coherencia_imagen(
                                img_esc_previa,
                                "escenario",
                                f"{nombre_esc} — {prompt_esc_ref}",
                                str(estilo_data.get("nombre") or ""),
                            )
                            st.session_state[_vis_k5] = _res5
                            _vval_map5[_p5_id] = _res5
                            guardar_sesion_proyecto(proyecto)
                    _res_v5 = st.session_state.get(_vis_k5) or _vval_map5.get(_p5_id)
                    if isinstance(_res_v5, dict):
                        if _res_v5.get("coherente"):
                            st.success(f"✅ {_res_v5.get('resumen') or 'Coherente con el escenario.'}")
                        else:
                            _probs5 = "; ".join(_res_v5.get("problemas") or [])
                            st.warning(f"⚠️ {_res_v5.get('resumen') or 'Posible incoherencia'}" + (f": {_probs5}" if _probs5 else ""))
                else:
                    _render_placeholder_visual(nombre_esc, estilo_data, icono="🎬", altura_px=195)
                st.caption(franja_ok_g(img_esc_previa is not None))
                if prompt_esc_ref:
                    boton_copiar(prompt_esc_ref, key=f"p5_btn_copy_{sid}_{idx}")
                if st.button(f"🔄 Regenerar {nombre_esc}", key=f"p5_btn_regen_{sid}_{idx}", use_container_width=True):
                    with st.spinner(f"Regenerando {nombre_esc}..."):
                        try:
                            # Reconstruir la escena base desde el desglose original para no re-enviar texto contaminado
                            _esc_id_orig = esc.get("escena_id")
                            _scene_orig = next(
                                (sc for sc in scenes if str(sc.get("id")) == str(_esc_id_orig)),
                                None,
                            )
                            _esc_base = (
                                extraer_escenarios_unicos([_scene_orig], estilo_data=estilo_data)[0]
                                if _scene_orig is not None
                                else dict(esc)
                            )
                            _esc_base["id"] = esc.get("id") or _esc_base.get("id")
                            _ver_p5i = proyecto.get("version_elegida") or {}
                            _ctx_p5i = f"{_ver_p5i.get('titulo','')}: {_ver_p5i.get('sinopsis','')[:240]}".strip(": ")
                            _esc_lista = enriquecer_escenarios_ollama(
                                [_esc_base], estilo_data=estilo_data,
                                idioma=str(proyecto.get("idioma") or "es-419"),
                                contexto_historia=_ctx_p5i,
                                personajes_fichas=proyecto.get("personajes_completos") or [],
                                tono=str(_ver_p5i.get("tono") or ""),
                            )
                            if _esc_lista:
                                _escenarios = list(proyecto.get("escenarios") or proyecto.get("escenarios_borrador") or [])
                                _escenarios[idx] = _esc_lista[0]
                                if proyecto.get("escenarios"):
                                    proyecto["escenarios"] = _escenarios
                                else:
                                    proyecto["escenarios_borrador"] = _escenarios
                                guardar_sesion_proyecto(proyecto)
                                st.session_state.pop(f"p5_desc_{sid}_{idx}", None)
                                st.session_state.pop(f"p5_prompt_{sid}_{idx}", None)
                                st.rerun()
                        except Exception as _exc:
                            st.error(f"Error: {_exc}")
                ruta_nueva = _render_uploader_con_paste(
                    "⬆️ Subir / 📋 Pegar imagen",
                    upload_key=f"p5_upload_{sid}_{idx}",
                    paste_key=f"p5_paste_{sid}_{idx}",
                    session_id=sid,
                    prefijo=f"escenario_{esc_key}",
                )
                if ruta_nueva:
                    proyecto.setdefault("imagenes_escenario", {})[esc_id_str] = ruta_nueva
                    guardar_sesion_proyecto(proyecto)
                    # Mostrar imagen: traer de R2 si es necesario
                    ruta_local = asegurar_imagen_local(sid, ruta_nueva)
                    if ruta_local and ruta_local.exists():
                        st.image(str(ruta_local), caption=f"Ref · {nombre_esc}", use_column_width=True)
                    st.success("Imagen guardada.")
                _render_bloque_prompt_imagen(
                    prompt_esc_ref,
                    titulo="Prompt para la imagen del escenario",
                    key=f"p5_prompt_img_{sid}_{idx}",
                )
            with col_a:
                dur_esc = esc.get("duracion_s")
                meta = []
                if dur_esc:
                    meta.append(f"⏱ {dur_esc}s")
                if meta:
                    st.caption("  ·  ".join(meta))
                planos_tags = [f"Escena {pid}" for pid in (esc.get("planos_que_lo_usan") or [])]
                if planos_tags:
                    st.markdown(
                        _render_chips_html(planos_tags, acento="#6366F1"),
                        unsafe_allow_html=True,
                    )
                desc_prev = str(esc.get("descripcion_visual") or "")
                desc_nueva = st.text_area(
                    "Descripción visual",
                    value=desc_prev,
                    height=95,
                    key=f"p5_desc_{sid}_{idx}",
                )
                if _fichas_esc:
                    _imgs_pers = proyecto.get("imagenes_personaje") or {}

                    def _ruta_imagen_personaje(ficha: dict[str, Any]) -> "Optional[Path]":
                        """Busca la imagen del personaje: primero en imagenes_personaje,
                        luego via imagen_existente por prompt. Devuelve Path real."""
                        _pn_f = str(ficha.get("nombre") or "")
                        _pid_f = str(ficha.get("id") or "")
                        _pnkey_f = _pn_f.lower().replace(" ", "_")
                        
                        # Buscar con múltiples claves (nombre, nombre_key, ID)
                        _ruta_reg = (
                            _imgs_pers.get(_pn_f)  # Por nombre exacto
                            or _imgs_pers.get(_pnkey_f)  # Por nombre normalizado
                            or _imgs_pers.get(_pid_f)  # Por ID
                        )
                        
                        if _ruta_reg:
                            _p = asegurar_imagen_local(sid, str(_ruta_reg))
                            if _p:
                                return _p
                        
                        # Fallback: buscar por prompt en disco/R2 (igual que paso 4)
                        _pref_f = str(
                            ficha.get("prompt_visual_final")
                            or ficha.get("ancla_consistencia")
                            or ""
                        ).strip()
                        if _pref_f:
                            return imagen_existente(_pref_f, sid, f"personaje_{_pnkey_f}")
                        return None

                    # Chips inline estilo L: texto + "📋 img" si tiene imagen (disco O R2)
                    _chips_l: list[str] = []
                    for _f in _fichas_esc:
                        _pn = str(_f.get("nombre") or "?")
                        _pid2 = str(_f.get("id") or "")
                        _tiene = bool(_ruta_imagen_personaje(_f))
                        _label = f"🐙 {_pn} ({_pid2})" + (" · 📋" if _tiene else " · ⬜")
                        _chips_l.append(_label)
                    st.markdown(
                        _render_chips_html(_chips_l, acento="#7C3AED"),
                        unsafe_allow_html=True,
                    )
                    # Botones de copiar imagen por personaje
                    for _ci, _f in enumerate(_fichas_esc):
                        _pn = str(_f.get("nombre") or "")
                        _p = _ruta_imagen_personaje(_f)
                        
                        # Debug: mostrar estado de búsqueda
                        if not _p:
                            st.caption(f"⬜ {_pn} (sin imagen guardada)")
                            continue
                        
                        try:
                            _mtime = int(_p.stat().st_mtime_ns)
                            _uri = imagen_uri(sid, str(_p), _mtime)
                            if _uri:
                                boton_copiar_imagen(_uri, etiqueta=f"📋 {_pn}", key=f"p5_img_{sid}_{idx}_{_ci}")
                            else:
                                st.caption(f"⚠️ {_pn} (error al generar URI)")
                        except Exception as _e_img:
                            st.caption(f"❌ {_pn} (error: {type(_e_img).__name__})")
            with col_b:
                prompt_key = f"p5_prompt_{sid}_{idx}"
                _lugar_base = str(esc.get("lugar_base") or "")
                if desc_nueva != desc_prev:
                    prompt_calc = ensamblar_prompt_escenario(desc_nueva, estilo_data, lugar=_lugar_base)
                    st.session_state[prompt_key] = prompt_calc
                else:
                    _pvf = str(esc.get("prompt_visual_final") or "")
                    _contaminado = any(
                        kw in _pvf
                        for kw in ("CHARACTER CONCEPT", "character reference", "character sheet",
                                   "WHO THEY ARE", "POSE\n", "reference sheet")
                    )
                    _falta_place = _lugar_base and "PLACE" not in _pvf
                    if _pvf and not _contaminado and not _falta_place:
                        prompt_calc = _pvf
                    else:
                        prompt_calc = ensamblar_prompt_escenario(desc_nueva, estilo_data, lugar=_lugar_base)
                        esc["prompt_visual_final"] = prompt_calc
                # Reemplazar P1/P2 por nombres reales en el prompt visual
                prompt_calc = _reemplazar_ids_personaje(prompt_calc, _fichas_esc)
                prompt_final = st.text_area(
                    "🎨 Prompt visual final",
                    value=prompt_calc,
                    height=140,
                    key=prompt_key,
                )
                _bloque_pj_copy = _bloque_personajes_escena(_fichas_esc)
                # El prompt completo lleva primero los personajes (con su descripción visual)
                # y luego el prompt de la escena con nombres reales (sin P1/P2)
                _prompt_escena = _reemplazar_ids_personaje(
                    st.session_state.get(prompt_key, prompt_calc), _fichas_esc
                )
                _prompt_completo = (
                    (_bloque_pj_copy + "\n\n" + _prompt_escena)
                    if _bloque_pj_copy
                    else _prompt_escena
                )
                boton_copiar(_prompt_completo, etiqueta="📋 Copiar (con personajes)", key=f"p5_copy_{sid}_{idx}")

    # Reconstruir los edits de TODOS los escenarios desde session_state
    def _edit_p5(q_idx: int, q: dict[str, Any]) -> dict[str, Any]:
        actualizado = dict(q)
        _sk = st.session_state
        actualizado["descripcion_visual"] = str(
            _sk.get(f"p5_desc_{sid}_{q_idx}", q.get("descripcion_visual") or "")
        )
        _prompt_q = _sk.get(f"p5_prompt_{sid}_{q_idx}")
        if _prompt_q is None:
            _prompt_q = str(
                q.get("prompt_visual_final")
                or ensamblar_prompt_escenario(
                    actualizado["descripcion_visual"], estilo_data,
                    lugar=str(q.get("lugar_base") or ""),
                )
            )
        actualizado["prompt_visual_final"] = str(_prompt_q)
        return actualizado

    escenarios_editados = [_edit_p5(_i, _q) for _i, _q in enumerate(lista_esc)]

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

    render_chat_asistente(proyecto, 'escenarios')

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

        st.caption("Revisión plano por plano con prompts ensamblados desde personajes, escenario y estilo.")

    with col_reg:

        st.write("")

        reensamblar = st.button(

            "🔄 Reensamblar",

            key=f"p6_reensamblar_{sid}",

            use_container_width=True,

        )

    # Resumen de coherencia visual de Paso 4 y Paso 5 + verificación en 1 clic
    _imgs_pers = proyecto.get("imagenes_personaje") or {}
    _imgs_escs = proyecto.get("imagenes_escenario") or {}
    _vvals = proyecto.setdefault("validaciones_visuales", {})
    _items_verif: list[tuple[str, str, str, str, str]] = []
    for _ip_i, _cp in enumerate(personajes):
        _pid_v = str(_cp.get("id") or _ip_i)
        _nom_v = str(_cp.get("nombre") or f"Personaje {_ip_i + 1}")
        _ruta_v = _imgs_pers.get(_pid_v) or _imgs_pers.get(_nom_v) or _imgs_pers.get(_nom_v.lower().replace(" ", "_"))
        if _ruta_v and Path(str(_ruta_v)).is_file():
            _desc_v = str(_cp.get("prompt_visual_final") or _cp.get("ancla_consistencia") or _nom_v)
            _items_verif.append((f"pers_{_pid_v}", "personaje", _nom_v, str(_ruta_v), _desc_v))
    for _ie_i, _ce in enumerate(proyecto.get("escenarios") or proyecto.get("escenarios_borrador") or []):
        _eid_v = str(_ce.get("id") or _ie_i)
        _enom_v = str(_ce.get("nombre") or f"Escenario {_ie_i + 1}")
        _eruta_v = _imgs_escs.get(_eid_v) or _imgs_escs.get(_eid_v.lower().replace(" ", "_"))
        if _eruta_v and Path(str(_eruta_v)).is_file():
            _edesc_v = str(_ce.get("prompt_visual_final") or _ce.get("descripcion_visual") or _enom_v)
            _items_verif.append((f"esc_{_eid_v}", "escenario", _enom_v, str(_eruta_v), _edesc_v))

    if _items_verif:
        _fallos_v = [
            f"{_nom}: {_vvals[_vk].get('resumen') or 'incoherencia'}"
            for _vk, _, _nom, _, _ in _items_verif
            if isinstance(_vvals.get(_vk), dict) and not _vvals[_vk].get("coherente")
        ]
        _ok_v = sum(1 for _vk, *_ in _items_verif if isinstance(_vvals.get(_vk), dict) and _vvals[_vk].get("coherente"))
        _cv1, _cv2 = st.columns([3, 1])
        with _cv1:
            if _fallos_v:
                st.warning("⚠️ Incoherencias visuales detectadas: " + " | ".join(_fallos_v))
            elif _ok_v == len(_items_verif):
                st.success(f"✅ Coherencia visual verificada en las {len(_items_verif)} imágenes de personajes y escenarios.")
            else:
                st.info(f"ℹ️ Validación visual: {_ok_v}/{len(_items_verif)} imágenes verificadas.")
        with _cv2:
            if st.button("🔍 Verificar imágenes", key=f"p6_verif_todo_{sid}", use_container_width=True):
                with st.spinner("Verificando imágenes con Gemini Vision…"):
                    from produccion import verificar_coherencia_imagen
                    _est_nom = str(estilo_data.get("nombre") or "")
                    for _vk, _vtipo, _vnom, _vruta, _vdesc in _items_verif:
                        _vvals[_vk] = verificar_coherencia_imagen(_vruta, _vtipo, f"{_vnom} — {_vdesc}", _est_nom)
                    guardar_sesion_proyecto(proyecto)
                st.rerun()

    # Pestañas: planos clásicos + prompts Veo/Flow
    _tab_anim, _tab_veo = st.tabs(["🎬 Planos", "⚡ Veo / Flow"])

    with _tab_veo:
        _render_paso_6b_veo(proyecto)

    with _tab_anim:
        _render_planos_animacion(proyecto, sid, estilo_data, scenes, reensamblar)


def _render_planos_animacion(
    proyecto: dict[str, Any],
    sid: str,
    estilo_data: dict[str, Any],
    scenes: list[dict[str, Any]],
    reensamblar: bool,
) -> None:
    """Renderiza el contenido clásico de planos del Paso 6 (tab Planos)."""
    char_map = {str(p.get("id") or ""): p for p in (proyecto.get("personajes_completos") or [])}
    if reensamblar or not proyecto.get("planos_con_prompts"):

        planos_base = construir_planos_con_prompts(proyecto)

        if reensamblar:

            with st.status("✨ Enriqueciendo prompts de animación con IA", expanded=True) as status_p6:

                try:

                    _ver_p6 = proyecto.get("version_elegida") or {}
                    _ctx_p6 = f"{_ver_p6.get('titulo','')}: {_ver_p6.get('sinopsis','')[:240]}".strip(": ")
                    planos_base = enriquecer_prompts_animacion_ollama(

                        planos_base, estilo_data=estilo_data,

                        idioma=str(proyecto.get("idioma") or "es-419"),

                        contexto_historia=_ctx_p6,

                        tono=str(_ver_p6.get("tono") or ""),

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

    # Pre-cálculo de inicio de cada plano (para el frame de referencia)
    total_s = 0.0
    inicio_por_plano: dict[str, float] = {}
    for _pl in planos:
        _d = int(_pl.get("duracion_s") or 6)
        inicio_por_plano[str(_pl["id"])] = total_s
        total_s += _d
    total_s_ref = total_s or sum(int(s.get("duration_sec") or 6) for s in scenes)

    def _img_plano(pl: dict[str, Any]) -> Optional[Path]:
        _pid = str(pl["id"])
        _key_r2 = (proyecto.get("imagenes_plano") or {}).get(_pid)
        if _key_r2:
            p = asegurar_imagen_local(sid, _key_r2)
            if p and p.is_file():
                return p
        _esc_lista = proyecto.get("escenarios") or proyecto.get("escenarios_borrador") or []
        _esc_match = next(
            (e for e in _esc_lista if e.get("escena_id") == _pid or e.get("id") == f"E{_pid}"),
            None,
        )
        if _esc_match:
            _esc_id_str = str(_esc_match.get("id") or "")
            _key_esc = (proyecto.get("imagenes_escenario") or {}).get(_esc_id_str)
            if _key_esc:
                p_esc = asegurar_imagen_local(sid, _key_esc)
                if p_esc and p_esc.is_file():
                    return p_esc
        return None

    _inyectar_css_g()
    sel_key = f"p6sel_{sid}"
    galeria_items = []
    for _g in planos:
        _gimg = _img_plano(_g)
        galeria_items.append({
            "nombre": f"Escena {_g['id']}",
            "rol": f"{int(_g.get('duracion_s') or 6)}s · {str(_g.get('estado') or 'pendiente')}",
            "img": str(_gimg) if _gimg else None,
        })
    col_gal, col_ed = st.columns([1, 5], gap="small")
    with col_gal:
        idx = render_galeria_g(galeria_items, sel_key, f"p6_{sid}", emoji="🎞️")
    with col_ed:
        i = idx
        pl = planos[idx]
        pid = pl["id"]
        dur_s = int(pl.get("duracion_s") or 6)
        inicio_plano_s = inicio_por_plano.get(str(pid), 0.0)

        with st.container(border=True, key=f"p6_card_{sid}_{idx}"):
            render_strip_g(
                f"ESCENA {pid}",
                str(pl.get("titulo") or ""),
                spec=f"{dur_s}s · {str(pl.get('estado') or 'pendiente')}",
                resumen=str(pl.get("escenario") or "")[:140],
                completado=_img_plano(pl) is not None,
            )
            col_img, col_a, col_b = grid_g()
            with col_img:
                _img_gen = _img_plano(pl)
                if _img_gen is not None:
                    st.image(str(_img_gen), caption=f"Imagen · plano {pid}", use_column_width=True)
                else:
                    frame_path = _buscar_frame_mas_cercano(proyecto, inicio_plano_s, float(total_s_ref))
                    if frame_path is not None and frame_path.is_file():
                        st.image(str(frame_path), caption=f"🎬 Ref video original · Escena {pid}", use_column_width=True)
                    else:
                        categoria = str(estilo_data.get("categoria") or "Realistas")
                        c1, c2, _ = _CATEGORIA_PALETAS.get(categoria, ("#1F2937", "#6366F1", "🎨"))
                        st.markdown(md_html(f"""
                            <div style="height:175px; border-radius:12px; background:linear-gradient(135deg, {c1} 0%, {c2} 100%); display:flex; flex-direction:column; align-items:center; justify-content:center; color:#FFFFFF; margin-bottom:8px; box-shadow:inset 0 0 0 1px rgba(255,255,255,0.18);">
                                <div style="font-size:46px;font-weight:800;line-height:1;">#{pid}</div>
                                <div style="font-size:12px;opacity:0.85;margin-top:6px;">ESCENA {pid}</div>
                            </div>
                            """), unsafe_allow_html=True)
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
            with col_a:
                nuevo_prompt = st.text_area(
                    "🎬 Prompt completo",
                    value=str(pl.get("prompt_completo") or ""),
                    height=220,
                    key=f"prompt_plano_{pid}",
                )
                boton_copiar(nuevo_prompt, etiqueta="📋 Copiar", key=f"p6_copy_{sid}_{pid}")
                if pl.get("director_notes"):
                    st.caption(f"🎥 Dirección: {pl['director_notes']}")
            with col_b:
                estados_opts = ["pendiente", "generado", "aprobado"]
                estado_actual = str(pl.get("estado") or "pendiente")
                idx_est = estados_opts.index(estado_actual) if estado_actual in estados_opts else 0
                nuevo_estado = st.selectbox(
                    "Estado",
                    options=estados_opts,
                    index=idx_est,
                    key=f"estado_plano_{pid}",
                )
                prompt_img = str(pl.get("prompt_completo") or "").strip()
                nombres_pers = [
                    str(p.get("nombre") or "")
                    for p in (proyecto.get("personajes_completos") or proyecto.get("personajes_borrador") or [])
                    if p.get("nombre")
                ]
                from pasos_llm import ensamblar_prompt_escena  # noqa: E402  (import local para evitar ciclo)
                prompt_img_ensamblado = ensamblar_prompt_escena(
                    prompt_img,
                    personajes_refs=nombres_pers or None,
                    estilo_data=estilo_data,
                ) if prompt_img else prompt_img
                ruta_plano_guardada = proyecto.get("imagenes_plano", {}).get(str(pid))
                img_previa = None
                if ruta_plano_guardada:
                    p_prev = asegurar_imagen_local(sid, ruta_plano_guardada)
                    if p_prev and p_prev.is_file():
                        img_previa = p_prev
                if img_previa is None and prompt_img:
                    img_previa = imagen_existente(prompt_img, sid, f"plano_{pid}")
                if img_previa is not None:
                    st.image(str(img_previa), caption=f"Imagen · plano {pid}", use_column_width=True)
                if prompt_img:
                    boton_copiar(prompt_img_ensamblado or prompt_img, key=f"p6_btn_copy_{sid}_{pid}")
                if st.button(f"🔄 Regenerar plano {pid}", key=f"p6_btn_regen_{sid}_{pid}", use_container_width=True):
                    with st.spinner(f"Regenerando plano {pid}..."):
                        try:
                            version_elegida = proyecto.get("version_elegida") or {}
                            _planos_mini = enriquecer_prompts_animacion_ollama(
                                [pl], estilo_data=estilo_data,
                                idioma=str(proyecto.get("idioma") or "es-419"),
                                contexto_historia=str(version_elegida.get("sinopsis") or version_elegida.get("tesis_central") or ""),
                                tono=str(version_elegida.get("tono") or ""),
                            )
                            if _planos_mini:
                                _todos = list(proyecto.get("planos_con_prompts") or [])
                                for _i, _pl in enumerate(_todos):
                                    if str(_pl.get("id")) == str(pid):
                                        _todos[_i] = _planos_mini[0]
                                        break
                                proyecto["planos_con_prompts"] = _todos
                                st.session_state.pop(f"prompt_plano_{pid}", None)
                                guardar_sesion_proyecto(proyecto)
                                st.rerun()
                        except Exception as _exc:
                            st.error(f"Error: {_exc}")
                ruta_nueva = _render_uploader_con_paste(
                    "⬆️ Subir / 📋 Pegar imagen",
                    upload_key=f"p6_upload_{sid}_{pid}",
                    paste_key=f"p6_paste_{sid}_{pid}",
                    session_id=sid,
                    prefijo=f"plano_{pid}",
                )
                if ruta_nueva:
                    proyecto.setdefault("imagenes_plano", {})[str(pid)] = ruta_nueva
                    guardar_sesion_proyecto(proyecto)
                    # Mostrar imagen: traer de R2 si es necesario
                    ruta_local = asegurar_imagen_local(sid, ruta_nueva)
                    if ruta_local and ruta_local.exists():
                        st.image(str(ruta_local), use_column_width=True)
                    st.success("Imagen guardada.")
                _render_bloque_prompt_imagen(
                    prompt_img,
                    titulo="Prompt para la imagen del plano",
                    key=f"p6_prompt_img_{sid}_{pid}",
                    nota_extra=(
                        " Adjunta las imágenes de referencia de los personajes "
                        "si tu herramienta lo permite."
                        if _refs_personajes(proyecto, sid)
                        else ""
                    ),
                )

    # Sincronizar prompts/estados de TODOS los planos desde session_state
    hubo_cambio = False
    for pl in planos:
        pid = pl["id"]
        pkey = f"prompt_plano_{pid}"
        ekey = f"estado_plano_{pid}"
        if pkey in st.session_state and str(st.session_state[pkey]) != str(pl.get("prompt_completo") or ""):
            pl["prompt_completo"] = str(st.session_state[pkey])
            hubo_cambio = True
        if ekey in st.session_state and str(st.session_state[ekey]) != str(pl.get("estado") or ""):
            pl["estado"] = str(st.session_state[ekey])
            hubo_cambio = True
    proyecto["planos_con_prompts"] = planos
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

    render_chat_asistente(proyecto, 'animacion')

# ---------------------------------------------------------------------------
# Paso 6b · Prompts Veo (Google Flow)
# ---------------------------------------------------------------------------

def _render_paso_6b_veo(proyecto: dict[str, Any]) -> None:
    """Renderiza la sección de prompts Veo dentro del Paso 6.

    Muestra las escenas del breakdown divididas en clips, con:
    - Botón para generar beats + prompt completo vía LLM
    - Prompt expandible con botón de copiar por clip
    - Nota de imagen inicial visible como instrucción
    - Botones de copiar imagen de cada personaje implicado
    """
    sid = proyecto["session_id"]
    estilo_data = proyecto.get("estilo_data") or {}
    veo_cfg = estilo_data.get("veo") or {}
    personajes = proyecto.get("personajes_completos") or proyecto.get("personajes_borrador") or []
    escenarios = proyecto.get("escenarios") or proyecto.get("escenarios_borrador") or []
    scenes = (proyecto.get("breakdown") or {}).get("scenes") or []

    if not scenes:
        st.info("Completa el desglose (Paso 3) antes de generar prompts Veo.")
        return

    st.caption(
        f"Clips de {veo_cfg.get('timing_seconds', 8)}s · "
        f"máx {veo_cfg.get('max_words_per_clip', 23)} palabras · "
        f"{veo_cfg.get('words_per_second', 2.75)} pal/s · "
        f"9:16 · {veo_cfg.get('fps_generacion', 24)} fps"
    )

    # Mapa id→personaje y id→escenario
    pers_por_id = {str(p.get("id") or ""): p for p in personajes}
    pers_por_nombre = {str(p.get("nombre") or "").lower(): p for p in personajes}
    esc_por_escena = {str(e.get("escena_id") or e.get("id") or ""): e for e in escenarios}

    clips_guardados: dict[str, list[dict]] = proyecto.get("clips_veo") or {}

    for sc_idx, scene in enumerate(scenes):
        sc_id = str(scene.get("id") or sc_idx + 1)
        titulo_sc = str(scene.get("titulo") or f"Escena {sc_idx + 1}")
        escenario = esc_por_escena.get(sc_id) or {
            "nombre": str(scene.get("escenario") or ""),
            "objeto_clave_visible": "",
        }

        # Personajes en esta escena
        presentes_ids = [str(x) for x in (scene.get("characters_present") or [])]
        for d in (scene.get("dialogues") or []):
            cid = str(d.get("character_id") or "")
            if cid and cid not in presentes_ids:
                presentes_ids.append(cid)
        pjs_escena = [
            pers_por_id.get(pid) or pers_por_nombre.get(pid.lower())
            for pid in presentes_ids
        ]
        pjs_escena = [p for p in pjs_escena if p]

        with st.expander(f"🎬 {titulo_sc}", expanded=(sc_idx == 0)):
            # Mostrar personajes implicados con sus imágenes
            if pjs_escena:
                cols_pj = st.columns(min(len(pjs_escena), 4))
                for ci, pj in enumerate(pjs_escena):
                    with cols_pj[ci % len(cols_pj)]:
                        pnom = str(pj.get("nombre") or "")
                        ruta_img = (proyecto.get("imagenes_personaje") or {}).get(pnom)
                        img_p = asegurar_imagen_local(sid, str(ruta_img)) if ruta_img else None
                        if img_p:
                            st.image(str(img_p), caption=pnom, use_column_width=True)
                            mtime = int(img_p.stat().st_mtime_ns)
                            uri = imagen_uri(sid, str(img_p), mtime)
                            if uri:
                                boton_copiar_imagen(
                                    uri,
                                    etiqueta=f"📋 {pnom}",
                                    key=f"p6b_img_{sid}_{sc_idx}_{ci}",
                                )
                        else:
                            st.caption(f"⬜ {pnom}\n(sin imagen)")

            # Botón para generar / regenerar clips
            clips_key = f"veo_clips_{sc_id}"
            clips_sc: list[dict] = clips_guardados.get(sc_id) or []
            gen_key = f"p6b_gen_{sid}_{sc_idx}"

            col_btn, col_info = st.columns([2, 3])
            with col_btn:
                generar = st.button(
                    "⚡ Generar prompts Veo" if not clips_sc else "🔄 Regenerar",
                    key=gen_key,
                    use_container_width=True,
                )
            with col_info:
                if clips_sc:
                    st.caption(f"✅ {len(clips_sc)} clip(s) generados")
                else:
                    st.caption("Genera los beats y el prompt completo para Flow.")

            if generar:
                clips_input = preparar_clips_input(scene, pjs_escena, estilo_data)
                with st.status(
                    f"⚡ Generando {len(clips_input)} clips para '{titulo_sc}'…",
                    expanded=True,
                ) as status_veo:
                    try:
                        clips_sc = generar_clips_veo(
                            escenario,
                            pjs_escena,
                            clips_input,
                            estilo_data,
                            progreso=lambda m: status_veo.write(m),
                        )
                        proyecto.setdefault("clips_veo", {})[sc_id] = clips_sc
                        guardar_sesion_proyecto(proyecto)
                        status_veo.update(
                            label=f"✅ {len(clips_sc)} clips listos",
                            state="complete",
                            expanded=False,
                        )
                        st.rerun()
                    except Exception as exc_veo:  # noqa: BLE001
                        status_veo.update(
                            label=f"⚠️ Error: {exc_veo}",
                            state="error",
                            expanded=True,
                        )

            # Mostrar clips generados
            if clips_sc:
                for ci, clip in enumerate(clips_sc):
                    cid_label = str(clip.get("clip_id") or f"Clip {ci + 1}")
                    lineas = clip.get("lineas") or []
                    n_palabras = sum(
                        len(str(ln.get("dialogo_flow") or ln.get("dialogo") or "").split())
                        for ln in lineas
                    )
                    duracion_est = round(n_palabras / max(float(veo_cfg.get("words_per_second", 2.75)), 0.1), 1)

                    with st.expander(
                        f"🎞 {cid_label} · ~{duracion_est}s · {n_palabras} palabras",
                        expanded=(ci == 0),
                    ):
                        # Nota de imagen inicial
                        nota = str(clip.get("nota_imagen_inicial") or "")
                        if nota:
                            st.info(f"📸 **Frame inicial:** {nota}")

                        # Beats
                        beats = clip.get("beats") or []
                        if beats:
                            st.caption("**Beats de acción:**")
                            for b in beats:
                                st.caption(f"  `{b.get('t', '?')}s` {b.get('accion', '')}")

                        # Gag y reacción
                        gag = str(clip.get("gag_visual") or "")
                        reaccion = str(clip.get("reaccion_del_afectado") or "")
                        if gag:
                            st.caption(f"🎭 **Gag:** {gag}")
                        if reaccion:
                            st.caption(f"😮 **Reacción:** {reaccion}")

                        st.divider()

                        # Prompt completo
                        prompt_veo = str(clip.get("prompt_veo") or "")
                        if prompt_veo:
                            st.text_area(
                                "📋 Prompt completo para Flow / Veo",
                                value=prompt_veo,
                                height=300,
                                key=f"p6b_prompt_{sid}_{sc_idx}_{ci}",
                            )
                            boton_copiar(
                                st.session_state.get(
                                    f"p6b_prompt_{sid}_{sc_idx}_{ci}", prompt_veo
                                ),
                                etiqueta="📋 Copiar prompt Veo",
                                key=f"p6b_copy_{sid}_{sc_idx}_{ci}",
                            )
                        else:
                            st.warning("Prompt no generado — regenera esta escena.")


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

                st.session_state[err_key + "_detalle"] = getattr(exc, "detalle_tecnico", None)

                status.update(label="❌ Error al generar títulos", state="error", expanded=True)

    if st.session_state.get(err_key):

        _msg_tit = st.session_state.pop(err_key)

        _det_tit = st.session_state.pop(err_key + "_detalle", None)

        st.warning(f"No se pudieron generar sugerencias automáticas ({_msg_tit}). Puedes escribir tu título manualmente.")

        if _det_tit:

            with st.expander("Ver detalle técnico", expanded=False):

                st.code(_det_tit, language=None)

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

                        "<div style='border:1.5px solid var(--k-accent);border-radius:var(--k-radius-sm);padding:6px 10px;background:rgba(99,102,241,0.12);margin-bottom:6px;color:var(--k-accent-text);font-weight:700;font-size:var(--k-fs-sm);'>✓ Título seleccionado</div>",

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

        st.markdown(md_html(f"""

            <div style="width:200px; height:355px; background:#000; border-radius:12px; margin:0 auto; position:relative; overflow:hidden; display:flex; flex-direction:column; justify-content:flex-end; padding:12px; box-shadow:0 4px 20px rgba(0,0,0,0.5);">

                <div style="font-size:48px;text-align:center;position:absolute;top:40%;left:50%;transform:translate(-50%,-50%)">{estilo_icono}</div>

                <div style="color:#fff;font-size:12px;opacity:0.7;margin-bottom:4px">@usuario</div>

                <div style="color:#fff;font-weight:700;font-size:13px;margin-bottom:6px;line-height:1.3">{titulo_preview}</div>

                <div style="color:#fff;font-size:var(--k-fs-xs);opacity:0.9">{" ".join(hashtags_preview)}</div>

                <div style="display:flex;justify-content:space-around;margin-top:8px;color:#fff;font-size:var(--k-fs-xs)">

                    <span>❤️ 0</span><span>💬 0</span><span>↗️ 0</span>

                </div>

            </div>

            """), unsafe_allow_html=True)

        prompt_portada = (

            f"Imagen de portada vertical 9:16 para un TikTok titulado "

            f"'{titulo_elegido_actual or 'Tu título aquí'}'. "

            f"Descripción: {desc_portada or ''}. "

            f"Estilo visual: {(proyecto.get('estilo_data') or {}).get('style_prompt', '')}. "

            f"Sin texto sobreimpreso."

        )

        portada_previa = imagen_existente(prompt_portada, sid, "portada")

        if portada_previa is not None:

            st.image(str(portada_previa), caption="Portada generada", use_column_width=True)

        boton_copiar(prompt_portada, etiqueta="📋 Copiar prompt de portada", key=f"p7_btn_copy_portada_{sid}")

        ruta_nueva = _render_uploader_con_paste(
            "⬆️ Subir / 📋 Pegar portada",
            upload_key=f"p7_upload_portada_{sid}",
            paste_key=f"p7_paste_portada_{sid}",
            session_id=sid,
            prefijo="portada",
        )
        if ruta_nueva:
            proyecto["imagen_portada"] = ruta_nueva
            guardar_sesion_proyecto(proyecto)
            # Mostrar imagen: traer de R2 si es necesario
            ruta_local = asegurar_imagen_local(sid, ruta_nueva)
            if ruta_local and ruta_local.exists():
                st.image(str(ruta_local), use_column_width=True)
            st.success("Portada guardada.")

        _render_bloque_prompt_imagen(
            prompt_portada,
            titulo="Prompt para la portada (9:16)",
            key=f"p7_prompt_portada_{sid}",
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

    render_chat_asistente(proyecto, 'titulo_portada')

# --- NUEVO PASO 8 ---

# Paso 8 → Publicación y Exportación de Kit Completo

# ---------------------------------------------------------------------------


def _render_paso_8_publicacion(proyecto: dict[str, Any]) -> None:

    sid = proyecto.get("session_id") or "kit"

    if "publicacion" not in (proyecto.get("pasos_completos") or []):

        marcar_paso_completo(proyecto, "publicacion")

        guardar_sesion_proyecto(proyecto)

    st.caption("Tu kit de producción completo está listo para copiar o descargar en ZIP.")

    # ── Detección de Parte 2 pendiente ───────────────────────────────────
    breakdown = proyecto.get("breakdown") or {}
    partes = breakdown.get("partes") or []
    parte_activa = int(breakdown.get("parte_activa") or 1)
    
    if len(partes) > 1 and parte_activa < len(partes):
        # Hay partes pendientes → mostrar aviso + botón para activar siguiente
        parte_actual_data = partes[parte_activa - 1] if (parte_activa - 1) < len(partes) else {}
        parte_siguiente_data = partes[parte_activa] if parte_activa < len(partes) else {}
        
        num_escenas_actual = len(parte_actual_data.get("scenes") or [])
        num_escenas_siguiente = len(parte_siguiente_data.get("scenes") or [])
        dur_actual = sum(int(s.get("duration_sec") or 0) for s in (parte_actual_data.get("scenes") or []))
        dur_siguiente = sum(int(s.get("duration_sec") or 0) for s in (parte_siguiente_data.get("scenes") or []))
        
        st.success(f"✅ **Parte {parte_activa} completada** ({num_escenas_actual} escenas, {dur_actual}s)")
        st.info(f"⏭️ **Parte {parte_activa + 1} pendiente** ({num_escenas_siguiente} escenas, {dur_siguiente}s estimados)")
        
        col_msg, col_btn = st.columns([3, 1])
        with col_msg:
            st.markdown(
                f"**Continúa con la Parte {parte_activa + 1}** para completar tu historia. "
                f"Reutilizaremos los personajes ya creados y solo necesitarás trabajar en los nuevos escenarios."
            )
        with col_btn:
            if st.button(
                f"▶ Comenzar Parte {parte_activa + 1}",
                key=f"p8_activar_parte_{sid}_{parte_activa + 1}",
                type="primary",
                use_container_width=True,
            ):
                # Guardar estado actual en la parte que dejamos
                for _k in ("scenes", "hooks", "selected_hook_id", "has_cta",
                           "characters", "total_seconds", "sequence_summary"):
                    if _k in breakdown:
                        partes[parte_activa - 1][_k] = breakdown[_k]
                
                # Activar siguiente parte
                proyecto["breakdown"]["parte_activa"] = parte_activa + 1
                
                # Propagar datos de la siguiente parte al nivel raíz
                for _k in ("scenes", "hooks", "selected_hook_id", "has_cta",
                           "characters", "total_seconds", "sequence_summary"):
                    if _k in parte_siguiente_data:
                        proyecto["breakdown"][_k] = parte_siguiente_data[_k]
                
                # Mantener personajes (ya creados en Parte 1)
                # NO resetear personajes_completos
                
                # Resetear desde Paso 5 (Escenarios) en adelante para permitir reedición
                from pipeline_utils import invalidar_desde
                pasos_a_limpiar = ["escenarios", "animacion", "titulo_portada", "publicacion"]
                completos = set(proyecto.get("pasos_completos") or [])
                for paso_id in pasos_a_limpiar:
                    completos.discard(paso_id)
                proyecto["pasos_completos"] = list(completos)
                
                # Volver a Paso 5 (Escenarios)
                proyecto["paso_actual"] = "escenarios"
                
                # Limpiar flags de edición
                proyecto["breakdown_editado"] = False
                proyecto.pop("escenarios", None)  # Regenerar escenarios para Parte 2
                proyecto.pop("escenarios_borrador", None)
                proyecto.pop("planos_con_prompts", None)
                proyecto.pop("titulo_elegido", None)
                proyecto.pop("l7a_titulos", None)
                
                guardar_sesion_proyecto(proyecto)
                st.rerun()
        
        st.divider()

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

            boton_copiar(contenido, etiqueta="📋 Copiar", key=f"p8_copy_{sid}_{clave_tab}")

            st.code(contenido, language=lenguaje)

    st.divider()

    # Exportación ZIP
    st.markdown("### 📦 Descargar kit completo")
    if st.button("⬇️ Generar ZIP", key=f"p8_gen_zip_{sid}", use_container_width=True):
        import io
        import zipfile
        from datetime import datetime
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
            # Archivos de texto
            zip_file.writestr("guion.md", guion_txt)
            zip_file.writestr("personajes.json", personajes_txt)
            zip_file.writestr("escenarios.json", escenarios_txt)
            zip_file.writestr("planos.json", planos_txt)
            zip_file.writestr("metadata.json", metadata_txt)
            # Imágenes si existen
            for img_dict in [proyecto.get("imagenes_personaje") or {}, proyecto.get("imagenes_escenario") or {}, proyecto.get("imagenes_plano") or {}]:
                for nombre, key_r2 in img_dict.items():
                    # Convertir key de R2 a Path local
                    ruta = asegurar_imagen_local(sid, key_r2)
                    if ruta and ruta.is_file():
                        zip_file.write(ruta, f"imagenes/{ruta.name}")
        zip_buffer.seek(0)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        zip_name = f"tiktok_kit_{sid}_{timestamp}.zip"
        st.download_button(
            label="💾 Descargar ZIP",
            data=zip_buffer,
            file_name=zip_name,
            mime="application/zip",
            key=f"p8_download_zip_{sid}",
            use_container_width=True,
        )

    st.divider()

    if st.button("✨ Nuevo proyecto", key=f"p8_nuevo_proyecto_{sid}", use_container_width=True):

        nuevo = crear_proyecto_nuevo()

        st.session_state["proyecto"] = nuevo

        _limpiar_claves_ui_sesion()

        guardar_sesion_proyecto(nuevo)

        st.rerun()

# ---------------------------------------------------------------------------

# Vista de respaldo (en caso de paso desconocido)

# ---------------------------------------------------------------------------

