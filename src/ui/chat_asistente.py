"""
Chat asistente contextual por paso.

Aparece como expander al final de cada paso. Sabe en qué paso está y solo
modifica los campos de texto que ese paso genera (nunca idioma, duración
ni estilo -- esos son decisiones del usuario).

Campos modificables por paso:
  Paso 2 (historia) : version.titulo, version.angulo, version.sinopsis,
                      version.hook_apertura, version.gancho_final,
                      version.que_cambia, version.como_sirve_a_la_tesis,
                      version.ambientacion
  Paso 3 (desglose) : escena.accion, escena.descripcion_visual,
                      escena.dialogo_principal, escena.emocion_protagonista
  Paso 4 (personajes): personaje.descripcion_visual, personaje.vestuario,
                       personaje.rasgo_visual, personaje.descripcion_completa,
                       personaje.ancla_consistencia
  Paso 5 (escenarios): escenario.descripcion_visual, escenario.atmosfera,
                       escenario.escena_prompt_en
  Paso 6 (animación) : plano.prompt_completo, plano.accion, plano.emocion
  Paso 7 (título)    : titulo, hashtags, hook_apertura
"""
from __future__ import annotations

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
        # Campos reales del schema de breakdown (ver constants.GEMINI_EXTRACTION_PROMPT)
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

# ---------------------------------------------------------------------------
# Prompt de sistema para el LLM del chat
# ---------------------------------------------------------------------------

