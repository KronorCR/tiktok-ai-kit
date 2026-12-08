"""Tema maestro del Estudio V2: CSS global + componentes visuales reutilizables.

Este módulo es SOLO presentación: no importa app_v2 ni backend de negocio,
y solo usa ``streamlit`` para inyectar CSS cuando se le pide.
"""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

# ---------------------------------------------------------------------------
# Paleta del estudio (una sola fuente de verdad visual)
# ---------------------------------------------------------------------------
FONDO: str = "#0F172A"
FONDO_TARJETA: str = "#1E293B"
FONDO_TARJETA_SUAVE: str = "#16213A"
ACENTO: str = "#3B82F6"
ACENTO_FUERTE: str = "#2563EB"
EXITO: str = "#16A34A"
AVISO: str = "#F59E0B"
TEXTO: str = "#E2E8F0"
TEXTO_SUAVE: str = "#94A3B8"
BORDE: str = "rgba(148, 163, 184, 0.22)"

_CSS_GLOBAL: str = f"""
<style>
/* ---------- Base ---------- */
section.main .block-container {{
    padding-top: 1.4rem;
    max-width: 1280px;
}}

/* ---------- Tarjetas ---------- */
.k-card {{
    background: {FONDO_TARJETA};
    border: 1px solid {BORDE};
    border-radius: 14px;
    padding: 16px 18px;
    margin-bottom: 12px;
}}
.k-card--suave {{
    background: {FONDO_TARJETA_SUAVE};
}}
.k-card__titulo {{
    font-weight: 700;
    color: {TEXTO};
    font-size: 15px;
    margin-bottom: 6px;
}}

/* ---------- Banner de paso ---------- */
.k-banner {{
    display: flex;
    gap: 14px;
    align-items: flex-start;
    background: linear-gradient(120deg, {FONDO_TARJETA} 0%, {FONDO_TARJETA_SUAVE} 100%);
    border: 1px solid {BORDE};
    border-left: 4px solid {ACENTO_FUERTE};
    border-radius: 12px;
    padding: 12px 16px;
    margin: 4px 0 14px 0;
}}
.k-banner__icono {{
    font-size: 26px;
    line-height: 1.2;
}}
.k-banner__paso {{
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: {ACENTO};
    margin-bottom: 2px;
}}
.k-banner__titulo {{
    font-size: 16px;
    font-weight: 700;
    color: {TEXTO};
    margin-bottom: 4px;
}}
.k-banner__fila {{
    font-size: 12.5px;
    color: {TEXTO_SUAVE};
    line-height: 1.45;
}}
.k-banner__fila b {{
    color: {TEXTO};
    font-weight: 600;
}}

/* ---------- Chips y pills ---------- */
.k-chip {{
    display: inline-block;
    padding: 2px 9px;
    margin: 2px 4px 2px 0;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 500;
    border: 1px solid {ACENTO}55;
    background: {ACENTO}1A;
    color: {TEXTO};
}}
.k-pill {{
    display: inline-block;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.02em;
}}

/* ---------- Botones y separadores ---------- */
hr {{
    border-color: {BORDE};
}}
div[data-testid="stMetric"] {{
    background: {FONDO_TARJETA};
    border: 1px solid {BORDE};
    border-radius: 10px;
    padding: 10px 12px;
}}
div[data-testid="stExpander"] {{
    border: 1px solid {BORDE};
    border-radius: 12px;
}}
</style>
"""

# ---------------------------------------------------------------------------
# Inyección del CSS maestro (una vez por run)
# ---------------------------------------------------------------------------


def inyectar_tema() -> None:
    """Inyecta el CSS global del estudio (idempotente por run de Streamlit)."""

    if st.session_state.get("_tema_inyectado"):

        return

    st.markdown(_CSS_GLOBAL, unsafe_allow_html=True)

    st.session_state["_tema_inyectado"] = True


# ---------------------------------------------------------------------------
# Componentes reutilizables
# ---------------------------------------------------------------------------


def render_chips_html(etiquetas: list[str], acento: str = ACENTO) -> str:
    """Genera HTML seguro para chips/etiquetas inline."""

    if not etiquetas:

        return ""

    chips: list[str] = []

    for tag in etiquetas:

        limpio = html.escape(str(tag))

        chips.append(

            f"<span class='k-chip' style='border-color:{acento}55;background:{acento}1A;'>{limpio}</span>"

        )

    return "".join(chips)


def pill(texto: str, tipo: str = "info") -> str:
    """Devuelve el HTML de una pill de estado (info, exito, aviso, neutro)."""

    estilos = {

        "info": (f"{ACENTO}1A", f"{ACENTO}55", ACENTO),

        "exito": ("rgba(22,163,74,0.13)", "rgba(22,163,74,0.45)", EXITO),

        "aviso": ("rgba(245,158,11,0.13)", "rgba(245,158,11,0.45)", AVISO),

        "neutro": ("rgba(148,163,184,0.10)", BORDE, TEXTO_SUAVE),

    }

    fondo, borde, color = estilos.get(tipo, estilos["neutro"])

    limpio = html.escape(str(texto))

    return (

        f"<span class='k-pill' style='background:{fondo};border:1px solid {borde};color:{color};'>"

        f"{limpio}</span>"

    )


