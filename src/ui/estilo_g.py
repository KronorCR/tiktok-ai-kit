"""Estilo G: galería lateral de miniaturas + editor en cuadrícula de 3 columnas.

Helpers de presentación compartidos por los Pasos 4 (Personajes),
5 (Escenarios) y 6 (Animación). Solo UI: no toca backend ni sesiones.
"""

from __future__ import annotations

import base64
import html
from pathlib import Path
from typing import Any, Optional

import streamlit as st

from ui.theme import md_html

MAX_THUMB_BYTES = 900_000  # no incrustar imágenes enormes en la galería

_CSS_G = """
<style>
.g-wrap { display:flex; gap:14px; align-items:flex-start; }
.g-gal { display:flex; flex-direction:column; gap:8px; }
.g-card { width:100%; border:2px solid var(--border-color,#3b4256); border-radius:12px;
          overflow:hidden; background:var(--secondary-background-color,#1e2233); position:relative; }
.g-card.g-on  { border-color:#818cf8; box-shadow:0 0 0 3px rgba(129,140,248,.20); }
.g-card.g-done { border-color:#22c55e; box-shadow:0 0 0 3px rgba(34,197,94,.16); }
.g-cardimg { height:78px; display:flex; align-items:center; justify-content:center; font-size:26px;
             background:linear-gradient(160deg,#1e1245,#4c1d95); color:rgba(255,255,255,.55); overflow:hidden; }
.g-cardimg img { width:100%; height:100%; object-fit:cover; }
.g-dot { position:absolute; top:5px; right:5px; width:10px; height:10px; border-radius:50%;
         background:#22c55e; box-shadow:0 0 0 2px rgba(0,0,0,.4); }
.g-cardfoot { padding:4px 7px 5px; }
.g-cardname { font-size:11px; font-weight:700; color:var(--text-color,#e6e9f2); }
.g-cardrole { font-size:9px; color:var(--text-color,#9aa4b8); opacity:.7; }
.g-strip { display:flex; align-items:center; gap:10px; padding:9px 13px;
           border:1px solid var(--border-color,#3b4256); border-radius:12px 12px 0 0;
           background:var(--secondary-background-color,#1e2233); }
.g-stripname { font-size:16px; font-weight:800; }
.g-striprole { font-size:11px; opacity:.65; }
.g-stripspec { margin-left:auto; font-size:10px; padding:3px 9px; border-radius:999px;
               background:rgba(139,92,246,.18); color:#c4b5fd; border:1px solid rgba(139,92,246,.28);
               white-space:nowrap; }
.g-stripres { font-size:11px; opacity:.7; margin:2px 0 0; }
.g-okpill { background:#22c55e; color:#fff; border-radius:999px; padding:2px 10px;
            font-size:10px; font-weight:700; margin-left:6px; }
</style>
"""


def inyectar_css_g() -> None:
    """Inyecta el CSS del estilo G (idempotente por run)."""
    if not st.session_state.get("_css_g_inyectado"):
        st.markdown(_CSS_G, unsafe_allow_html=True)
        st.session_state["_css_g_inyectado"] = True


def _b64_thumb(ruta: Optional[Path]) -> Optional[str]:
    """Devuelve un data-URI pequeño de la imagen o None."""
    try:
        if ruta and ruta.is_file() and ruta.stat().st_size <= MAX_THUMB_BYTES:
            data = base64.b64encode(ruta.read_bytes()).decode("ascii")
            return f"data:image/{'jpeg' if ruta.suffix.lower() in ('.jpg', '.jpeg') else 'png'};base64,{data}"
    except OSError:
        pass
    return None


def render_galeria_g(
    items: list[dict[str, Any]],
    sel_key: str,
    key_prefix: str,
    *,
    campo_nombre: str = "nombre",
    campo_rol: str = "rol",
    campo_img: Optional[str] = None,
    emoji: str = "🎬",
) -> int:
    """Galería lateral G. Debe llamarse dentro de la columna izquierda.

    ``items``: dicts con nombre/rol opcional y ruta de imagen opcional.
    Devuelve el índice seleccionado (persistido en session_state).
    """
    n = len(items)
    if n == 0:
        return 0
    sel = st.session_state.get(sel_key, 0)
    if sel >= n:
        sel = n - 1
    for i, it in enumerate(items):
        nombre = html.escape(str(it.get(campo_nombre) or f"Item {i + 1}"))
        rol = html.escape(str(it.get(campo_rol) or ""))
        ruta = it.get(campo_img)
        thumb = _b64_thumb(Path(ruta) if ruta else None)
        clases = "g-card" + (" g-on" if i == sel else "") + (" g-done" if thumb else "")
        img_html = f"<img src='{thumb}' alt=''/>" if thumb else emoji
        dot = "<div class='g-dot'></div>" if thumb else ""
        st.markdown(md_html(f"""
        <div class="{clases}">
            <div class="g-cardimg">{img_html}{dot}</div>
            <div class="g-cardfoot">
                <div class="g-cardname">{nombre}</div>
                <div class="g-cardrole">{rol}</div>
            </div>
        </div>
        """), unsafe_allow_html=True)
        if st.button(
            f"{nombre}",
            key=f"{key_prefix}_sel_{i}",
            use_container_width=True,
            type="primary" if i == sel else "secondary",
        ):
            st.session_state[sel_key] = i
            st.rerun()
    return sel


def render_strip_g(
    nombre: str,
    rol: str = "",
    spec: str = "",
    resumen: str = "",
    completado: bool = False,
) -> None:
    """Franja de nombre estilo G encima del editor."""
    ok = "<span class='g-okpill'>✅ imagen lista</span>" if completado else ""
    st.markdown(md_html(f"""
    <div class="g-strip">
        <div>
            <span class="g-stripname">{html.escape(nombre)}</span>
            {f"<span class='g-striprole'>{' · ' + html.escape(rol)}</span>" if rol else ""}
            {ok}
            <p class="g-stripres">{html.escape(resumen)}</p>
        </div>
        <span class="g-stripspec">{html.escape(spec)}</span>
    </div>
    """), unsafe_allow_html=True)


def grid_g():
    """Atajo para st.columns del grid G (imagen | campos | campos)."""
    return st.columns([0.9, 1.2, 1.2], gap="small")


def franja_ok_g(tiene_imagen: bool) -> str:
    """Etiqueta de estado de imagen para la columna de imagen del editor."""
    return "✅ Imagen cargada" if tiene_imagen else "⬜ Sin imagen"
