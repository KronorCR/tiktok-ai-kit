"""Tema maestro del Estudio V2: CSS global + componentes visuales reutilizables.

Este módulo es SOLO presentación: no importa app_v2 ni backend de negocio,
y solo usa ``streamlit`` para inyectar CSS cuando se le pide.
"""

from __future__ import annotations

import html
import re
import textwrap
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

# ---------------------------------------------------------------------------
# Paleta del estudio A+B (una sola fuente de verdad visual)
# Blend: azul de A (#3B82F6) + violeta de B (#8B5CF6) → Indigo (#6366F1)
# ---------------------------------------------------------------------------
FONDO: str = "#0C1120"
FONDO_MID: str = "#111827"
FONDO_TARJETA: str = "#1A2235"
FONDO_TARJETA_SUAVE: str = "#161E2E"
ACENTO: str = "#6366F1"          # indigo blend A+B
ACENTO_FUERTE: str = "#4F46E5"
ACENTO_GLOW: str = "rgba(99,102,241,0.25)"
EXITO: str = "#22C55E"
AVISO: str = "#F59E0B"
TEXTO: str = "#E2E8F0"
TEXTO_SUAVE: str = "#94A3B8"
BORDE: str = "rgba(148, 163, 184, 0.12)"

_CSS_GLOBAL: str = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');

