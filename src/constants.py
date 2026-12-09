"""
src/constants.py
Constantes compartidas entre app_v2.py, db.py, pipeline_utils.py e historia.py.
Extraído de app_v2.py para evitar duplicación.
"""
from __future__ import annotations

VIDEO_EXTENSIONS = ["mp4", "mov", "webm"]
IMAGE_EXTENSIONS = ["png", "jpg", "jpeg", "webp"]

ESTILOS_NARRATIVOS = (
    "TUTORIAL",
    "HISTORIA",
    "LISTA",
    "REACCION",
    "DRAMA",
    "EDUCATIVO",
    "COMEDIA",
)

PLAN_OPCIONES = {
    "B1": "B1 (rápido)",
    "A": "A (máxima calidad)",
}

DURACION_MIN_S = 45
DURACION_MAX_S = 120
DURACION_DEFAULT_S = 72

OLLAMA_MODEL_MAIN = "qwen3:4b"
OLLAMA_TIMEOUT_S = 120
OLLAMA_KEEPALIVE_S = 300
OLLAMA_MAX_RETRIES = 2

FFMPEG_BIN = "ffmpeg"
FFPROBE_BIN = "ffprobe"

MAX_FRAMES_GEMINI = 60

HOOK_CATEGORIAS_VALIDAS = (
    "pregunta_retorica",
    "dato_sorprendente",
    "conflicto",
    "promesa",
    "demostracion",
)

ROLES_VALIDOS = ("protagonista", "antagonista", "secundario", "narrador")

# Modos de creación de contenido
MODOS_INFO: dict[str, dict[str, str]] = {
    "nueva_historia": {
        "titulo": "Nueva historia",
        "icono": "✍️",
        "descripcion": "Crea un guion original desde cero a partir de tu idea.",
        "requiere": "Solo texto o idea (video opcional)",
    },
    "remake": {
        "titulo": "Remake",
        "icono": "🎬",
        "descripcion": "Recrea un video existente reinterpretado en otro estilo visual.",
        "requiere": "Video de referencia obligatorio",
    },
    "segunda_parte": {
        "titulo": "Segunda parte",
        "icono": "▶️",
        "descripcion": "Continúa la historia y los personajes de un video anterior.",
        "requiere": "Video de referencia obligatorio",
    },
}

from typing import Any

PASOS_FLUJO: list[dict[str, Any]] = [
    {"id": "inicio",         "numero": 0, "nombre": "Inicio",          "corto": "0. Inicio",    "implementado": True},
    {"id": "estilo",         "numero": 1, "nombre": "Estilo",          "corto": "1. Estilo",    "implementado": True},
    {"id": "historia",       "numero": 2, "nombre": "Historia",        "corto": "2. Historia",  "implementado": True},
    {"id": "desglose",       "numero": 3, "nombre": "Desglose",        "corto": "3. Desglose",  "implementado": True},
    {"id": "personajes",     "numero": 4, "nombre": "Personajes",      "corto": "4. Personajes","implementado": True},
    {"id": "escenarios",     "numero": 5, "nombre": "Escenarios",      "corto": "5. Escenarios","implementado": True},
    {"id": "animacion",      "numero": 6, "nombre": "Animación",       "corto": "6. Animación", "implementado": True},
    {"id": "titulo_portada", "numero": 7, "nombre": "Título / Portada","corto": "7. Portada",   "implementado": True},
    {"id": "publicacion",    "numero": 8, "nombre": "Publicación",     "corto": "8. Publicar",  "implementado": True},
]

PASOS_IDS = [p["id"] for p in PASOS_FLUJO]

# ---------------------------------------------------------------------------
# Rutas base del proyecto (resueltas desde src/)
# ---------------------------------------------------------------------------
import os as _os
from pathlib import Path as _Path

_SRC_DIR = _Path(__file__).resolve().parent
ROOT_DIR = _SRC_DIR.parent
DATA_DIR = ROOT_DIR / "data"

INPUT_VIDEOS_DIR = _Path(_os.environ.get("TIKTOK_INPUT_VIDEOS_DIR", str(DATA_DIR / "input_videos")))
SESSIONS_DIR = _Path(_os.environ.get("TIKTOK_SESSIONS_DIR", str(DATA_DIR / "sessions")))
CUSTOM_STYLES_DIR = SESSIONS_DIR / "custom_styles"
ESTILOS_CATALOGO_PATH = DATA_DIR / "estilos_catalogo.json"
ESTILOS_PREVIEW_DIRS = (
    DATA_DIR / "estilos_previews",
    DATA_DIR / "estilos",
    ROOT_DIR / "assets" / "estilos",
)
PREPROCESSED_DIR = _Path(_os.environ.get("TIKTOK_PREPROCESSED_DIR", str(DATA_DIR / "preprocessed")))
DB_PATH = _Path(_os.environ.get("TIKTOK_DB_PATH", str(DATA_DIR / "db" / "viral.db")))


