"""Panel lateral del Estudio V2 (solo presentación + acciones inyectadas).

No importa backend ni ``app_v2``: las funciones de sesión llegan como
callbacks desde el router, así este módulo queda 100 % UI.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Optional

import streamlit as st

from ui.theme import (
    ACENTO,
    limpiar_claves_ui_sesion,
    pill,
    render_chips_html,
)

# Orden y metadatos de los pasos del flujo
_PASOS_META: list[dict[str, str]] = [
    {"id": "inicio",          "num": "0", "label": "Inicio"},
    {"id": "estilo",          "num": "1", "label": "Estilo"},
    {"id": "historia",        "num": "2", "label": "Historia"},
    {"id": "desglose",        "num": "3", "label": "Desglose"},
    {"id": "personajes",      "num": "4", "label": "Personajes"},
    {"id": "escenarios",      "num": "5", "label": "Escenarios"},
    {"id": "animacion",       "num": "6", "label": "Animación"},
    {"id": "titulo_portada",  "num": "7", "label": "Títulos"},
    {"id": "publicacion",     "num": "8", "label": "Publicación"},
]

_CSS_SIDEBAR: str = """
<style>
/* Stepper lateral */
.k-stepper { display: flex; flex-direction: column; gap: 2px; padding: 10px 0; }
.k-step {
    display: flex; align-items: center; gap: 10px;
    padding: 7px 10px; border-radius: var(--k-radius-sm, 8px); cursor: default;
    border: 1px solid transparent;
    transition: background var(--k-dur, 160ms) var(--k-ease, ease),
                border-color var(--k-dur, 160ms) var(--k-ease, ease);
}
.k-step--done  { opacity: 1; }
.k-step--active {
    background: rgba(99,102,241,0.12);
    border-color: rgba(99,102,241,0.32);
    box-shadow: 0 0 16px rgba(99,102,241,0.10);
}
.k-step-dot {
    width: 25px; height: 25px; border-radius: var(--k-radius-sm, 8px);
    display: flex; align-items: center; justify-content: center;
    font-size: var(--k-fs-xs, 0.71875rem); font-weight: 800; flex-shrink: 0;
    transition: all var(--k-dur, 160ms) var(--k-ease, ease);
}
.k-step-dot--done   { background: rgba(34,197,94,0.15); color: var(--k-ok, #4ADE80); border: 1px solid rgba(34,197,94,0.28); }
.k-step-dot--active { background: var(--k-grad, linear-gradient(135deg,#2563EB,#4F46E5)); color: #fff; box-shadow: var(--k-shadow-accent, 0 4px 16px rgba(79,70,229,.35)); }
.k-step-dot--pend   { background: rgba(148,163,184,0.06); color: var(--k-text-faint, #8B9AB3); border: 1px solid var(--k-line-strong, rgba(148,163,184,0.24)); }
.k-step-label { font-size: var(--k-fs-sm, 0.84375rem); font-weight: 500; color: var(--k-text-faint, #8B9AB3); transition: color var(--k-dur, 160ms) var(--k-ease, ease); }
.k-step--active .k-step-label { color: var(--k-accent-text, #A5B4FC); font-weight: 700; }
.k-step--done  .k-step-label  { color: var(--k-ok, #4ADE80); }
.k-step-conn {
    width: 2px; height: 8px; margin: 0 auto 0 21px;
    border-radius: var(--k-radius-pill, 999px); background: rgba(148,163,184,0.12);
}
.k-step-conn--done { background: rgba(34,197,94,0.28); }
/* Sidebar Header */
.k-sb-header {
    background: rgba(26, 34, 53, 0.65);
    border: 1px solid var(--k-line, rgba(148,163,184,0.14));
    border-top: 2px solid var(--k-accent, #6366F1);
    border-radius: var(--k-radius, 12px);
    padding: 12px 14px;
    margin-bottom: 10px;
}
.k-sb-meta {
    font-size: var(--k-fs-sm, 0.84375rem);
    color: var(--k-text-soft, #A3B1C6);
    margin-top: 6px;
}
.k-sb-meta b { color: var(--k-text, #E2E8F0); }
.k-sb-status {
    display: inline-block;
    margin-top: 6px;
    font-size: var(--k-fs-xs, 0.71875rem);
    font-weight: 600;
}
/* Logo */
.k-logo {
    font-family: var(--k-font-display, 'Archivo', sans-serif);
    font-size: var(--k-fs-base, 0.9375rem); font-weight: 800; color: var(--k-text, #E2E8F0);
    display: flex; align-items: center; gap: 9px;
}
.k-logo-icon {
    width: 28px; height: 28px; border-radius: var(--k-radius-sm, 8px);
    background: var(--k-grad, linear-gradient(135deg,#2563EB,#4F46E5));
    display: flex; align-items: center; justify-content: center;
    font-size: 14px; box-shadow: var(--k-shadow-accent, 0 4px 16px rgba(79,70,229,.35));
}
</style>
"""


def _stepper_html(paso_actual: str, pasos_completos: set[str]) -> str:
    """Genera el HTML del stepper vertical AB."""

    items: list[str] = []
    for i, p in enumerate(_PASOS_META):
        pid = p["id"]
        es_done   = pid in pasos_completos
        es_active = pid == paso_actual

        cls_step = "k-step"
        if es_done:   cls_step += " k-step--done"
        if es_active: cls_step += " k-step--active"

        cls_dot = "k-step-dot"
        if es_done:        cls_dot += " k-step-dot--done";  dot_txt = "✓"
        elif es_active:    cls_dot += " k-step-dot--active"; dot_txt = p["num"]
        else:              cls_dot += " k-step-dot--pend";   dot_txt = p["num"]

        item = (
            f'<div class="{cls_step}">'
            f'  <div class="{cls_dot}">{dot_txt}</div>'
            f'  <div class="k-step-label">{p["label"]}</div>'
            f'</div>'
        )
        items.append(item)

        # Conector entre pasos
        if i < len(_PASOS_META) - 1:
            conn_cls = "k-step-conn--done" if es_done else ""
            items.append(f'<div class="k-step-conn {conn_cls}"></div>')

    return f'<div class="k-stepper">{"".join(items)}</div>'


# ---------------------------------------------------------------------------
# API esperada del router (todas inyectadas desde app_v2)
# ---------------------------------------------------------------------------

def render_sidebar(

    proyecto: dict[str, Any],

    *,

    on_nuevo: Callable[[], dict[str, Any]],

    on_cargar: Callable[[str], Optional[dict[str, Any]]],

    listar_sesiones: Callable[[], list[dict[str, Any]]],

    sincronizar: Callable[[dict[str, Any]], None],

    total_pasos: int = 9,

) -> None:

    """Renderiza el panel lateral: logo, stepper, resumen, herramientas y sesiones."""

    with st.sidebar:

        # CSS del stepper (emitido en cada run para no perderse en st.rerun())
        st.markdown(_CSS_SIDEBAR, unsafe_allow_html=True)

        # --- Sidebar Header ---
        try:
            import storage as _st
            import db_cloud as _dbc
            _turso = bool(_dbc._USE_TURSO)
            _r2    = bool(_st._USE_R2)
        except Exception:
            _turso = _r2 = False

        if _turso and _r2:
            _estado_nube = '<span class="k-sb-status" style="color:var(--k-ok,#4ADE80)">☁️ Nube activa</span>'
        elif _turso or _r2:
            _partes = ("Turso" if _turso else "") + (" R2" if _r2 else "")
            _estado_nube = f'<span class="k-sb-status" style="color:#FCD34D">⚡ Nube parcial ({_partes.strip()})</span>'
        else:
            _estado_nube = '<span class="k-sb-status" style="color:var(--k-text-soft,#A3B1C6)">💾 Modo local</span>'

        _modos_legibles = {
            "nueva_historia": "Nueva historia",
            "remake": "Remake",
            "segunda_parte": "Segunda parte",
        }
        _modo_raw = str(proyecto.get("modo") or "")
        _modo_txt = _modos_legibles.get(_modo_raw, "Nuevo")

        st.markdown(
            f'<div class="k-sb-header">'
            f'  <div class="k-logo"><div class="k-logo-icon">🎬</div>TikTok AI Kit</div>'
            f'  <div class="k-sb-meta">Modo: <b>{_modo_txt}</b></div>'
            f'  {_estado_nube}'
            f'</div>',
            unsafe_allow_html=True,
        )

        # --- Stepper vertical AB ---
        paso_actual  = str(proyecto.get("paso_actual") or "inicio")
        completos    = set(proyecto.get("pasos_completos") or [])
        completados  = len(completos)

        st.markdown(_stepper_html(paso_actual, completos), unsafe_allow_html=True)

        st.divider()

        # --- Avance resumido ---
        st.markdown(
            pill(
                f"{completados} / {total_pasos} pasos completos",
                "exito" if completos_listos(completados, total_pasos) else "info",
            ),
            unsafe_allow_html=True,
        )

        chips = [
            f"Estilo: {proyecto.get('estilo_id') or '—'}",
            f"Motor: {proyecto.get('motor') or 'ollama'}",
        ]
        st.markdown(render_chips_html(chips), unsafe_allow_html=True)

        if st.button("✨ Nuevo proyecto", use_container_width=True):

            nuevo = on_nuevo()

            st.session_state["proyecto"] = nuevo

            limpiar_claves_ui_sesion()

            st.rerun()

        st.divider()

        # --- Herramientas técnicas (colapsadas) ---

        with st.expander("🧠 Herramientas técnicas", expanded=False):

            st.caption("RAM de Ollama")

            if st.button("Liberar RAM (descargar bge-m3)", use_container_width=True, key="btn_liberar_bge"):

                try:

                    import json as _json

                    import urllib.request

                    from constants import OLLAMA_HOST as _ollama_host

                    body = _json.dumps({"model": "bge-m3:latest", "keep_alive": 0}).encode()

                    req = urllib.request.Request(

                        f"{_ollama_host}/api/generate",

                        data=body,

                        headers={"Content-Type": "application/json"},

                        method="POST",

                    )

                    urllib.request.urlopen(req, timeout=10)

                    st.success("bge-m3 descargado de RAM. Vuelve a generar las 3 versiones.")

                except Exception as _exc:

                    st.warning(f"No se pudo descargar bge-m3: {_exc}")

        st.divider()

        # --- Métricas del Orquestador (Fase 8) ---
        st.markdown("### 📊 Métricas")
        if st.button("Ver Dashboard de Métricas", use_container_width=True, key="btn_dashboard_metricas"):
            # Streamlit no tiene switch_page en versiones <1.30
            # Alternativa: abrir en nueva pestaña con link
            st.markdown(
                '<a href="http://localhost:8503" target="_blank" '
                'style="display:block;text-align:center;padding:8px;background:rgba(99,102,241,0.15);'
                'border-radius:8px;color:#A5B4FC;text-decoration:none;font-weight:600;">'
                '📊 Abrir Dashboard (puerto 8503)</a>',
                unsafe_allow_html=True
            )
            st.caption("Ejecuta: `streamlit run src/dashboard_metrics.py --server.port 8503`")

        st.divider()

        # --- Nombre del proyecto actual (editable) ---
        nombre_actual = str(proyecto.get("nombre_proyecto") or "")
        nuevo_nombre = st.text_input(
            "📌 Nombre del proyecto",
            value=nombre_actual,
            placeholder="Se llena automáticamente al completar el Paso 3…",
            key=f"sidebar_nombre_{proyecto['session_id']}",
            label_visibility="visible",
        )
        if nuevo_nombre != nombre_actual:
            proyecto["nombre_proyecto"] = nuevo_nombre.strip()
            from session_store import guardar_sesion_proyecto as _guardar_sp
            _guardar_sp(proyecto)

        st.divider()

        # --- Reanudar sesión ---

        st.subheader("Reanudar sesión")

        sesiones = listar_sesiones()

        otras = [s for s in sesiones if s["session_id"] != proyecto["session_id"]]

        if not otras:

            st.caption("No hay otras sesiones guardadas todavía.")

        else:

            def _label_sesion(s: dict) -> str:
                nombre = str(s.get("nombre_proyecto") or "").strip()
                paso = str(s.get("paso_actual") or "inicio")
                modo = str(s.get("modo") or "—")
                if nombre:
                    return f"📌 {nombre}  ·  {modo}  ·  {paso}"
                return f"📝 Sin título  ·  {modo}  ·  {paso}"

            opciones = {s["session_id"]: _label_sesion(s) for s in otras}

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
