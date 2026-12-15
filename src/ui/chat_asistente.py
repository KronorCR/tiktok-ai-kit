"""
Chat asistente contextual por paso.

Aparece como expander al final de cada paso. Sabe en qué paso está y solo
modifica los campos de texto que ese paso genera (nunca idioma, duración
ni estilo -- esos son decisiones del usuario).

Fase 6: vista previa antes de aplicar, deshacer, aviso de pasos
desactualizados, límite de longitud de entrada, manejo de errores.
"""
from __future__ import annotations

import copy
import json
from typing import Any

import streamlit as st

# ---------------------------------------------------------------------------
# Campos permitidos por paso (el chat NO puede tocar nada más)
# ---------------------------------------------------------------------------

_CAMPOS_PASO: dict[str, dict[str, str]] = {
    "historia": {
        "titulo": "Título de la versión",
        "angulo": "Ángulo narrativo",
        "sinopsis": "Sinopsis (70-90 palabras, 3 momentos)",
        "hook_apertura": "Hook de apertura",
        "gancho_final": "Gancho final",
        "que_cambia": "Qué cambia respecto a la versión 1",
        "como_sirve_a_la_tesis": "Cómo sirve a la tesis",
        "ambientacion": "Ambientación visual",
    },
    "desglose": {
        "titulo": "Título de la escena",
        "action": "Acción principal de la escena",
        "escenario": "Escenario donde ocurre",
    },
    "personajes": {
        "descripcion_visual": "Descripción visual del personaje",
        "vestuario": "Vestuario",
        "rasgo_visual": "Rasgo visual memorable",
        "descripcion_completa": "Descripción completa (prompt de imagen)",
        "ancla_consistencia": "Ancla de consistencia visual",
    },
    "escenarios": {
        "descripcion_visual": "Descripción visual del escenario",
        "atmosfera": "Atmósfera del escenario",
        "scene_prompt_en": "Prompt de escenario (en inglés)",
    },
    "animacion": {
        "prompt_completo": "Prompt de animación completo",
        "accion": "Acción del plano",
        "emocion": "Emoción del plano",
    },
    "titulo_portada": {
        "titulo_sugerido": "Título sugerido del video",
        "hashtags": "Hashtags",
        "hook_apertura": "Hook de apertura del video",
    },
}

_NOMBRES_PASO: dict[str, str] = {
    "historia": "Versión elegida",
    "desglose": "Desglose de escenas",
    "personajes": "Personajes",
    "escenarios": "Escenarios",
    "animacion": "Planos de animación",
    "titulo_portada": "Título y portada",
}

# Pasos que quedan desactualizados cuando se edita un paso dado.
# El orden sigue PASOS_IDS; cada paso invalida todos los que vienen después.
_PASOS_ORDEN = ["historia", "desglose", "personajes", "escenarios", "animacion", "titulo_portada"]

_INVALIDA: dict[str, list[str]] = {
    paso: _PASOS_ORDEN[i + 1:]
    for i, paso in enumerate(_PASOS_ORDEN)
}

# Límite de entrada del usuario
_MAX_CHARS_ENTRADA = 600


# ---------------------------------------------------------------------------
# Prompt de sistema para el LLM del chat
# ---------------------------------------------------------------------------

def _build_system(paso_id: str, contexto_json: str) -> str:
    campos = _CAMPOS_PASO.get(paso_id, {})
    campos_txt = "\n".join(f"  - {k}: {v}" for k, v in campos.items())
    extra_historia = ""
    acciones_validas = '"modificar" | "responder"'
    if paso_id == "historia":
        acciones_validas = '"modificar" | "regenerar_versiones" | "responder"'
        extra_historia = (
            "1b. REGENERACIÓN DE LAS 3 VERSIONES: Si el usuario pide (con cualquier sinónimo o frase, "
            "como 'genera de nuevo las 3 versiones', 'dame otras 3 opciones', 'haz nuevas versiones', "
            "'regenera las historias', 'vuelve a crear las propuestas', 'cambia las tres versiones') "
            "volver a generar las 3 versiones con condiciones o ideas específicas, usa:\n"
            '    accion="regenerar_versiones", cambios={"instruccion": "resumen claro y completo de las condiciones pedidas"}, '
            'mensaje="explicación breve de las nuevas 3 versiones que se van a generar".\n'
        )
    return (
        f"Eres el asistente de edición del Paso '{_NOMBRES_PASO.get(paso_id, paso_id)}' "
        f"de un generador de videos TikTok.\n\n"
        f"REGLAS ABSOLUTAS:\n"
        f"1. Para editar la versión/elemento actual, solo puedes modificar estos campos:\n{campos_txt}\n"
        f"{extra_historia}"
        f"2. NUNCA cambies: idioma, duración, estilo visual, modo, ni ningún campo "
        f"que no esté en la lista anterior. Si el usuario lo pide, respóndele que "
        f"esos campos los controla el usuario manualmente.\n"
        f"3. Devuelve SIEMPRE un JSON con exactamente esta estructura:\n"
        f'   {{"accion": {acciones_validas}, '
        f'"cambios": {{"campo": "valor nuevo"}}, '
        f'"mensaje": "explicación breve de lo que hiciste"}}\n'
        f"   Si no hay nada que cambiar (pregunta, duda, campo prohibido), "
        f'usa accion="responder" y cambios={{}}.\n'
        f"4. Los valores de 'cambios' son el texto final, no instrucciones.\n"
        f"5. Responde siempre en español.\n\n"
        f"CONTEXTO ACTUAL DEL PASO:\n{contexto_json}"
    )


