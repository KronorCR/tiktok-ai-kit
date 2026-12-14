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

_CSS_GLOBAL: str = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');

/* ---------- Base ---------- */
html, body, .stApp {{
    font-family: 'Space Grotesk', system-ui, sans-serif !important;
    background: {FONDO} !important;
}}
section.main .block-container {{
    padding-top: 1.4rem;
    max-width: 1280px;
}}
h1, h2, h3, h4 {{
    font-family: 'Archivo', system-ui, sans-serif !important;
}}

/* ---------- Sidebar A+B: fondo negro profundo + glow top ---------- */
section[data-testid="stSidebar"] > div:first-child {{
    background: rgba(10, 14, 26, 0.96) !important;
    backdrop-filter: blur(16px);
    border-right: 1px solid {BORDE} !important;
    position: relative;
}}
section[data-testid="stSidebar"] > div:first-child::before {{
    content: '';
    position: absolute; top: 0; left: 0; right: 0; height: 1px;
    background: linear-gradient(90deg, transparent, {ACENTO}, transparent);
    opacity: 0.6;
    pointer-events: none;
}}

/* ---------- Tarjetas AB: sólidas con hover glow ---------- */
.k-card {{
    background: {FONDO_TARJETA};
    border: 1px solid {BORDE};
    border-radius: 14px;
    padding: 16px 18px;
    margin-bottom: 12px;
    transition: border-color 160ms ease, box-shadow 160ms ease;
}}
.k-card:hover {{
    border-color: rgba(99,102,241,0.25);
    box-shadow: 0 0 22px rgba(99,102,241,0.07);
}}
.k-card--suave {{
    background: {FONDO_TARJETA_SUAVE};
}}
.k-card__titulo {{
    font-family: 'Archivo', sans-serif;
    font-weight: 700;
    color: {TEXTO};
    font-size: 15px;
    margin-bottom: 6px;
}}

/* ---------- Banner de paso AB ---------- */
.k-banner {{
    display: flex;
    gap: 14px;
    align-items: flex-start;
    background: linear-gradient(135deg, rgba(99,102,241,0.08) 0%, {FONDO_TARJETA_SUAVE} 100%);
    border: 1px solid {BORDE};
    border-left: 3px solid {ACENTO};
    border-radius: 14px;
    padding: 14px 18px;
    margin: 4px 0 16px 0;
    position: relative;
    overflow: hidden;
}}
.k-banner::after {{
    content: '';
    position: absolute; top: -40px; right: -40px;
    width: 160px; height: 160px;
    background: radial-gradient(circle, rgba(99,102,241,0.12) 0%, transparent 70%);
    pointer-events: none;
}}
.k-banner__icono {{
    font-size: 26px;
    line-height: 1.2;
}}
.k-banner__paso {{
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: {ACENTO};
    margin-bottom: 3px;
    display: flex;
    align-items: center;
    gap: 6px;
}}
.k-banner__paso::before {{
    content: '';
    display: inline-block;
    width: 16px; height: 1.5px;
    background: {ACENTO};
    border-radius: 999px;
}}
.k-banner__titulo {{
    font-family: 'Archivo', sans-serif;
    font-size: 17px;
    font-weight: 800;
    color: {TEXTO};
    margin-bottom: 5px;
}}
.k-banner__fila {{
    font-size: 12.5px;
    color: {TEXTO_SUAVE};
    line-height: 1.5;
}}
.k-banner__fila b {{
    color: {TEXTO};
    font-weight: 600;
}}

/* ---------- Chips y pills ---------- */
.k-chip {{
    display: inline-block;
    padding: 3px 10px;
    margin: 2px 4px 2px 0;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    border: 1px solid rgba(99,102,241,0.3);
    background: rgba(99,102,241,0.1);
    color: #A5B4FC;
}}
.k-pill {{
    display: inline-block;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.02em;
}}

