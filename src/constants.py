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

DURACION_MIN_S = 20  # Alineado con calcular_sugerencia_duracion (permite <10K -> 40s)
DURACION_MAX_S = 120
DURACION_DEFAULT_S = 72

OLLAMA_MODEL_MAIN = "qwen3:4b"
OLLAMA_TIMEOUT_S = 120
OLLAMA_KEEPALIVE_S = 300
OLLAMA_MAX_RETRIES = 2

FFMPEG_BIN = r"C:\Users\USUARIO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"
FFPROBE_BIN = r"C:\Users\USUARIO\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffprobe.exe"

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
GEMINI_EXTRACTION_PROMPT = """Analiza este video como director de fotografía, director de arte, script supervisor y analista de contenido para redes.

REGLAS
- Devuelve ÚNICAMENTE un JSON válido: sin markdown, sin texto antes ni después, sin comentarios.
- Valores en español; las claves, exactamente como aparecen abajo.
- Describe solo lo que se ve y se oye. Si algo no se distingue, escribe "no visible" o "[inaudible]". No inventes.
- Sé concreto: no uses adjetivos vagos ("elegante", "moderno", "bonito") sin decir qué los produce (colores, materiales, formas, texturas).
- IDs consistentes: P1, P2... (personajes), E1, E2... (escenarios), L1, L2... (looks). Mismo personaje con otra ropa = mismo P, distinto look.
- Tiempos en formato MM:SS.d (un decimal). "total_planos" debe ser igual al número de objetos en "planos".
- Un plano nuevo = cambio real de encuadre, ángulo, escenario o sujeto principal.
- Cada "dialogo" debe ser el texto exacto, con su hablante.
- NUNCA abrevies con "...", "// resto igual" ni omitas planos finales; si el video es largo, usa frases densas y concretas (1-2 líneas por campo) pero incluye TODOS los planos del 1 al final.

{
"idioma": "código de idioma (ej: es-419)",
"duracion_s": 0,
"total_planos": 0,
"formato": { "relacion_aspecto": "ej: 9:16", "fps_aprox": 0 },
"estilo_visual": {
  "tipo_de_produccion": "animación 3D, live action, 2D, mixto...",
  "acabado_de_render": "nivel de detalle, texturas, brillo de piel, profundidad de campo, tipo de cámara virtual",
  "paleta_global": "colores dominantes y de acento",
  "tono_y_humor": "tipo de humor y atmósfera",
  "subtitulos": "fuente, color, contorno, posición en pantalla, palabra por palabra o por frase, cómo marcan el énfasis"
},
"veo": {
  "timing_seconds": 8,
  "words_per_second": 2.75,
  "performance_note": "describe cómo actúan los personajes: nivel de expresividad, si las emociones son legibles desde lejos, si hay movimiento continuo hasta el último frame",
  "identity_lock_default": "describe en inglés qué material o textura cubre las superficies expuestas del cuerpo (piel, escamas, gemas, pelaje, madera, etc.) y qué rasgos faciales son visibles",
  "keep_base": "describe en inglés qué rasgos visuales deben mantenerse intactos en todo momento: superficies, dedos, caras, ausencia de texto o marca de agua",
  "fps_generacion": 24
},
"tesis_central": "la idea central en una oración",
"estructura_narrativa": {
  "planteamiento": "",
  "giro": "",
  "remate": "",
  "mecanismo_conflicto": "objeto, trato o situación concreta que dispara el conflicto",
  "regla_del_mundo": "condición, plazo o regla que gobierna el conflicto y quién decide",
  "arco_emocional": "cambio emocional del protagonista de principio a fin",
  "cliffhanger": "última frase o situación exacta donde termina el video — punto de quiebre para una parte 2",
  "hook_visual": "qué se ve en los primeros 1-2s antes de hablar",
  "remate_visual": "golpe visual final",
  "tono_narrativo": "comedia_negra | thriller_psicologico | drama_tenso | satira | aventura | inspiracional",
  "ritmo_de_cortes": "frecuencia de corte, pausas dramáticas y velocidad de escalada"
},
"hook_texto": "primeras 1-2 oraciones exactas del audio",
"hook_categoria": "pregunta_retorica | dato_sorprendente | conflicto | promesa | demostracion",
"cta_texto": "llamado a la acción final o 'ninguno'",
"personajes": [
  {
    "id": "P1",
    "nombre": "nombre o apodo descriptivo",
    "rol": "protagonista | antagonista | secundario | narrador",
    "arquetipo": "ej: el estafador carismático",
    "especie_o_tipo": "",
    "tipo_de_cuerpo": "animal completo antropomorfo | cuerpo humano con cabeza de animal | humano | otro",
    "altura_y_complexion": "relativa a los otros personajes",
    "cabeza": "forma, hocico/pico, aletas, crestas o espinas, tamaño relativo",
    "piel_o_superficie": "color base, color secundario, textura, brillo, marcas o patrones",
    "ojos_y_cejas": "forma, color, párpados, cejas, mirada habitual",
    "expresion_base": "gesto de la cara en reposo y emoción dominante",
    "manos_y_extremidades": "dedos, garras, aletas, cola, anatomía visible",
    "postura_y_gestos": "cómo se para, se mueve y gesticula",
    "rasgo_memorable": "el detalle que lo haría reconocible solo por la silueta",
    "personalidad": "",
    "motivacion_y_miedo": "qué quiere conseguir a toda costa y qué teme perder",
    "contraste_visual_rol": "si es antagonista/villano o rival, cómo contrasta en silueta, paleta, postura o mirada frente al protagonista",
    "tics_o_gestos_clave": "1 o 2 manías físicas repetitivas al hablar, mentir o reaccionar",
    "voz": "ESPECIFICACIÓN DETALLADA para Google Flow/Veo (ej: 'Female voice, mid-20s, warm and playful tone, slightly raspy, medium pace, casual urban accent' o 'Male voice, elderly, deep and gravelly, slow deliberate pace, wise storyteller tone' o 'Child voice, 8-10 years, high-pitched and energetic, fast excited pace, innocent curiosity'). SIEMPRE incluir: 1) género (male/female/child/androgynous), 2) edad aparente, 3) cualidad tonal (warm/cold/raspy/smooth/gravelly/breathy), 4) ritmo (fast/medium/slow/deliberate), 5) carácter único (playful/serious/mysterious/cheerful/menacing). Para personajes no-humanos, especificar cómo suena (ej: 'robotic monotone', 'ethereal echoing', 'gruff animal-like')",
    "relacion_con_otros": "",
    "identity_parts": {
      "head": "material exacto de la cabeza, ej: orange citrus peel, transparent blue scales, polished oak wood",
      "neck": "material del cuello o 'clothing' si lo cubre",
      "shoulders": "material o 'clothing'",
      "arms": "material o 'clothing'",
      "hands": "material exacto de las manos",
      "legs": "material o 'clothing' (solo si hay piel visible)"
    },
    "forbidden_features": "rasgos prohibidos en inglés para el IDENTITY LOCK, ej: no human skin texture, no fur on a smooth-scaled character, no floating limbs",
    "looks": [
      {
        "id": "L1",
        "nombre": "ej: casual, formal",
        "prenda_superior": "", "prenda_inferior": "", "calzado": "",
        "accesorios": "", "colores_y_materiales": "",
        "planos_en_que_aparece": [1, 2]
      }
    ],
    "character_concept_en": "párrafo en inglés de 60-90 palabras describiendo anatomía, piel, ojos, expresión y silueta, listo para pegar en un prompt de imagen"
  }
],
"escenarios": [
  {
    "id": "E1",
    "nombre": "",
    "tipo": "interior | exterior",
    "ubicacion": "ciudad o lugar reconocible",
    "arquitectura_y_decorado": "materiales, formas, colores, estilo",
    "elementos_de_fondo": "referentes visibles (monumentos, vegetación, mobiliario)",
    "utileria_clave": "objetos importantes y cómo se ven",
    "paleta": "",
    "momento_del_dia": "",
    "iluminacion": "fuente, dirección, dureza o suavidad, temperatura de color, sombras, contraluces",
    "atmosfera": "",
    "capas_profundidad": "qué hay en primer plano, plano medio y fondo para dar profundidad vertical 9:16",
    "temperatura_emocional": "sensación visual del lugar (ej: lujo frío intimidante, tensión cálida)",
    "objeto_clave_visible": "objeto del gag que debe verse en cuadro, ej: control remoto, tijeras, espejo",
    "planos_en_que_aparece": [1, 2],
    "scene_prompt_en": "párrafo en inglés de 50-80 palabras del lugar y la luz, sin personajes, listo para un prompt de imagen"
  }
],
"audio_timeline": [
  {
    "inicio": "MM:SS.d",
    "fin": "MM:SS.d",
    "hablante": "id del personaje | narrador | sfx | musica",
    "emocion": "",
    "dialogo": "texto exacto o [inaudible]",
    "subtexto": "lo que realmente quiere o esconde el personaje"
  }
],
"planos": [
  {
    "id": 1,
    "inicio": "MM:SS.d",
    "fin": "MM:SS.d",
    "personajes_en_plano": ["P1"],
    "look_ids": ["L1"],
    "escenario_id": "E1",
    "accion": "qué ocurre",
    "encuadre": "plano entero, medio, primer plano, detalle...",
    "angulo": "frontal, picado, contrapicado, hombro...",
    "lente_y_profundidad": "gran angular/normal/tele; fondo nítido o desenfocado",
    "composicion": "dónde está el sujeto, hacia dónde mira, qué se enfoca",
    "posicion_y_mirada": "posición en cuadro (izq/centro/der) y dirección de mirada (eyeline / eje 180°) para mantener continuidad",
    "movimiento": "fija, zoom in, travelling, paneo...",
    "iluminacion": "particularidades de la luz en este plano",
    "dialogo_asociado": "texto o 'ninguno'",
    "sfx_y_ritmo": "corte de música, efecto de sonido o silencio dramático que refuerza este plano",
    "utileria_en_foco": "objeto protagonista del plano o 'ninguno'",
    "transicion_al_siguiente": "corte directo, fundido, whip pan...",
    "proposito_narrativo": "para qué sirve este plano en la historia",
    "expresion_clave": "gesto facial exacto del personaje dominante y reacción corporal del receptor",
    "gag_visual": "objeto o acción visible en cuadro que sostiene el chiste, ej: pantalla negra de la TV",
    "clips_ids": ["C1", "C2"]
  }
]
}"""

# ---------------------------------------------------------------------------
# Enriquecimiento visual (agregado para Task 1.1)
# ---------------------------------------------------------------------------
MAX_FRAMES_POR_PERSONAJE = 3  # Reducido de 12 para evitar 503/504 de Gemini Vision
MAX_FRAMES_POR_ESCENARIO = 2  # Reducido de 10 para evitar sobrecarga de API
MIN_BRILLO_FRAME = 50  # Brillo mínimo promedio (0-255) para filtrar frames oscuros
MAX_BLUR_VARIANCE = 100.0  # Varianza máxima de Laplacian para detectar blur
GEMINI_RATE_LIMIT_RPM = 15  # Límite de requests por minuto (Gemini free tier)
ENRIQUECIMIENTO_TIMEOUT_S = 60  # Aumentado de 30s para dar margen a Gemini Vision