# ---------------------------------------------------------------------------
# Extraer contexto del paso desde el proyecto
# ---------------------------------------------------------------------------

def _contexto_paso(proyecto: dict[str, Any], paso_id: str) -> dict[str, Any]:
    if paso_id == "historia":
        v = proyecto.get("version_elegida") or {}
        return {k: v.get(k, "") for k in _CAMPOS_PASO["historia"]}
    if paso_id == "desglose":
        escenas = (proyecto.get("breakdown") or {}).get("scenes") or []
        return {"escenas": [
            {
                "id": e.get("id", i),
                "titulo": e.get("titulo", ""),
                "action": e.get("action", ""),
                "escenario": e.get("escenario", ""),
            }
            for i, e in enumerate(escenas[:6])
        ]}
    if paso_id == "personajes":
        lista = proyecto.get("personajes_completos") or proyecto.get("personajes_borrador") or []
        return {"personajes": [{
            "nombre": p.get("nombre", ""),
            **{k: p.get(k, "") for k in _CAMPOS_PASO["personajes"]}
        } for p in lista]}
    if paso_id == "escenarios":
        lista = proyecto.get("escenarios") or proyecto.get("escenarios_borrador") or []
        return {"escenarios": [{
            "nombre": e.get("nombre", e.get("id", "")),
            **{k: e.get(k, "") for k in _CAMPOS_PASO["escenarios"]}
        } for e in lista]}
    if paso_id == "animacion":
        planos = proyecto.get("planos_con_prompts") or []
        return {"planos": [{
            "id": p.get("id", ""),
            **{k: p.get(k, "") for k in _CAMPOS_PASO["animacion"]}
        } for p in planos[:8]]}
    if paso_id == "titulo_portada":
        return {k: proyecto.get(k, "") for k in _CAMPOS_PASO["titulo_portada"]}
    return {}


# ---------------------------------------------------------------------------
# Aplicar cambios al proyecto (copia defensiva -- no muta el original)
# ---------------------------------------------------------------------------