:root {
    /* ---------- Superficies ---------- */
    --k-ink:           #0C1120;
    --k-ink-deep:      #080C16;
    --k-surface:       #1A2235;
    --k-surface-2:     #161E2E;

    /* ---------- Texto (mínimo 4.5:1 sobre superficie) ---------- */
    --k-text:          #E2E8F0;   /* 12.9:1 */
    --k-text-soft:     #A3B1C6;   /* 7.3:1 */
    --k-text-faint:    #8B9AB3;   /* 5.6:1 */

    /* ---------- Acento: tres roles, un solo índigo ---------- */
    --k-accent:        #6366F1;
    --k-accent-text:   #A5B4FC;   /* 8.0:1 */
    --k-grad:          linear-gradient(135deg, #2563EB, #4F46E5);
    --k-shadow-accent: 0 4px 16px rgba(79,70,229,.35);

    /* ---------- Estado ---------- */
    --k-ok:            #4ADE80;
    --k-ok-fill:       #22C55E;
    --k-danger:        #FB7185;

    /* ---------- Líneas ---------- */
    --k-line:          rgba(148,163,184,.14);
    --k-line-strong:   rgba(148,163,184,.24);

    /* ---------- Tipografía (escala 5 pasos + micro) ---------- */
    --k-font-display:  'Archivo', system-ui, sans-serif;
    --k-font-body:     'Space Grotesk', system-ui, sans-serif;
    --k-fs-xl:         2rem;       /* 32 px · h1 */
    --k-fs-lg:         1.375rem;   /* 22 px · h2 */
    --k-fs-md:         1.0625rem;  /* 17 px · h3 y títulos de tarjeta */
    --k-fs-base:       .9375rem;   /* 15 px · cuerpo y controles */
    --k-fs-sm:         .84375rem;  /* 13.5 px · texto auxiliar */
    --k-fs-xs:         .71875rem;  /* 11.5 px · micro, nunca menos */

    /* ---------- Forma ---------- */
    --k-radius-sm:     8px;
    --k-radius:        12px;
    --k-radius-lg:     14px;
    --k-radius-pill:   999px;

    /* ---------- Movimiento ---------- */
    --k-ease:          cubic-bezier(.4,0,.2,1);
    --k-dur:           160ms;
}

/* ---------- Keyframes (Awwwards motion adaptado a Streamlit) ---------- */
@keyframes kAmbientBreath {
    0%   { opacity: 0.72; transform: scale(1) translate3d(0, 0, 0); }
    100% { opacity: 1;    transform: scale(1.03) translate3d(0, -8px, 0); }
}

@keyframes kFadeInUp {
    from { opacity: 0; transform: translate3d(0, 10px, 0); }
    to   { opacity: 1; transform: translate3d(0, 0, 0); }
}

@keyframes kSvgPulse {
    0%, 100% { transform: scale(1); opacity: 0.9; }
    50%      { transform: scale(1.08); opacity: 1; }
}

@keyframes kSvgOrbit {
    from { transform: rotate(0deg); }
    to   { transform: rotate(360deg); }
}

@keyframes kSheen {
    0%   { transform: translateX(-120%) skewX(-18deg); opacity: 0; }
    35%  { opacity: 0.35; }
    100% { transform: translateX(220%) skewX(-18deg); opacity: 0; }
}

/* ---------- Base y fondo ambiental ligero (sin bloquear scroll) ---------- */
html, body, .stApp {
    font-family: var(--k-font-body) !important;
    font-size: var(--k-fs-base);
    color: var(--k-text);
    background-color: var(--k-ink) !important;
    background-image:
        radial-gradient(ellipse 75% 45% at 18% 0%, rgba(99,102,241,0.09) 0%, transparent 62%),
        radial-gradient(ellipse 60% 40% at 85% 12%, rgba(37,99,235,0.06) 0%, transparent 65%) !important;
}
section.main .block-container,
div[data-testid="stMainBlockContainer"] {
    padding-top: 3.5rem;
    padding-bottom: 3rem;
    max-width: 1280px;
}

/* ---------- Escala tipográfica ---------- */
h1, h2, h3, h4 {
    font-family: var(--k-font-display) !important;
    color: var(--k-text);
}
h1 {
    font-size: var(--k-fs-xl) !important;
    font-weight: 800 !important;
    line-height: 1.15 !important;
    letter-spacing: -0.01em;
    padding-bottom: .25rem !important;
}
h2 {
    font-size: var(--k-fs-lg) !important;
    font-weight: 700 !important;
    line-height: 1.2 !important;
}
h3 {
    font-size: var(--k-fs-md) !important;
    font-weight: 700 !important;
    line-height: 1.25 !important;
}
.stMarkdown p {
    line-height: 1.6;
}

/* ---------- Sidebar: fondo profundo + borde superior índigo ---------- */
section[data-testid="stSidebar"] > div:first-child {
    background: rgba(8, 12, 22, 0.96) !important;
    backdrop-filter: blur(16px);
    border-right: 1px solid var(--k-line) !important;
    position: relative;
}
section[data-testid="stSidebar"] > div:first-child::before {
    content: '';
    position: absolute; top: 0; left: 0; right: 0; height: 1px;
    background: linear-gradient(90deg, transparent, var(--k-accent), transparent);
    opacity: 0.65;
    pointer-events: none;
}

/* ---------- Tarjetas Glassmorphism + glow de borde ---------- */
.k-card {
    background: rgba(26, 34, 53, 0.62) !important;
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    border: 1px solid rgba(148, 163, 184, 0.18) !important;
    border-radius: var(--k-radius-lg) !important;
    padding: 16px 18px;
    margin-bottom: 12px;
    position: relative;
    animation: kFadeInUp 280ms var(--k-ease) both;
    transition:
        transform 180ms var(--k-ease),
        border-color 180ms var(--k-ease),
        box-shadow 200ms var(--k-ease);
}
.k-card:hover {
    border-color: rgba(165, 180, 252, 0.38) !important;
    box-shadow: 0 10px 28px rgba(8, 12, 22, 0.48), 0 0 22px rgba(99, 102, 241, 0.12);
    transform: translateY(-2px);
}
.k-card--suave {
    background: rgba(22, 30, 46, 0.62) !important;
}
.k-card__titulo {
    font-family: var(--k-font-display);
    font-weight: 700;
    color: var(--k-text);
    font-size: var(--k-fs-md);
    margin-bottom: 6px;
}

/* ---------- Banner de paso ---------- */
.k-banner {
    display: flex;
    gap: 16px;
    align-items: center;
    background: linear-gradient(135deg, rgba(99,102,241,0.12) 0%, rgba(22,30,46,0.92) 65%, rgba(37,99,235,0.08) 100%);
    border: 1px solid rgba(165,180,252,0.22);
    border-left: 3px solid var(--k-accent);
    border-radius: var(--k-radius-lg);
    padding: 16px 20px;
    margin: 4px 0 14px 0;
    position: relative;
    overflow: hidden;
    box-shadow: 0 8px 28px rgba(8,12,22,0.38);
    animation: kFadeInUp 300ms var(--k-ease) both;
}
.k-banner::after {
    content: '';
    position: absolute; top: -40px; right: -40px;
    width: 160px; height: 160px;
    background: radial-gradient(circle, rgba(99,102,241,0.12) 0%, transparent 70%);
    pointer-events: none;
}
.k-banner__icono {
    width: 40px;
    height: 40px;
    border-radius: var(--k-radius);
    background: rgba(99, 102, 241, 0.14);
    border: 1px solid rgba(165, 180, 252, 0.28);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.k-banner__svg {
    width: 24px;
    height: 24px;
    animation: kSvgPulse 3.2s ease-in-out infinite;
    transform-origin: center;
}
.k-banner__svg-orbit {
    animation: kSvgOrbit 10s linear infinite;
    transform-origin: 12px 12px;
}
.k-banner__paso {
    font-size: var(--k-fs-xs);
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--k-accent-text);
    margin-bottom: 3px;
    display: flex;
    align-items: center;
    gap: 6px;
}
.k-banner__paso::before {
    content: '';
    display: inline-block;
    width: 16px; height: 1.5px;
    background: var(--k-accent-text);
    border-radius: var(--k-radius-pill);
}
.k-banner__titulo {
    font-family: var(--k-font-display);
    font-size: var(--k-fs-md);
    font-weight: 700;
    color: var(--k-text);
    margin-bottom: 5px;
}
.k-banner__fila {
    font-size: var(--k-fs-sm);
    color: var(--k-text-soft);
    line-height: 1.55;
}
.k-banner__fila b {
    color: var(--k-text);
    font-weight: 600;
}

/* ---------- Chips y pills (mínimo 11.5px AA) ---------- */
.k-chip {
    display: inline-block;
    padding: 3px 10px;
    margin: 2px 4px 2px 0;
    border-radius: var(--k-radius-pill);
    font-size: var(--k-fs-xs);
    font-weight: 600;
    border: 1px solid rgba(99,102,241,0.32);
    background: rgba(99,102,241,0.12);
    color: var(--k-accent-text);
}
.k-pill {
    display: inline-block;
    padding: 2px 10px;
    border-radius: var(--k-radius-pill);
    font-size: var(--k-fs-xs);
    font-weight: 700;
    letter-spacing: 0.02em;
}

/* ---------- Botones Streamlit: gradiente AA + elevación + compresión :active ---------- */
.stButton > button[kind="primary"],
.stButton > button[data-testid="baseButton-primary"],
.stButton > button[data-testid="stBaseButton-primary"] {
    background: var(--k-grad) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: var(--k-radius-sm) !important;
    font-family: var(--k-font-body) !important;
    font-size: var(--k-fs-base) !important;
    font-weight: 700 !important;
    box-shadow: var(--k-shadow-accent) !important;
    transition:
        transform var(--k-dur) var(--k-ease),
        box-shadow 200ms var(--k-ease),
        filter var(--k-dur) var(--k-ease) !important;
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="baseButton-primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {
    box-shadow: 0 8px 26px rgba(79,70,229,0.52) !important;
    transform: translateY(-2px) !important;
    filter: brightness(1.06);
}
.stButton > button[kind="primary"]:active,
.stButton > button[data-testid="baseButton-primary"]:active,
.stButton > button[data-testid="stBaseButton-primary"]:active {
    transform: translateY(0) scale(0.985) !important;
}
.stButton > button[kind="secondary"],
.stButton > button[data-testid="baseButton-secondary"],
.stButton > button[data-testid="stBaseButton-secondary"] {
    background: rgba(148,163,184,0.08) !important;
    color: var(--k-text-soft) !important;
    border: 1px solid var(--k-line) !important;
    border-radius: var(--k-radius-sm) !important;
    font-family: var(--k-font-body) !important;
    font-size: var(--k-fs-sm) !important;
    font-weight: 600 !important;
    cursor: pointer;
    transition:
        transform var(--k-dur) var(--k-ease),
        background var(--k-dur) var(--k-ease),
        border-color var(--k-dur) var(--k-ease),
        color var(--k-dur) var(--k-ease) !important;
}
.stButton > button[kind="secondary"]:hover,
.stButton > button[data-testid="baseButton-secondary"]:hover,
.stButton > button[data-testid="stBaseButton-secondary"]:hover {
    background: rgba(148,163,184,0.14) !important;
    border-color: rgba(165,180,252,0.45) !important;
    color: var(--k-text) !important;
    transform: translateY(-1px) !important;
}
.stButton > button[kind="secondary"]:active,
.stButton > button[data-testid="baseButton-secondary"]:active,
.stButton > button[data-testid="stBaseButton-secondary"]:active {
    transform: translateY(0) scale(0.985) !important;
}
.stButton > button:disabled {
    opacity: .5 !important;
    cursor: not-allowed !important;
    box-shadow: none !important;
    transform: none !important;
    filter: none !important;
}
.stButton > button:focus-visible,
[data-baseweb="tab"]:focus-visible,
details > summary:focus-visible,
[data-testid="stSelectbox"] [role="combobox"]:focus-visible,
[data-testid="stFileUploader"] button:focus-visible {
    outline: 2px solid var(--k-accent-text) !important;
    outline-offset: 2px !important;
}

/* ---------- Separadores y componentes ---------- */
hr {
    border-color: var(--k-line);
    margin: 0.75rem 0 !important;
}
div[data-testid="stMetric"] {
    background: var(--k-surface);
    border: 1px solid var(--k-line);
    border-radius: var(--k-radius);
    padding: 10px 12px;
    animation: kFadeInUp 360ms var(--k-ease) both;
}
/* Lo no clicable no brilla al hover */
div[data-testid="stMetric"]:hover {
    border-color: var(--k-line);
}
div[data-testid="stExpander"] {
    border: 1px solid var(--k-line) !important;
    border-radius: var(--k-radius) !important;
    animation: kFadeInUp 360ms var(--k-ease) both;
    transition: border-color var(--k-dur) var(--k-ease);
}
div[data-testid="stExpander"]:hover {
    border-color: rgba(99,102,241,0.28) !important;
}

/* ---------- Inputs ---------- */
.stTextArea > div > div > textarea,
.stTextInput > div > div > input {
    background: var(--k-ink) !important;
    border: 1.5px solid var(--k-line) !important;
    border-radius: var(--k-radius-sm) !important;
    color: var(--k-text) !important;
    font-family: var(--k-font-body) !important;
    font-size: var(--k-fs-base) !important;
    transition: border-color var(--k-dur) var(--k-ease), box-shadow var(--k-dur) var(--k-ease) !important;
}
.stTextArea > div > div > textarea:focus,
.stTextInput > div > div > input:focus {
    border-color: var(--k-accent) !important;
    box-shadow: 0 0 0 2px rgba(99,102,241,0.25) !important;
}

/* ---------- File uploader (evitar texto apretado en 3 columnas) ---------- */
.stFileUploader {
    border: 1.5px dashed rgba(99,102,241,0.28) !important;
    border-radius: var(--k-radius) !important;
    background: rgba(99,102,241,0.03) !important;
    transition: border-color var(--k-dur) var(--k-ease), background var(--k-dur) var(--k-ease);
}
.stFileUploader:hover {
    border-color: rgba(99,102,241,0.48) !important;
    background: rgba(99,102,241,0.06) !important;
}
[data-testid="stFileUploaderDropzone"] {
    flex-wrap: wrap !important;
    gap: 8px !important;
    padding: 10px 12px !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] {
    min-width: 0 !important;
    font-size: var(--k-fs-xs) !important;
}

/* ---------- Selectbox / radio ---------- */
.stSelectbox > div > div,
.stRadio > div {
    background: var(--k-surface) !important;
    border-radius: var(--k-radius-sm) !important;
    transition: border-color var(--k-dur) var(--k-ease);
}

/* ---------- Progress bar ---------- */
.stProgress > div > div > div {
    background: var(--k-grad) !important;
    border-radius: var(--k-radius-pill) !important;
    transition: width 320ms var(--k-ease);
}

/* ---------- Barra horizontal de pasos ---------- */
.k-nav {
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;
    padding: 9px 6px 8px; min-height: 76px; border-radius: var(--k-radius); text-align: center;
    border: 1px solid var(--k-line);
    background: rgba(17, 24, 39, 0.58);
    margin-bottom: 4px;
    transition:
        transform var(--k-dur) var(--k-ease),
        border-color var(--k-dur) var(--k-ease),
        box-shadow var(--k-dur) var(--k-ease);
}
.k-nav:hover {
    border-color: rgba(99, 102, 241, 0.38);
    box-shadow: 0 4px 18px rgba(99, 102, 241, 0.12);
    transform: translateY(-1px);
}
.k-nav__num {
    width: 26px; height: 26px; border-radius: var(--k-radius-sm);
    display: flex; align-items: center; justify-content: center;
    font-family: var(--k-font-display); font-weight: 700; font-size: var(--k-fs-sm);
    background: rgba(148, 163, 184, 0.10); color: var(--k-text-soft);
}
.k-nav--active {
    border-color: rgba(99, 102, 241, 0.55);
    background: rgba(99, 102, 241, 0.12);
    box-shadow: 0 0 20px rgba(99, 102, 241, 0.14);
}
.k-nav--active .k-nav__num {
    background: var(--k-grad); color: #FFFFFF;
}
.k-nav--done {
    border-color: rgba(34,197,94,0.35);
    background: rgba(34,197,94,0.07);
}
.k-nav--done .k-nav__num {
    background: rgba(34, 197, 94, 0.16); color: var(--k-ok);
}
.k-nav--pend {
    background: rgba(17,24,39,0.40);
    border-color: rgba(148,163,184,0.10);
}
.k-nav--pend:hover {
    border-color: rgba(148,163,184,0.10);
    box-shadow: none;
    transform: none;
}
.k-nav__label {
    font-size: var(--k-fs-xs); font-weight: 700; line-height: 1.2; color: var(--k-text);
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%;
    padding: 0 2px;
}
.k-nav__estado {
    font-size: var(--k-fs-xs); letter-spacing: 0.25px; text-transform: uppercase;
    color: var(--k-text-soft);
}
.k-nav--pend .k-nav__label,
.k-nav--pend .k-nav__estado,
.k-nav--pend .k-nav__num { color: var(--k-text-faint); }
.k-nav--active .k-nav__estado { color: var(--k-accent-text); }
.k-nav--done .k-nav__estado   { color: var(--k-ok); }

/* ---------- Stepper de la sidebar ---------- */
section[data-testid="stSidebar"] .k-step-label { color: var(--k-text-faint); font-size: var(--k-fs-sm); }
section[data-testid="stSidebar"] .k-step--active .k-step-label { color: var(--k-accent-text); }
section[data-testid="stSidebar"] .k-step--done .k-step-label { color: var(--k-ok); }
section[data-testid="stSidebar"] .k-step--done { opacity: 1; }
section[data-testid="stSidebar"] .k-step-dot--pend { color: var(--k-text-faint); border-color: var(--k-line-strong); }

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"] {
    border-bottom: 1px solid var(--k-line) !important;
    background: transparent !important;
}
.stTabs [data-baseweb="tab"] {
    font-family: var(--k-font-body) !important;
    font-size: var(--k-fs-sm) !important;
    font-weight: 600 !important;
    color: var(--k-text-soft) !important;
    border-radius: var(--k-radius-sm) var(--k-radius-sm) 0 0 !important;
    transition: color var(--k-dur) var(--k-ease), background var(--k-dur) var(--k-ease) !important;
}
.stTabs [data-baseweb="tab"]:hover {
    color: var(--k-text) !important;
    background: rgba(148,163,184,0.06) !important;
}
.stTabs [aria-selected="true"] {
    color: var(--k-text) !important;
    border-bottom: 2px solid var(--k-accent) !important;
}

