"""Panel lateral del Estudio V2 (solo presentación + acciones inyectadas).

No importa backend ni ``app_v2``: las funciones de sesión llegan como
callbacks desde el router, así este módulo queda 100 % UI.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Optional

import streamlit as st

from ui.theme import (
    limpiar_claves_ui_sesion,
    pill,
    render_chips_html,
)

# ---------------------------------------------------------------------------
# API esperada del router (todas inyectadas desde app_v2)
# ---------------------------------------------------------------------------
# on_nuevo() -> dict            : crea y guarda un proyecto nuevo
# on_cargar(session_id) -> dict | None : lee una sesión guardada
# listar_sesiones() -> list[dict] : sesiones disponibles en data/sessions
# sincronizar(proyecto) -> None  : re-sincroniza pasos_completos tras cargar


def render_sidebar(

    proyecto: dict[str, Any],

    *,

    on_nuevo: Callable[[], dict[str, Any]],

    on_cargar: Callable[[str], Optional[dict[str, Any]]],

    listar_sesiones: Callable[[], list[dict[str, Any]]],

    sincronizar: Callable[[dict[str, Any]], None],

    total_pasos: int = 9,

) -> None:

    """Renderiza el panel lateral: avance, resumen, herramientas y sesiones."""

    with st.sidebar:

        st.header("Proyecto actual")

        # --- Indicador de avance (X de N) ---

        completados = len(list(proyecto.get("pasos_completos") or []))

        st.markdown(

            pill(f"{completados} / {total_pasos} pasos completos", "exito" if completos_listos(completados, total_pasos) else "info"),

            unsafe_allow_html=True,

        )

        # --- Resumen en chips ---

        chips = [

            f"Modo: {proyecto.get('modo') or '—'}",

            f"Estilo: {proyecto.get('estilo_id') or '—'}",

            f"Motor: {proyecto.get('motor') or 'ollama'}",

        ]

        st.markdown(render_chips_html(chips, acento="#2563EB"), unsafe_allow_html=True)

        st.caption(f"Sesión: `{proyecto['session_id']}`")

        if proyecto.get("video_referencia"):

            st.write(f"**Video:** `{Path(proyecto['video_referencia']).name}`")

        if proyecto.get("run_id"):

            st.write(f"**Run ID:** `{proyecto['run_id']}`")

        if st.button("✨ Nuevo proyecto", use_container_width=True):

            nuevo = on_nuevo()

            st.session_state["proyecto"] = nuevo

            limpiar_claves_ui_sesion()

            st.rerun()

        st.divider()

        # --- Herramientas técnicas (colapsadas por defecto) ---

        with st.expander("🧠 Herramientas técnicas", expanded=False):

            st.caption("RAM de Ollama")

            if st.button("Liberar RAM (descargar bge-m3)", use_container_width=True, key="btn_liberar_bge"):

                try:

                    import json as _json

                    import urllib.request

                    body = _json.dumps({"model": "bge-m3:latest", "keep_alive": 0}).encode()

                    req = urllib.request.Request(

                        "http://localhost:11434/api/generate",

                        data=body,

                        headers={"Content-Type": "application/json"},

                        method="POST",

                    )

                    urllib.request.urlopen(req, timeout=10)

                    st.success("bge-m3 descargado de RAM. Vuelve a generar las 3 versiones.")

                except Exception as _exc:

                    st.warning(f"No se pudo descargar bge-m3: {_exc}")

        st.divider()

        # --- Reanudar sesión ---

        st.subheader("Reanudar sesión")

        sesiones = listar_sesiones()

        otras = [s for s in sesiones if s["session_id"] != proyecto["session_id"]]

        if not otras:

            st.caption("No hay otras sesiones guardadas todavía.")

        else:

            opciones = {

                s["session_id"]: f"{s['session_id']} → {s['modo']} → {s['paso_actual']}"

                for s in otras

            }

            elegida = st.selectbox(

                "Sesiones en data/sessions",

                options=list(opciones.keys()),

                format_func=lambda sid: opciones[sid],

                key="sidebar_select_sesion",

            )

            if st.button("📂 Cargar sesión", use_container_width=True):

                cargada = on_cargar(elegida)

                if cargada is not None:

                    sincronizar(cargada)

                    st.session_state["proyecto"] = cargada

                    limpiar_claves_ui_sesion()

                    st.rerun()

                else:

                    st.error("No se pudo leer el archivo JSON de esa sesión.")


def completos_listos(completados: int, total: int) -> bool:

    """True cuando el flujo completo está listo (para el color del pill)."""

    return total > 0 and completados >= total