/* ---------- Botones Streamlit AB: gradiente + hover animado ---------- */
.stButton > button[kind="primary"],
.stButton > button[data-testid="baseButton-primary"] {{
    background: linear-gradient(135deg, #3B82F6, {ACENTO}) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 9px !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 700 !important;
    box-shadow: 0 4px 16px rgba(99,102,241,0.3) !important;
    transition: all 160ms cubic-bezier(.4,0,.2,1) !important;
}}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="baseButton-primary"]:hover {{
    box-shadow: 0 4px 24px rgba(99,102,241,0.5) !important;
    transform: translateY(-1px) !important;
}}
.stButton > button[kind="primary"]:active,
.stButton > button[data-testid="baseButton-primary"]:active {{
    transform: translateY(0) !important;
}}
.stButton > button[kind="primary"]:focus-visible,
.stButton > button[data-testid="baseButton-primary"]:focus-visible {{
    outline: 2px solid {ACENTO} !important;
    outline-offset: 2px !important;
}}
.stButton > button[kind="secondary"],
.stButton > button[data-testid="baseButton-secondary"] {{
    background: rgba(148,163,184,0.08) !important;
    color: {TEXTO_SUAVE} !important;
    border: 1px solid {BORDE} !important;
    border-radius: 9px !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 600 !important;
    transition: all 160ms ease !important;
}}
.stButton > button[kind="secondary"]:hover,
.stButton > button[data-testid="baseButton-secondary"]:hover {{
    background: rgba(148,163,184,0.14) !important;
    color: {TEXTO} !important;
}}

/* ---------- Separadores y componentes ---------- */
hr {{
    border-color: {BORDE};
}}
div[data-testid="stMetric"] {{
    background: {FONDO_TARJETA};
    border: 1px solid {BORDE};
    border-radius: 10px;
    padding: 10px 12px;
    transition: border-color 160ms ease;
}}
div[data-testid="stMetric"]:hover {{
    border-color: rgba(99,102,241,0.25);
}}
div[data-testid="stExpander"] {{
    border: 1px solid {BORDE} !important;
    border-radius: 12px !important;
    transition: border-color 160ms ease;
}}
div[data-testid="stExpander"]:hover {{
    border-color: rgba(99,102,241,0.2) !important;
}}

/* ---------- Inputs ---------- */
.stTextArea > div > div > textarea,
.stTextInput > div > div > input {{
    background: {FONDO} !important;
    border: 1.5px solid {BORDE} !important;
    border-radius: 9px !important;
    color: {TEXTO} !important;
    font-family: 'Space Grotesk', sans-serif !important;
    transition: border-color 160ms ease !important;
}}
.stTextArea > div > div > textarea:focus,
.stTextInput > div > div > input:focus {{
    border-color: {ACENTO} !important;
    box-shadow: 0 0 0 2px rgba(99,102,241,0.2) !important;
}}

/* ---------- File uploader ---------- */
.stFileUploader {{
    border: 1.5px dashed rgba(99,102,241,0.25) !important;
    border-radius: 12px !important;
    background: rgba(99,102,241,0.03) !important;
    transition: border-color 160ms ease;
}}
.stFileUploader:hover {{
    border-color: rgba(99,102,241,0.4) !important;
}}

/* ---------- Selectbox / radio ---------- */
.stSelectbox > div > div,
.stRadio > div {{
    background: {FONDO_TARJETA} !important;
    border-radius: 9px !important;
}}