/* ---------- Responsive ---------- */
@media (max-width: 900px) {
    section.main .block-container,
    div[data-testid="stMainBlockContainer"] { padding-left: 1rem; padding-right: 1rem; }
    h1 { font-size: 1.5rem !important; }
}
@media (max-width: 640px) {
    div[data-testid="stHorizontalBlock"]:has(.k-nav) {
        flex-wrap: nowrap !important; overflow-x: auto; gap: .5rem !important;
        padding-bottom: .4rem; scroll-snap-type: x proximity;
        -webkit-overflow-scrolling: touch;
    }
    div[data-testid="stHorizontalBlock"]:has(.k-nav) > div[data-testid="column"],
    div[data-testid="stHorizontalBlock"]:has(.k-nav) > div[data-testid="stColumn"] {
        flex: 0 0 96px !important; min-width: 96px !important; width: 96px !important;
        scroll-snap-align: start;
    }
    .stButton > button { min-height: 44px; }
}

/* ---------- Accesibilidad: respetar prefers-reduced-motion ---------- */
@media (prefers-reduced-motion: reduce) {
    .k-banner, .k-card, div[data-testid="stMetric"], div[data-testid="stExpander"],
    .k-banner__svg, .k-banner__svg-orbit {
        animation: none !important;
    }
    .stButton > button, .k-card, .k-banner, .k-nav, .k-step, .k-step-dot {
        transition: none !important;
    }
    .stButton > button:hover, .stButton > button:active, .k-nav:hover, .k-card:hover {
        transform: none !important;
    }
}
</style>
"""


# ---------------------------------------------------------------------------
# Inyección del CSS maestro (una vez por run)
# ---------------------------------------------------------------------------


def inyectar_tema() -> None:
    """Inyecta el CSS global del estudio en cada run de Streamlit.

    Streamlit elimina en cada rerun los ``st.markdown`` que no se vuelven a
    emitir, por lo que no debe cachearse en ``st.session_state``.
    """

    st.markdown(_CSS_GLOBAL, unsafe_allow_html=True)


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

        "info": (f"{ACENTO}1A", f"{ACENTO}55", "var(--k-accent-text, #A5B4FC)"),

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


def md_html(bloque: str) -> str:
    """Dedenta y compacta un bloque HTML para ``st.markdown``.

    Markdown trata 4+ espacios como bloque de código: un f-string HTML
    indentado se renderizaría como texto crudo. Este helper quita la
    indentación común, elimina líneas en blanco internas (que cortan
    el bloque HTML en CommonMark) y recorta extremos.
    """
    txt = textwrap.dedent(bloque)
    txt = re.sub(r"\n[ \t]*\n+", "\n", txt)
    return txt.strip()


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

    svg_animado = (
        '<svg class="k-banner__svg" width="24" height="24" viewBox="0 0 24 24" fill="none" '
        'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        '<circle class="k-banner__svg-orbit" cx="12" cy="12" r="9" '
        'stroke="#A5B4FC" stroke-width="1.5" stroke-dasharray="14 6" stroke-linecap="round"/>'
        '<path d="M12 6.5L13.6 10.4L17.5 12L13.6 13.6L12 17.5L10.4 13.6L6.5 12L10.4 10.4L12 6.5Z" '
        'fill="#A5B4FC" fill-opacity="0.9"/>'
        '</svg>'
    )

    st.markdown(

        md_html(

            f"""

        <div class="k-banner">

            <div class="k-banner__icono" title="{html.escape(icono)}">{svg_animado}</div>

            <div style="flex:1;">

                <div class="k-banner__paso">{paso_txt}</div>

                <div class="k-banner__titulo">{titulo_txt}</div>

                <div class="k-banner__fila"><b>Aquí eliges:</b> {haces_txt}</div>

                <div class="k-banner__fila"><b>Obtienes:</b> {obtienes_txt}</div>

            </div>

        </div>

        """

        ),

        unsafe_allow_html=True,

    )


def render_hero_inicio() -> None:
    """Renderiza un Hero Section aislado en iframe (fondo animado + partículas + glow)."""

    hero_html = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@700;800&family=Space+Grotesk:wght@400;500;600&display=swap" rel="stylesheet" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%; height: 100%; overflow: hidden;
    background: transparent;
    font-family: 'Space Grotesk', system-ui, sans-serif;
    color: #E2E8F0;
  }
  .hero {
    position: relative;
    width: 100%; height: 152px;
    border-radius: 14px;
    border: 1px solid rgba(165, 180, 252, 0.22);
    background: linear-gradient(125deg, #0C1120 0%, #141D33 48%, #0E1528 100%);
    overflow: hidden;
    display: flex;
    flex-direction: column;
    justify-content: center;
    padding: 20px 26px;
  }
  .hero__mesh {
    position: absolute; inset: -40%;
    background:
      radial-gradient(circle at 22% 30%, rgba(99, 102, 241, 0.24), transparent 46%),
      radial-gradient(circle at 78% 70%, rgba(37, 99, 235, 0.20), transparent 48%);
    animation: meshShift 14s ease-in-out infinite alternate;
    pointer-events: none;
  }
  .hero__glow {
    position: absolute; inset: 0;
    background: radial-gradient(320px circle at var(--mx, 50%) var(--my, 50%), rgba(165, 180, 252, 0.16), transparent 65%);
    pointer-events: none;
    transition: opacity 200ms ease;
  }
  canvas#hero-particles {
    position: absolute; inset: 0; width: 100%; height: 100%;
    pointer-events: none;
  }
  .hero__content {
    position: relative; z-index: 2; max-width: 760px;
  }
  .hero__eyebrow {
    display: inline-flex; align-items: center; gap: 8px;
    font-size: 11.5px; font-weight: 600; letter-spacing: 0.08em;
    text-transform: uppercase; color: #A5B4FC; margin-bottom: 8px;
  }
  .hero__dot {
    width: 7px; height: 7px; border-radius: 999px;
    background: #4ADE80; box-shadow: 0 0 10px rgba(74, 222, 128, 0.75);
  }
  .hero__title {
    font-family: 'Archivo', system-ui, sans-serif;
    font-size: clamp(22px, 3vw, 30px);
    font-weight: 800; line-height: 1.12;
    letter-spacing: -0.015em; color: #F8FAFC;
    margin-bottom: 8px;
  }
  .hero__sub {
    font-size: 14.5px; line-height: 1.5; color: #A3B1C6;
  }
  @keyframes meshShift {
    0%   { transform: translate3d(-2%, -2%, 0) scale(1); }
    100% { transform: translate3d(2%, 2%, 0) scale(1.06); }
  }
  @media (prefers-reduced-motion: reduce) {
    .hero__mesh { animation: none; }
    .hero__glow { display: none; }
  }
</style>
</head>
<body>
  <section class="hero" id="hero">
    <div class="hero__mesh" aria-hidden="true"></div>
    <div class="hero__glow" id="glow" aria-hidden="true"></div>
    <canvas id="hero-particles" aria-hidden="true"></canvas>
    <div class="hero__content">
      <div class="hero__eyebrow"><span class="hero__dot" aria-hidden="true"></span> Estudio de Producción Vertical · 9:16</div>
      <h1 class="hero__title">De una idea a tu próximo TikTok viral, escena por escena</h1>
      <p class="hero__sub">Elige tu punto de partida abajo. La IA mantiene coherencia visual, personajes y ritmo listos para producir.</p>
    </div>
  </section>
<script>
(function() {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const hero = document.getElementById('hero');
  if (!reduced && hero) {
    hero.addEventListener('pointermove', function(e) {
      const r = hero.getBoundingClientRect();
      hero.style.setProperty('--mx', (e.clientX - r.left) + 'px');
      hero.style.setProperty('--my', (e.clientY - r.top) + 'px');
    });
  }
  const canvas = document.getElementById('hero-particles');
  if (!canvas || reduced) return;
  const ctx = canvas.getContext('2d');
  let w = 0, h = 0, raf = 0;
  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = canvas.clientWidth; h = canvas.clientHeight;
    canvas.width = w * dpr; canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  resize();
  window.addEventListener('resize', resize);
  const pts = Array.from({ length: 24 }, function() {
    return {
      x: Math.random() * (w || 800),
      y: Math.random() * (h || 186),
      vx: (Math.random() - 0.5) * 0.35,
      vy: (Math.random() - 0.5) * 0.25,
      r: 1 + Math.random() * 1.6,
      a: 0.25 + Math.random() * 0.45
    };
  });
  function tick() {
    ctx.clearRect(0, 0, w, h);
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i];
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0) p.x = w; if (p.x > w) p.x = 0;
      if (p.y < 0) p.y = h; if (p.y > h) p.y = 0;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(165, 180, 252, ' + p.a + ')';
      ctx.fill();
    }
    raf = requestAnimationFrame(tick);
  }
  tick();
  window.addEventListener('unload', function() { cancelAnimationFrame(raf); });
})();
</script>
</body>
</html>"""
    components.html(hero_html, height=160, scrolling=False)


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

        numero=int(cfg["numero"]) + 1,

        titulo=str(cfg["titulo"]),

        que_haces=str(cfg["que_haces"]),

        que_obtienes=str(cfg["que_obtienes"]),

        icono=str(cfg["icono"]),

        total=len(BANNERS_PASOS),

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
        "sugerencias_ideas",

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

        if k.startswith(("upload_cache_", "p3_", "p4_", "p4sel_", "p5_", "p5sel_", "p6_", "p6sel_", "p7_", "p8_", "prompt_plano_", "estado_plano_")):

            st.session_state.pop(k, None)