def _aplicar_cambios(proyecto: dict[str, Any], paso_id: str, cambios: dict[str, Any]) -> str:
    """Aplica los cambios al proyecto en memoria. Devuelve resumen de lo aplicado."""
    if not cambios:
        return ""
    aplicados: list[str] = []

    if paso_id == "historia":
        v = proyecto.get("version_elegida")
        if not isinstance(v, dict) or not v.get("titulo"):
            return [], list(_INVALIDA.get(paso_id, []))
        for campo, valor in cambios.items():
            if campo in _CAMPOS_PASO["historia"]:
                v[campo] = valor
                aplicados.append(campo)
        proyecto["version_elegida"] = v

    elif paso_id == "desglose":
        bd = proyecto.get("breakdown") or {}
        escenas = bd.get("scenes") or []
        campos_validos = set(_CAMPOS_PASO["desglose"])
        escena_id_target = cambios.pop("escena_id", None)

        # Construir índice por id para búsqueda O(1)
        idx_por_id: dict[str, int] = {
            str(e.get("id", "")): i for i, e in enumerate(escenas)
        }

        for key, valor in cambios.items():
            partes = key.rsplit("_", 1)
            if len(partes) == 2 and partes[0] in campos_validos and partes[1]:
                campo, escena_id = partes[0], partes[1]
                # Buscar por id (no por índice de lista)
                if escena_id in idx_por_id:
                    escenas[idx_por_id[escena_id]][campo] = valor
                    aplicados.append(f"{campo}[id={escena_id}]")
                else:
                    aplicados.append(f"{campo}[id={escena_id}] — id no encontrado (ignorado)")
            elif key in campos_validos:
                if escena_id_target:
                    eid = str(escena_id_target)
                    if eid in idx_por_id:
                        escenas[idx_por_id[eid]][key] = valor
                        aplicados.append(f"{key}[id={eid}]")
                    else:
                        aplicados.append(f"{key}[id={eid}] — id no encontrado (ignorado)")
                else:
                    # Sin id objetivo: rechazar para no editar la escena equivocada
                    aplicados.append(f"{key} — sin escena_id, ignorado")
        bd["scenes"] = escenas
        proyecto["breakdown"] = bd

    elif paso_id == "personajes":
        lista = proyecto.get("personajes_completos") or proyecto.get("personajes_borrador") or []
        campos_p = set(_CAMPOS_PASO["personajes"])
        recalcular_prompt: list[str] = []  # nombres de personajes editados
        for key, valor in cambios.items():
            if "." in key:
                # Usar rfind para manejar nombres con punto (ej: "Dr. Mateo.campo")
                dot_pos = key.rfind(".")
                nombre_p = key[:dot_pos]
                campo = key[dot_pos + 1:]
                encontrado = False
                for p in lista:
                    if p.get("nombre", "").lower() == nombre_p.lower() and campo in campos_p:
                        p[campo] = valor
                        aplicados.append(f"{nombre_p}.{campo}")
                        recalcular_prompt.append(p.get("nombre", ""))
                        encontrado = True
                if not encontrado:
                    aplicados.append(f"{nombre_p}.{campo} — personaje no encontrado (ignorado)")
            elif key in campos_p and lista:
                lista[0][key] = valor
                aplicados.append(f"{lista[0].get('nombre', key)}.{key}")
                recalcular_prompt.append(lista[0].get("nombre", ""))
        # Recalcular prompt_visual_final para los personajes editados
        if recalcular_prompt:
            try:
                from historia import ensamblar_prompt_personaje
                estilo_data = proyecto.get("estilo_data") or {}
                for p in lista:
                    if p.get("nombre", "") in recalcular_prompt:
                        ancla = p.get("ancla_consistencia") or p.get("descripcion_completa") or ""
                        p["prompt_visual_final"] = ensamblar_prompt_personaje(ancla, estilo_data, p)
            except Exception:  # noqa: BLE001
                pass  # Si falla el recálculo el personaje queda con el prompt anterior
        if proyecto.get("personajes_completos"):
            proyecto["personajes_completos"] = lista
        else:
            proyecto["personajes_borrador"] = lista

    elif paso_id == "escenarios":
        lista = proyecto.get("escenarios") or proyecto.get("escenarios_borrador") or []
        campos_e = set(_CAMPOS_PASO["escenarios"])
        for key, valor in cambios.items():
            if "." in key:
                dot_pos = key.rfind(".")
                nombre_e = key[:dot_pos]
                campo = key[dot_pos + 1:]
                encontrado = False
                for e in lista:
                    nombre_e_real = e.get("nombre", e.get("id", ""))
                    if nombre_e_real.lower() == nombre_e.lower() and campo in campos_e:
                        e[campo] = valor
                        aplicados.append(f"{nombre_e_real}.{campo}")
                        encontrado = True
                if not encontrado:
                    aplicados.append(f"{nombre_e}.{campo} — escenario no encontrado (ignorado)")
            elif key in campos_e and lista:
                lista[0][key] = valor
                aplicados.append(f"{lista[0].get('nombre', key)}.{key}")
        if proyecto.get("escenarios"):
            proyecto["escenarios"] = lista
        else:
            proyecto["escenarios_borrador"] = lista

    elif paso_id == "animacion":
        planos = proyecto.get("planos_con_prompts") or []
        campos_a = set(_CAMPOS_PASO["animacion"])
        for key, valor in cambios.items():
            if "." in key:
                dot_pos = key.rfind(".")
                pid_str = key[:dot_pos]
                campo = key[dot_pos + 1:]
                pid = pid_str.replace("plano_", "").strip()
                encontrado = False
                for pl in planos:
                    if str(pl.get("id", "")) == pid and campo in campos_a:
                        pl[campo] = valor
                        aplicados.append(f"plano_{pid}.{campo}")
                        encontrado = True
                if not encontrado:
                    aplicados.append(f"plano_{pid}.{campo} — plano no encontrado (ignorado)")
            elif key in campos_a and planos:
                planos[0][key] = valor
                aplicados.append(f"plano_{planos[0].get('id', '0')}.{key}")
        proyecto["planos_con_prompts"] = planos

    elif paso_id == "titulo_portada":
        for campo, valor in cambios.items():
            if campo in _CAMPOS_PASO["titulo_portada"]:
                proyecto[campo] = valor
                aplicados.append(campo)

    return ", ".join(aplicados)