def banner_paso(

    numero: int,

    titulo: str,

    que_haces: str,

    que_obtienes: str,

    icono: str = "🎬",

    total: int = 8,

) -> None:

    """Banner contextual de paso: 'Paso X de N · qué haces aquí · qué obtienes'."""

    paso_txt = html.escape(f"Paso {numero} de {total}")

    titulo_txt = html.escape(titulo)

    haces_txt = html.escape(que_haces)

    obtienes_txt = html.escape(que_obtienes)

    st.markdown(

        f"""

        <div class="k-banner">

            <div class="k-banner__icono">{html.escape(icono)}</div>

            <div style="flex:1;">

                <div class="k-banner__paso">{paso_txt}</div>

                <div class="k-banner__titulo">{titulo_txt}</div>

                <div class="k-banner__fila"><b>Aquí eliges:</b> {haces_txt}</div>

                <div class="k-banner__fila"><b>Obtienes:</b> {obtienes_txt}</div>

            </div>

        </div>

        """,

        unsafe_allow_html=True,

    )


# ---------------------------------------------------------------------------
# Copia descriptiva por paso (texto del banner para cada paso del flujo)
# ---------------------------------------------------------------------------
BANNERS_PASOS: dict[str, dict[str, Any]] = {

    "inicio": {

        "numero": 0,
        "icono": "🏠",
        "titulo": "Inicio del proyecto",
        "que_haces": "el modo de trabajo (nueva historia, remake o segunda parte) y el idioma y la duración.",
        "que_obtienes": "un proyecto activo listo para elegir estilo visual.",
    },

    "estilo": {

        "numero": 1,
        "icono": "🎨",
        "titulo": "Estilo visual",
        "que_haces": "la familia visual del video, con vista previa y filtro.",
        "que_obtienes": "un estilo fijado que guiará todos los prompts de imagen.",
    },

    "historia": {

        "numero": 2,
        "icono": "📖",
        "titulo": "Historia",
        "que_haces": "cómo generar la historia: Ollama gratis, Gemini preciso o escritura manual.",
        "que_obtienes": "3 versiones de historia para elegir (o la tuya) con gancho, giro y final.",
    },

    "desglose": {

        "numero": 3,
        "icono": "🎬",
        "titulo": "Desglose escena por escena",
        "que_haces": "revisar y corregir el desglose: escenas, diálogos, hooks y duración.",
        "que_obtienes": "la estructura completa del video validada, lista para fichar personajes.",
    },

    "personajes": {

        "numero": 4,
        "icono": "👤",
        "titulo": "Personajes",
        "que_haces": "revisar las fichas visuales: paleta, rasgos y prompt de cada personaje.",
        "que_obtienes": "la biblia visual que mantiene a los personajes consistentes entre escenas.",
    },

    "escenarios": {

        "numero": 5,
        "icono": "🏞",
        "titulo": "Escenarios",
        "que_haces": "revisar los escenarios extraídos y sus prompts de imagen ensamblados.",
        "que_obtienes": "prompts visuales por escenario, listos para generar imágenes.",
    },

    "animacion": {

        "numero": 6,
        "icono": "🎞",
        "titulo": "Animación",
        "que_haces": "revisar el storyboard de planos y sus prompts completos.",
        "que_obtienes": "la lista de planos con prompts enriquecidos para animar o generar imágenes.",
    },

    "titulo_portada": {

        "numero": 7,
        "icono": "🏷",
        "titulo": "Título y portada",
        "que_haces": "elegir entre los títulos generados y la descripción de portada.",
        "que_obtienes": "título, descripción y hashtags finales del video.",
    },

    "publicacion": {

        "numero": 8,
        "icono": "📦",
        "titulo": "Publicación",
        "que_haces": "revisar el kit completo antes de exportarlo.",
        "que_obtienes": "el kit final (.zip): guion, personajes, escenarios, planos y metadata.",
    },

}


def banner_de_paso(pid: str) -> None:

    """Renderiza el banner estándar de un paso del flujo por su id."""

    cfg = BANNERS_PASOS.get(pid)

    if not cfg:

        return

    banner_paso(

        numero=int(cfg["numero"]),

        titulo=str(cfg["titulo"]),

        que_haces=str(cfg["que_haces"]),

        que_obtienes=str(cfg["que_obtienes"]),

        icono=str(cfg["icono"]),

        total=8,

    )


# ---------------------------------------------------------------------------
# Limpieza de estado transitorio de widgets (compartida entre módulos ui/)
# ---------------------------------------------------------------------------


def limpiar_claves_ui_sesion() -> None:

    """Limpia estado transitorio de widgets al cambiar o crear proyecto."""

    claves = (

        "modo_historia_manual",

        "prompt_gemini_copiado",

        "estilo_modal_idx",

        "gemini_ficha_textarea",

        "paso0_idea_inicial",

        "input_estilo_custom_notas",

        "ollama_tesis_input",

        "pipeline_corriendo",

        "titulo_editado",

        "desc_portada_input",

        "hashtags_input",

    )

    for k in claves:

        st.session_state.pop(k, None)

    for k in list(st.session_state.keys()):

        if k.startswith(("upload_cache_", "p3_", "p4_", "p5_", "p6_", "p7_", "p8_", "prompt_plano_", "estado_plano_")):

            st.session_state.pop(k, None)