# ---------------------------------------------------------------------------
# Resolución de rutas EN TIEMPO DE LLAMADA (para respetar TIKTOK_* del entorno)
# ---------------------------------------------------------------------------
def get_sessions_dir() -> _Path:
    return _Path(_os.environ.get("TIKTOK_SESSIONS_DIR", str(DATA_DIR / "sessions")))


def get_db_path() -> _Path:
    return _Path(_os.environ.get("TIKTOK_DB_PATH", str(DATA_DIR / "db" / "viral.db")))


def get_input_videos_dir() -> _Path:
    return _Path(_os.environ.get("TIKTOK_INPUT_VIDEOS_DIR", str(DATA_DIR / "input_videos")))


def get_preprocessed_dir() -> _Path:
    return _Path(_os.environ.get("TIKTOK_PREPROCESSED_DIR", str(DATA_DIR / "preprocessed")))


def get_checkpoints_dir() -> _Path:
    return _Path(_os.environ.get("TIKTOK_CHECKPOINTS_DIR", str(DATA_DIR / "checkpoints")))

CHECKPOINTS_DIR = _Path(_os.environ.get("TIKTOK_CHECKPOINTS_DIR", str(DATA_DIR / "checkpoints")))
MAIN_SCRIPT = ROOT_DIR / "src" / "main.py"

# ---------------------------------------------------------------------------
# Paletas y iconos de estilos visuales
# ---------------------------------------------------------------------------
_CATEGORIA_PALETAS: dict[str, tuple[str, str, str]] = {
    "Realistas":                             ("#1E293B", "#3B82F6", "🎬"),
    "Humanos animados":                      ("#312E81", "#EC4899", "🎭"),
    "Caricatura 3D con cabeza de objeto":    ("#7C2D12", "#F59E0B", "🎪"),
    "Caricatura Pixar con cabeza de objeto": ("#7C2D12", "#F59E0B", "🎪"),  # alias v1
    "Fantástico":                            ("#064E3B", "#10B981", "✨"),
    "2D y artesanales":                      ("#1E1B4B", "#A78BFA", "🖌️"),
    "Personalizado":                         ("#374151", "#8B5CF6", "🎨"),
}

_ESTILO_ICONOS: dict[str, str] = {
    "original":          "🎬",
    "pelicula_realista": "🎥",
    "hiperrealista":     "📸",
    "humano_pixar":      "🎭",
    "cartoon_exagerado": "🎪",
    "cuento_de_hadas":   "🧚",
    "encanto":           "🌺",
    "fruta_disney":      "🍎",
    "fruta_humana":      "🍊",
    "animales_marinos":  "🐠",
    "piedra_preciosa":   "💎",
    "glamour":           "✨",
    "bubble_tea":        "🧋",
    "cafe_gourmet":      "☕",
    "monstruos_tiernos": "👾",
    "bebes_dragon":      "🐉",
    "elementales":       "🌊",
    "robots_vintage":          "🤖",
    "humano_inspirado_fruta":  "🍋",
    "anime_dramatico":         "⚡",
    "cartoon_2d_moderno":      "🎯",
    "comic_novela_grafica":    "💥",
    "stop_motion_plastilina":  "🧸",
    "estilo_propio":           "🎨",
}

# ---------------------------------------------------------------------------
# Prompt de extracción Gemini (usado en pipeline_utils y app_v2)
# ---------------------------------------------------------------------------
GEMINI_EXTRACTION_PROMPT = """Analiza este video como director de fotografía + script supervisor + sociólogo de redes.
Devuelve ÚNICAMENTE un JSON válido con esta estructura exacta (sin explicaciones):

{
    "idioma": "código de idioma (ej: es-419)",
    "duracion_s": número entero,
    "total_planos": número entero,
    "tesis_central": "la idea central en una oración",
    "hook_texto": "primeras 1-2 oraciones exactas del audio",
    "hook_categoria": "uno de: pregunta_retorica, dato_sorprendente, conflicto, promesa, demostracion",
    "cta_texto": "llamado a la acción final o 'ninguno'",
    "personajes": [
        {
            "id": "P1",
            "nombre": "nombre o apodo del personaje",
            "rol": "protagonista | antagonista | secundario | narrador",
            "descripcion_visual": "descripción física detallada: tipo de personaje, cabeza, cuerpo, piel, cabello, ojos, rasgos faciales, expresión, postura",
            "vestuario": "ropa, accesorios, colores"
        }
    ],
    "audio_timeline": [
        {
            "timestamp": "MM:SS",
            "hablante": "id del personaje o 'narrador' o 'sfx' o 'musica'",
            "emocion": "emoción o tono",
            "dialogo": "texto exacto dicho"
        }
    ],
    "planos": [
        {
            "id": número,
            "inicio": "MM:SS",
            "fin": "MM:SS",
            "accion": "qué ocurre en este plano",
            "encuadre": "tipo de plano (ej: plano entero, plano medio, primer plano)",
            "angulo": "ángulo de cámara (ej: frontal, picado, contrapicado)",
            "movimiento": "movimiento de cámara (ej: fija, zoom in, travelling)",
            "escenario": "lugar, ambiente, elementos de fondo",
            "iluminacion": "tipo de luz, color, momento del día"
        }
    ]
}"""