# ---------------------------------------------------------------------------
# Vista previa de los cambios propuestos
# ---------------------------------------------------------------------------

def _diff_legible(contexto_actual: dict, cambios: dict, paso_id: str) -> list[tuple[str, str, str]]:
    """Devuelve lista de (campo, valor_antes, valor_después) para los cambios propuestos."""
    filas: list[tuple[str, str, str]] = []
    nombres = _CAMPOS_PASO.get(paso_id, {})

    for campo, valor_nuevo in cambios.items():
        # Obtener valor actual del contexto
        if paso_id == "desglose":
            # campo puede ser "titulo_0", "action_1", etc.
            partes = campo.rsplit("_", 1)
            if len(partes) == 2 and partes[1].isdigit():
                campo_base, idx = partes[0], int(partes[1])
                escenas = contexto_actual.get("escenas") or []
                antes = escenas[idx].get(campo_base, "") if idx < len(escenas) else ""
            else:
                antes = ""
            nombre_legible = nombres.get(campo.rsplit("_", 1)[0] if "_" in campo and campo.rsplit("_", 1)[1].isdigit() else campo, campo)
        elif paso_id == "personajes" and "." in campo:
            nombre_p, campo_p = campo.split(".", 1)
            personajes = contexto_actual.get("personajes") or []
            antes = next((p.get(campo_p, "") for p in personajes if p.get("nombre", "").lower() == nombre_p.lower()), "")
            nombre_legible = f"{nombre_p} · {nombres.get(campo_p, campo_p)}"
        else:
            antes = str(contexto_actual.get(campo, ""))
            nombre_legible = nombres.get(campo, campo)

        filas.append((nombre_legible, str(antes), str(valor_nuevo)))
    return filas


# ---------------------------------------------------------------------------
# Invalidar pasos dependientes
# ---------------------------------------------------------------------------

def _invalidar_dependientes(proyecto: dict[str, Any], paso_id: str) -> list[str]:
    """Elimina de pasos_completos los pasos que dependen del paso editado.
    Devuelve los nombres de los pasos invalidados.
    """
    invalidos = _INVALIDA.get(paso_id, [])
    if not invalidos:
        return []
    completos: list[str] = list(proyecto.get("pasos_completos") or [])
    invalidados: list[str] = []
    for p in invalidos:
        if p in completos:
            completos.remove(p)
            invalidados.append(_NOMBRES_PASO.get(p, p))
    proyecto["pasos_completos"] = completos
    return invalidados


# ---------------------------------------------------------------------------
# Llamada LLM liviana para el chat
# ---------------------------------------------------------------------------

def _llamar_llm_chat(sistema: str, historial: list[dict], mensaje: str) -> dict[str, Any]:
    """Llama al orquestador con un prompt de chat y devuelve el JSON parseado."""
    from llm import orchestrator as orch
    from llm.types import LLMRequest

    mensajes_txt = "\n".join(
        f"{'Usuario' if m['role'] == 'user' else 'Asistente'}: {m['content']}"
        for m in historial[-6:]
    )
    prompt = f"{mensajes_txt}\nUsuario: {mensaje}" if mensajes_txt else mensaje

    req = LLMRequest(
        system=sistema,
        prompt=prompt,
        step_name="chat_asistente",
        temperature=0.4,
        max_output_tokens=800,
    )
    try:
        resp = orch.call("chat_asistente", req)
    except Exception as exc:  # noqa: BLE001
        return {
            "accion": "responder",
            "cambios": {},
            "mensaje": f"⚠️ No pude procesar tu mensaje ahora ({exc}). Intenta de nuevo.",
        }
    raw = (resp.text or "").strip()

    try:
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)
    except Exception:  # noqa: BLE001
        return {"accion": "responder", "cambios": {}, "mensaje": raw}