def _build_system(paso_id: str, contexto_json: str) -> str:
    campos = _CAMPOS_PASO.get(paso_id, {})
    campos_txt = "\n".join(f"  - {k}: {v}" for k, v in campos.items())
    return (
        f"Eres el asistente de edición del Paso '{_NOMBRES_PASO.get(paso_id, paso_id)}' "
        f"de un generador de videos TikTok.\n\n"
        f"REGLAS ABSOLUTAS:\n"
        f"1. Solo puedes modificar estos campos:\n{campos_txt}\n"
        f"2. NUNCA cambies: idioma, duración, estilo visual, modo, ni ningún campo "
        f"que no esté en la lista anterior. Si el usuario lo pide, respóndele que "
        f"esos campos los controla el usuario manualmente.\n"
        f"3. Devuelve SIEMPRE un JSON con exactamente esta estructura:\n"
        f'   {{"accion": "modificar" | "responder", '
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
        # Campo real: proyecto["breakdown"]["scenes"] (no "desglose")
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
# Aplicar cambios al proyecto
# ---------------------------------------------------------------------------

def _aplicar_cambios(proyecto: dict[str, Any], paso_id: str, cambios: dict[str, Any]) -> str:
    """Aplica los cambios al proyecto en memoria. Devuelve resumen de lo aplicado."""
    if not cambios:
        return ""
    aplicados = []

    if paso_id == "historia":
        v = proyecto.get("version_elegida") or {}
        for campo, valor in cambios.items():
            if campo in _CAMPOS_PASO["historia"]:
                v[campo] = valor
                aplicados.append(campo)
        proyecto["version_elegida"] = v

    elif paso_id == "desglose":
        # Campo real: proyecto["breakdown"]["scenes"] (no "desglose")
        bd = proyecto.get("breakdown") or {}
        escenas = bd.get("scenes") or []
        campos_validos = set(_CAMPOS_PASO["desglose"])
        # Formato esperado del LLM: {"titulo_0": "...", "action_1": "..."}
        # o {"titulo": "...", "escena_id": "E1"}
        escena_id_target = cambios.pop("escena_id", None)
        for key, valor in cambios.items():
            # Detectar campo con sufijo de índice: "titulo_0", "action_2"
            partes = key.rsplit("_", 1)
            if len(partes) == 2 and partes[0] in campos_validos and partes[1].isdigit():
                campo, idx_str = partes[0], partes[1]
                idx = int(idx_str)
                if 0 <= idx < len(escenas):
                    escenas[idx][campo] = valor
                    aplicados.append(f"{campo}[{idx}]")
                else:
                    aplicados.append(f"{campo}[{idx}] — índice fuera de rango (ignorado)")
            elif key in campos_validos:
                # Aplicar por escena_id si se dio, si no a la primera
                if escena_id_target:
                    for esc in escenas:
                        if str(esc.get("id", "")) == str(escena_id_target):
                            esc[key] = valor
                            aplicados.append(f"{key}[id={escena_id_target}]")
                            break
                elif escenas:
                    escenas[0][key] = valor
                    aplicados.append(f"{key}[0]")
        bd["scenes"] = escenas
        proyecto["breakdown"] = bd

    elif paso_id == "personajes":
        lista = proyecto.get("personajes_completos") or proyecto.get("personajes_borrador") or []
        # cambios = {"Mateo.descripcion_visual": "...", "Madre.vestuario": "..."}
        for key, valor in cambios.items():
            if "." in key:
                nombre_p, campo = key.split(".", 1)
                for p in lista:
                    if p.get("nombre", "").lower() == nombre_p.lower() and campo in _CAMPOS_PASO["personajes"]:
                        p[campo] = valor
                        aplicados.append(f"{nombre_p}.{campo}")
            elif key in _CAMPOS_PASO["personajes"] and lista:
                lista[0][key] = valor
                aplicados.append(key)
        if proyecto.get("personajes_completos"):
            proyecto["personajes_completos"] = lista
        else:
            proyecto["personajes_borrador"] = lista

    elif paso_id == "escenarios":
        lista = proyecto.get("escenarios") or proyecto.get("escenarios_borrador") or []
        for key, valor in cambios.items():
            if "." in key:
                nombre_e, campo = key.split(".", 1)
                for e in lista:
                    nombre_e_real = e.get("nombre", e.get("id", ""))
                    if nombre_e_real.lower() == nombre_e.lower() and campo in _CAMPOS_PASO["escenarios"]:
                        e[campo] = valor
                        aplicados.append(f"{nombre_e_real}.{campo}")
            elif key in _CAMPOS_PASO["escenarios"] and lista:
                lista[0][key] = valor
                aplicados.append(key)
        if proyecto.get("escenarios"):
            proyecto["escenarios"] = lista
        else:
            proyecto["escenarios_borrador"] = lista

    elif paso_id == "animacion":
        planos = proyecto.get("planos_con_prompts") or []
        for key, valor in cambios.items():
            # clave: "plano_1.prompt_completo" o "prompt_completo_0"
            if "." in key:
                pid_str, campo = key.split(".", 1)
                pid = pid_str.replace("plano_", "")
                for pl in planos:
                    if str(pl.get("id", "")) == pid and campo in _CAMPOS_PASO["animacion"]:
                        pl[campo] = valor
                        aplicados.append(f"plano_{pid}.{campo}")
            elif key in _CAMPOS_PASO["animacion"] and planos:
                planos[0][key] = valor
                aplicados.append(key)
        proyecto["planos_con_prompts"] = planos

    elif paso_id == "titulo_portada":
        for campo, valor in cambios.items():
            if campo in _CAMPOS_PASO["titulo_portada"]:
                proyecto[campo] = valor
                aplicados.append(campo)

    return ", ".join(aplicados)


# ---------------------------------------------------------------------------
# Llamada LLM liviana para el chat
# ---------------------------------------------------------------------------

def _llamar_llm_chat(sistema: str, historial: list[dict], mensaje: str) -> dict[str, Any]:
    """Llama al orquestador con un prompt de chat y devuelve el JSON parseado."""
    from llm import orchestrator as orch
    from llm.types import LLMRequest

    mensajes_txt = "\n".join(
        f"{'Usuario' if m['role'] == 'user' else 'Asistente'}: {m['content']}"
        for m in historial[-6:]  # últimos 6 turnos para no sobrecargar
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
    except Exception as exc:
        return {
            "accion": "responder",
            "cambios": {},
            "mensaje": f"⚠️ No pude procesar tu mensaje ahora ({exc}). Intenta de nuevo.",
        }
    raw = (resp.text or "").strip()

    # Intentar parsear JSON
    try:
        # Limpiar markdown code fences si las hay
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)
    except Exception:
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
    if hist_key not in st.session_state:
        st.session_state[hist_key] = []

    historial: list[dict] = st.session_state[hist_key]
    campos_txt = ", ".join(_CAMPOS_PASO[paso_id].keys())

    with st.expander(f"💬 Asistente — {_NOMBRES_PASO.get(paso_id, paso_id)}", expanded=False):
        st.caption(
            f"Puedo modificar: **{campos_txt}**. "
            f"Idioma, duración y estilo los controlas tú manualmente."
        )

        # Mostrar historial
        for msg in historial[-10:]:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

        # Input del usuario
        entrada = st.chat_input(
            f"Dime qué cambiar en {_NOMBRES_PASO.get(paso_id, paso_id)}…",
            key=f"chat_input_{paso_id}_{sid}",
        )

        if entrada:
            historial.append({"role": "user", "content": entrada})
            with st.chat_message("user"):
                st.write(entrada)

            with st.chat_message("assistant"):
                with st.spinner("Pensando…"):
                    contexto = _contexto_paso(proyecto, paso_id)
                    sistema = _build_system(paso_id, json.dumps(contexto, ensure_ascii=False, indent=2))
                    resultado = _llamar_llm_chat(sistema, historial[:-1], entrada)

                accion = resultado.get("accion", "responder")
                mensaje_resp = resultado.get("mensaje", "")
                cambios = resultado.get("cambios") or {}

                if accion == "modificar" and cambios:
                    from session_store import guardar_sesion_proyecto
                    aplicados = _aplicar_cambios(proyecto, paso_id, cambios)
                    guardar_sesion_proyecto(proyecto)
                    respuesta = f"✅ Cambié: **{aplicados}**.\n\n{mensaje_resp}"
                else:
                    respuesta = mensaje_resp or "No hay cambios que aplicar."

                st.write(respuesta)
                historial.append({"role": "assistant", "content": respuesta})

            st.session_state[hist_key] = historial