/* ---------- Progress bar ---------- */
.stProgress > div > div > div {{
    background: linear-gradient(90deg, #3B82F6, {ACENTO}, #A78BFA) !important;
    border-radius: 999px !important;
}}

/* ---------- Barra horizontal de pasos AB ---------- */
.k-nav {{
    display: flex; flex-direction: column; align-items: center; gap: 4px;
    padding: 9px 4px 7px; border-radius: 12px; text-align: center;
    border: 1px solid rgba(148, 163, 184, 0.14);
    background: rgba(17, 24, 39, 0.55);
    transition: border-color 160ms ease, box-shadow 160ms ease;
}}
.k-nav:hover {{
    border-color: rgba(99, 102, 241, 0.35);
    box-shadow: 0 0 18px rgba(99, 102, 241, 0.10);
}}
.k-nav__num {{
    width: 26px; height: 26px; border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    font-family: 'Archivo', sans-serif; font-weight: 700; font-size: 13px;
    background: rgba(148, 163, 184, 0.10); color: {TEXTO_SUAVE};
}}
.k-nav--active {{
    border-color: rgba(99, 102, 241, 0.55);
    background: rgba(99, 102, 241, 0.10);
    box-shadow: 0 0 20px rgba(99, 102, 241, 0.12);
}}
.k-nav--active .k-nav__num {{
    background: linear-gradient(135deg, #3B82F6, #8B5CF6); color: #FFFFFF;
}}
.k-nav--done .k-nav__num {{ background: rgba(34, 197, 94, 0.16); color: {EXITO}; }}
.k-nav__label {{
    font-size: 11px; font-weight: 700; color: {TEXTO};
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%;
}}
.k-nav--pend .k-nav__label {{ color: rgba(148, 163, 184, 0.55); }}
.k-nav__estado {{
    font-size: 9.5px; letter-spacing: 0.3px; text-transform: uppercase;
    color: rgba(148, 163, 184, 0.55);
}}
.k-nav--active .k-nav__estado {{ color: {ACENTO}; }}
.k-nav--done .k-nav__estado {{ color: {EXITO}; }}

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"] {{
    border-bottom: 1px solid {BORDE} !important;
    background: transparent !important;
}}
.stTabs [data-baseweb="tab"] {{
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 600 !important;
    color: {TEXTO_SUAVE} !important;
    border-radius: 8px 8px 0 0 !important;
    transition: color 160ms ease !important;
}}
.stTabs [aria-selected="true"] {{
    color: {TEXTO} !important;
    border-bottom: 2px solid {ACENTO} !important;
}}