# ---------------------------------------------------------------------------
# Componente principal: render del chat en un expander
# ---------------------------------------------------------------------------

def render_chat_asistente(proyecto: dict[str, Any], paso_id: str) -> None:
    """Renderiza el chat asistente al final de un paso."""
    if paso_id not in _CAMPOS_PASO:
        return

    sid = proyecto.get("session_id", "default")
    hist_key = f"_chat_hist_{paso_id}_{sid}"
    preview_key = f"_chat_preview_{paso_id}_{sid}"
    snapshot_key = f"_chat_snapshot_{paso_id}_{sid}"  # para deshacer

    if hist_key not in st.session_state:
        st.session_state[hist_key] = []

    historial: list[dict] = st.session_state[hist_key]
    campos_txt = ", ".join(_CAMPOS_PASO[paso_id].keys())

    with st.expander(f"💬 Asistente — {_NOMBRES_PASO.get(paso_id, paso_id)}", expanded=False):
        if paso_id == "historia":
            st.caption(
                f"Puedo modificar **{campos_txt}** de la versión elegida, o **regenerar las 3 versiones** "
                "si me pides nuevas opciones con tus condiciones. Idioma, duración y estilo los controlas tú."
            )
        else:
            st.caption(
                f"Puedo modificar: **{campos_txt}**. "
                f"Idioma, duración y estilo los controlas tú manualmente."
            )

        # --- Botón de deshacer (solo si hay snapshot guardado) ---
        snapshot = st.session_state.get(snapshot_key)
        if snapshot is not None:
            if st.button("↩️ Deshacer último cambio", key=f"undo_{paso_id}_{sid}"):
                # Restaurar snapshot: copiar cada clave del snapshot al proyecto
                for k, v in snapshot.items():
                    proyecto[k] = copy.deepcopy(v)
                st.session_state.pop(snapshot_key, None)
                st.session_state.pop(preview_key, None)
                from session_store import guardar_sesion_proyecto
                guardar_sesion_proyecto(proyecto)
                st.success("↩️ Cambio deshecho.")
                st.rerun()

        # --- Vista previa pendiente ---
        preview = st.session_state.get(preview_key)
        if preview:
            cambios = preview["cambios"]
            mensaje_llm = preview["mensaje"]
            filas = _diff_legible(preview["contexto"], cambios, paso_id)

            st.info(f"**El asistente propone estos cambios:**\n\n{mensaje_llm}")
            if filas:
                for nombre, antes, despues in filas:
                    with st.container():
                        st.markdown(f"**{nombre}**")
                        col1, col2 = st.columns(2)
                        col1.caption("Antes")
                        col1.text(antes[:300] or "(vacío)")
                        col2.caption("Después")
                        col2.text(despues[:300])

            col_ok, col_no = st.columns(2)
            with col_ok:
                if st.button("✅ Aplicar", key=f"apply_{paso_id}_{sid}"):
                    # Guardar snapshot para deshacer
                    _claves_afectadas = {
                        "version_elegida", "breakdown", "personajes_completos",
                        "personajes_borrador", "escenarios", "escenarios_borrador",
                        "planos_con_prompts", "titulo_sugerido", "hashtags",
                    }
                    st.session_state[snapshot_key] = {
                        k: copy.deepcopy(proyecto[k])
                        for k in _claves_afectadas
                        if k in proyecto
                    }
                    aplicados = _aplicar_cambios(proyecto, paso_id, cambios)
                    invalidados = _invalidar_dependientes(proyecto, paso_id)
                    from session_store import guardar_sesion_proyecto
                    guardar_sesion_proyecto(proyecto)
                    st.session_state.pop(preview_key, None)
                    respuesta = f"✅ Cambié: **{aplicados}**.\n\n{mensaje_llm}"
                    if invalidados:
                        respuesta += (
                            f"\n\n⚠️ Estos pasos ya no reflejan la edición y deberías regenerarlos: "
                            f"**{', '.join(invalidados)}**."
                        )
                    historial.append({"role": "assistant", "content": respuesta})
                    st.session_state[hist_key] = historial
                    st.rerun()

            with col_no:
                if st.button("❌ Descartar", key=f"discard_{paso_id}_{sid}"):
                    st.session_state.pop(preview_key, None)
                    historial.append({
                        "role": "assistant",
                        "content": "Cambios descartados. Dime qué quieres hacer.",
                    })
                    st.session_state[hist_key] = historial
                    st.rerun()

            # No mostrar el input mientras hay una vista previa pendiente
            return

        # --- Historial ---
        for msg in historial[-10:]:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

        # --- Input del usuario ---
        entrada = st.chat_input(
            f"Dime qué cambiar en {_NOMBRES_PASO.get(paso_id, paso_id)}…",
            key=f"chat_input_{paso_id}_{sid}",
        )

        if entrada:
            # Límite de longitud
            if len(entrada) > _MAX_CHARS_ENTRADA:
                st.warning(
                    f"Tu mensaje tiene {len(entrada)} caracteres. "
                    f"El límite es {_MAX_CHARS_ENTRADA}. "
                    "Acórtalo para que pueda procesarlo correctamente."
                )
                return

            historial.append({"role": "user", "content": entrada})
            with st.chat_message("user"):
                st.write(entrada)

            with st.chat_message("assistant"):
                with st.spinner("Pensando…"):
                    contexto = _contexto_paso(proyecto, paso_id)
                    sistema = _build_system(
                        paso_id,
                        json.dumps(contexto, ensure_ascii=False, indent=2),
                    )
                    try:
                        resultado = _llamar_llm_chat(sistema, historial[:-1], entrada)
                    except Exception as exc:  # noqa: BLE001
                        resultado = {
                            "accion": "responder",
                            "cambios": {},
                            "mensaje": f"⚠️ Error inesperado: {exc}. Intenta de nuevo.",
                        }

                accion = resultado.get("accion", "responder")
                cambios = resultado.get("cambios") or {}
                mensaje_resp = resultado.get("mensaje", "")

                if accion == "regenerar_versiones" and paso_id == "historia":
                    instruccion = str((cambios or {}).get("instruccion") or entrada).strip()
                    ficha = dict(proyecto.get("ficha_maestra") or {})
                    if not ficha:
                        respuesta = "⚠️ Aún no hay una ficha maestra generada para regenerar las 3 versiones."
                    else:
                        prev_inst = str(ficha.get("instruccion_usuario") or "").strip()
                        if prev_inst and instruccion.lower() not in prev_inst.lower():
                            ficha["instruccion_usuario"] = f"{prev_inst}\n- {instruccion}"[-1800:]
                        else:
                            ficha["instruccion_usuario"] = instruccion[:1800]
                        if proyecto.get("idea_inicial"):
                            ficha["idea_inicial"] = str(proyecto["idea_inicial"])
                        proyecto["ficha_maestra"] = ficha
                        try:
                            with st.spinner("Regenerando las 3 versiones con tus condiciones…"):
                                from historia import generar_3_versiones_ollama as _gen3_chat
                                nuevas = _gen3_chat(
                                    ficha_maestra=ficha,
                                    estilo_data=proyecto.get("estilo_data"),
                                    excluded_angles=proyecto.get("excluded_angles") or [],
                                    motor=str(proyecto.get("motor") or "gemini"),
                                    modo=str(proyecto.get("modo") or "nueva_historia"),
                                    version=proyecto.get("version_elegida"),
                                )
                            proyecto["versiones_generadas"] = nuevas
                            proyecto["version_elegida"] = None
                            _invalidar_dependientes(proyecto, "historia")
                            from session_store import guardar_sesion_proyecto
                            guardar_sesion_proyecto(proyecto)
                            respuesta = (
                                f"🔄 Regeneré las **3 versiones** con tus condiciones: _{instruccion}_."
                            )
                            st.write(respuesta)
                            historial.append({"role": "assistant", "content": respuesta})
                            st.session_state[hist_key] = historial
                            st.rerun()
                        except Exception as exc_reg:  # noqa: BLE001
                            respuesta = f"⚠️ No se pudieron regenerar las 3 versiones: {exc_reg}"

                elif accion == "modificar" and cambios:
                    # Guardar para vista previa en vez de aplicar directo
                    st.session_state[preview_key] = {
                        "cambios": cambios,
                        "mensaje": mensaje_resp,
                        "contexto": contexto,
                    }
                    respuesta = (
                        f"📝 Preparé los cambios. Revísalos arriba y decide si aplicarlos."
                    )
                else:
                    respuesta = mensaje_resp or "No hay cambios que aplicar."

                st.write(respuesta)
                historial.append({"role": "assistant", "content": respuesta})

            st.session_state[hist_key] = historial
            if accion == "modificar" and cambios:
                st.rerun()