/* ---------- Reduced-motion: quitar transforms ---------- */
@media (prefers-reduced-motion: reduce) {{
    .stButton > button, .k-card, .k-banner {{ transition: none !important; }}
    .stButton > button:hover {{ transform: none !important; }}
}}
</style>
"""


# ---------------------------------------------------------------------------
# PARCHE UI V2 (auditoría 2026-12-14): contraste AA, jerarquía, responsive.
# Va DESPUÉS de _CSS_GLOBAL para ganar la cascada. No es f-string: las llaves
# son CSS normal.
# ---------------------------------------------------------------------------
_CSS_PARCHE_V2: str = """
<style>
:root {
    --k-text-soft:   #A3B1C6;   /* 7.3:1 sobre tarjeta */
    --k-text-faint:  #8B9AB3;   /* 5.6:1 sobre tarjeta (antes #64748B = 4.0:1) */
    --k-accent-text: #A5B4FC;   /* texto de acento legible (8:1) */
    --k-ok:          #4ADE80;
    --k-grad:        linear-gradient(135deg, #2563EB, #4F46E5); /* blanco encima: 5.2:1 / 6.3:1 */
}

/* Aire superior: la cabecera fija de Streamlit (~3.75rem) se comía el título */
section.main .block-container,
div[data-testid="stMainBlockContainer"] {
    padding-top: 3.5rem;
    padding-bottom: 4rem;
}

/* Escala tipográfica (st.title por defecto es 2.75rem y rompe la jerarquía) */
h1 { font-size: 1.85rem !important; line-height: 1.15 !important; letter-spacing: -0.01em; padding-bottom: .25rem !important; }
h2 { font-size: 1.40rem !important; line-height: 1.2 !important; }
h3 { font-size: 1.10rem !important; line-height: 1.25 !important; }

/* Botón primario: gradiente con contraste AA */
.stButton > button[kind="primary"],
.stButton > button[data-testid="baseButton-primary"],
.stButton > button[data-testid="stBaseButton-primary"] {
    background: var(--k-grad) !important;
    box-shadow: 0 4px 16px rgba(79,70,229,0.35) !important;
}
/* Secundario: que se note que es clicable */
.stButton > button[kind="secondary"],
.stButton > button[data-testid="baseButton-secondary"],
.stButton > button[data-testid="stBaseButton-secondary"] {
    cursor: pointer;
}
.stButton > button[kind="secondary"]:hover,
.stButton > button[data-testid="baseButton-secondary"]:hover,
.stButton > button[data-testid="stBaseButton-secondary"]:hover {
    border-color: rgba(165,180,252,0.45) !important;
}
/* Deshabilitado: nunca debe parecer la acción principal */
.stButton > button:disabled {
    opacity: .5 !important; cursor: not-allowed !important;
    box-shadow: none !important; transform: none !important;
}
/* Foco visible para teclado */
.stButton > button:focus-visible,
[data-baseweb="tab"]:focus-visible,
details > summary:focus-visible {
    outline: 2px solid var(--k-accent-text) !important; outline-offset: 2px !important;
}

/* Lo que no es clicable no debe brillar al pasar el mouse */
div[data-testid="stMetric"]:hover { border-color: rgba(148,163,184,0.12); }

/* Banner de paso */
.k-banner__paso { color: var(--k-accent-text); font-size: 12px; }
.k-banner__paso::before { background: var(--k-accent-text); }
.k-banner__fila { font-size: 13.5px; }

/* Barra horizontal de pasos (ahora por clases, no por estilos en línea) */
.k-nav { margin-bottom: 4px; }
.k-nav__label  { font-size: 12px; }
.k-nav__estado { font-size: 10.5px; color: var(--k-text-soft); }
.k-nav--done   { border-color: rgba(34,197,94,0.35); background: rgba(34,197,94,0.07); }
.k-nav--pend   { background: rgba(17,24,39,0.40); border-color: rgba(148,163,184,0.10); }
.k-nav--pend:hover { border-color: rgba(148,163,184,0.10); box-shadow: none; }
.k-nav--pend .k-nav__label, .k-nav--pend .k-nav__estado, .k-nav--pend .k-nav__num { color: var(--k-text-faint); }
.k-nav--active .k-nav__estado { color: var(--k-accent-text); }
.k-nav--done   .k-nav__estado { color: var(--k-ok); }

/* Stepper de la sidebar: más específico porque su CSS se inyecta después */
section[data-testid="stSidebar"] .k-step-label { color: var(--k-text-faint); font-size: 13px; }
section[data-testid="stSidebar"] .k-step--active .k-step-label { color: var(--k-accent-text); }
section[data-testid="stSidebar"] .k-step--done .k-step-label { color: var(--k-ok); }
section[data-testid="stSidebar"] .k-step--done { opacity: 1; }
section[data-testid="stSidebar"] .k-step-dot--pend { color: var(--k-text-faint); border-color: rgba(148,163,184,0.25); }

/* ---------- Responsive ---------- */
@media (max-width: 900px) {
    section.main .block-container,
    div[data-testid="stMainBlockContainer"] { padding-left: 1rem; padding-right: 1rem; }
    h1 { font-size: 1.5rem !important; }
}
@media (max-width: 640px) {
    /* 9 tarjetas+botones apiladas = pantallas de scroll antes del contenido.
       Se convierten en una tira con scroll horizontal. */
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
    .stButton > button { min-height: 44px; }   /* objetivo táctil mínimo */
}
</style>
"""

# ---------------------------------------------------------------------------
# Inyección del CSS maestro (una vez por run)
# ---------------------------------------------------------------------------


def inyectar_tema() -> None:
    """Inyecta el CSS global del estudio (idempotente por run de Streamlit)."""

    if st.session_state.get("_tema_inyectado"):

        return

    st.markdown(_CSS_GLOBAL + _CSS_PARCHE_V2, unsafe_allow_html=True)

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

    st.markdown(

        md_html(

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

        """

        ),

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

        if k.startswith(("upload_cache_", "p3_", "p4_", "p5_", "p6_", "p7_", "p8_", "prompt_plano_", "estado_plano_")):

            st.session_state.pop(k, None)
