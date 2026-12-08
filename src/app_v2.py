"""



app_v2.py -- Interfaz Streamlit V2 para TikTok AI Kit (Pasos 0, 1 y 2).



Flujo guiado de 8 pasos según docs/SPEC_UI_V2.md:



  Paso 0 (Inicio) -> Paso 1 (Estilo) -> Paso 2 (Historia) -> [Pasos 3-8]



Ejecución:



    cd C:\\ProyectoTikTok



    .\\.venv\\Scripts\\streamlit run src\\app_v2.py --server.port 8502



"""



from __future__ import annotations



# src/ en sys.path ANTES de los imports locales
import sys



from pathlib import Path as _PathForSys



_SRC_DIR = _PathForSys(__file__).resolve().parent



if str(_SRC_DIR) not in sys.path:



    sys.path.insert(0, str(_SRC_DIR))



import copy



import html



import io



import json



import os



import re



import sqlite3



import subprocess



import sys



import threading



import time



import uuid



import zipfile



from datetime import datetime



from pathlib import Path



from typing import Any, Callable, Literal, Optional



import ollama



import streamlit as st



from pydantic import BaseModel, Field, ValidationError

# ---------------------------------------------------------------------------
# Módulos separados (refactor: lógica extraída de app_v2.py)
# ---------------------------------------------------------------------------
from session_store import (  # noqa: E402
    crear_proyecto_nuevo,
    _guardar_sesion_sqlite,
    guardar_sesion_proyecto,
    cargar_sesion_proyecto,
    listar_sesiones_guardadas,
    _sincronizar_pasos_completos,
    cargar_catalogo_estilos,
    guardar_archivo_subido,
    listar_videos_disponibles,
)
from pipeline_utils import (  # noqa: E402
    validar_paso_completo,
    marcar_paso_completo,
    paso_desbloqueado,
    aplanar_estilos_regulares,
    obtener_estilo_personalizado,
    buscar_imagen_estilo,
    parsear_linea_pipeline,
    construir_comando_run,
    _normalizar_personaje_checkpoint,
    leer_checkpoint,
    obtener_resultado_bd,
    obtener_historial_runs,
    _entorno_subproceso,
    _formatear_mmss,
    _parsear_mmss,
    obtener_duracion_video_s,
    obtener_o_extraer_frames,
    asociar_encuadre_a_frame,
    copiar_al_portapapeles,
    limpiar_y_parsear_json_gemini,
    construir_ficha_desde_pipeline,
    _normalizar_version_dict,
)
from schemas_v2 import (  # noqa: E402
    FichaMaestraGemini,
    FichaPersonajeGemini,
    FichaAudioGemini,
    FichaPlanoGemini,
    PersonajeVersion,
    VersionHistoria,
    SCHEMA_3_VERSIONES_OLLAMA,
    _build_version_item_schema,
    _RE_RUN_ID,
    _RE_STEP,
    _RE_SUBSTAGE,
    _STEP_PROGRESS,
    _SUBSTAGE_INFO,
)
from constants import (  # noqa: E402
    get_input_videos_dir,
    get_preprocessed_dir,
)
from historia import (  # noqa: E402
    _build_version_item_schema,
    _ollama_chat_con_timeout,
    _construir_prompt_3_versiones,
    generar_3_versiones_ollama,
    sintetizar_versiones_base_desde_ficha,
    ensamblar_prompt_escenario,
)

# ---------------------------------------------------------------------------
# Rutas y constantes (compatibles Windows vía Path, UTF-8)
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent



# Asegurar que src/ esté en sys.path: ya resuelto al inicio del archivo







DATA_DIR = ROOT_DIR / "data"



INPUT_VIDEOS_DIR = Path(os.environ.get("TIKTOK_INPUT_VIDEOS_DIR", str(DATA_DIR / "input_videos")))



SESSIONS_DIR = Path(os.environ.get("TIKTOK_SESSIONS_DIR", str(DATA_DIR / "sessions")))



CUSTOM_STYLES_DIR = SESSIONS_DIR / "custom_styles"



ESTILOS_CATALOGO_PATH = DATA_DIR / "estilos_catalogo.json"



ESTILOS_PREVIEW_DIRS = (



    DATA_DIR / "estilos_previews",



    DATA_DIR / "estilos",



    ROOT_DIR / "assets" / "estilos",



)



PREPROCESSED_DIR = Path(os.environ.get("TIKTOK_PREPROCESSED_DIR", str(DATA_DIR / "preprocessed")))



DB_PATH = Path(os.environ.get("TIKTOK_DB_PATH", str(DATA_DIR / "db" / "viral.db")))



CHECKPOINTS_DIR = Path(os.environ.get("TIKTOK_CHECKPOINTS_DIR", str(DATA_DIR / "checkpoints")))



MAIN_SCRIPT = ROOT_DIR / "src" / "main.py"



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



OLLAMA_TIMEOUT_S = 120        # 2 min; falla rápido y muestra aviso en lugar de colgar 10 min



OLLAMA_KEEPALIVE_S = 300



OLLAMA_MAX_RETRIES = 2        # 2 intentos; con RAM baja un 3er intento tampoco sirve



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



PASOS_FLUJO: list[dict[str, Any]] = [



    {"id": "inicio", "numero": 0, "nombre": "Inicio", "corto": "0. Inicio", "implementado": True},



    {"id": "estilo", "numero": 1, "nombre": "Estilo", "corto": "1. Estilo", "implementado": True},



    {"id": "historia", "numero": 2, "nombre": "Historia", "corto": "2. Historia", "implementado": True},



    {"id": "desglose", "numero": 3, "nombre": "Desglose", "corto": "3. Desglose", "implementado": True},



    {"id": "personajes", "numero": 4, "nombre": "Personajes", "corto": "4. Personajes", "implementado": True},



    {"id": "escenarios", "numero": 5, "nombre": "Escenarios", "corto": "5. Escenarios", "implementado": True},



    {"id": "animacion", "numero": 6, "nombre": "Animación", "corto": "6. Animación", "implementado": True},



    {"id": "titulo_portada", "numero": 7, "nombre": "Título / Portada", "corto": "7. Portada", "implementado": True},



    {"id": "publicacion", "numero": 8, "nombre": "Publicación", "corto": "8. Publicar", "implementado": True},



]



PASOS_IDS = [p["id"] for p in PASOS_FLUJO]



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



GEMINI_EXTRACTION_PROMPT = """Analiza este video como director de fotografía + script supervisor + sound designer.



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



      "descripcion_visual": "descripción física detallada: tipo de personaje, cabeza, cuerpo, piel, cabello, rasgos, expresión habitual",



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



# Paletas visuales de fallback para estilos sin preview_ref en disco



_CATEGORIA_PALETAS: dict[str, tuple[str, str, str]] = {



    "Realistas": ("#1E293B", "#3B82F6", "🎬"),



    "Humanos animados": ("#312E81", "#EC4899", "🎭"),



    "Caricatura Pixar con cabeza de objeto": ("#7C2D12", "#F59E0B", "🎪"),



    "Fantástico": ("#064E3B", "#10B981", "✨"),



    "Personalizado": ("#374151", "#8B5CF6", "🎨"),



}



_ESTILO_ICONOS: dict[str, str] = {



    "original": "🎬",



    "pelicula_realista": "🎥",



    "hiperrealista": "📸",



    "humano_pixar": "🎭",



    "cartoon_exagerado": "🎪",



    "cuento_de_hadas": "🧚",



    "encanto": "🌺",



    "fruta_disney": "🍎",



    "fruta_humana": "🍊",



    "animales_marinos": "🐠",



    "piedra_preciosa": "💎",



    "glamour": "✨",



    "bubble_tea": "🧋",



    "cafe_gourmet": "☕",



    "monstruos_tiernos": "👾",



    "bebes_dragon": "🐉",



    "elementales": "🌊",



    "robots_vintage": "🤖",



    "estilo_propio": "🎨",



}



_STEP_PROGRESS = {1: 0.15, 2: 0.30, 3: 0.45, 4: 0.60, 5: 0.70, 6: 0.96}



_SUBSTAGE_INFO = {



    "L2": (0.78, "Generando esqueleto ✍️ (L2 🔄)"),



    "L3a": (0.84, "Personajes y utilería listos ✅ (L3a 🔄)"),



    "L6": (0.89, "Validación anti-clonación ok ✅ (L6 🔄)"),



    "L7a": (0.93, "Títulos y portada generados ✅ (L7a 🔄)"),



}



_RE_STEP = re.compile(r"\[(\d+)/(\d+)\]\s*(.+)")



_RE_RUN_ID = re.compile(r"run_id=([A-Za-z0-9_-]+)")



_RE_SUBSTAGE = re.compile(r"\b(L2|L3a|L6|L7a)\s*[✅🔄]")



# ---------------------------------------------------------------------------



# Modelos Pydantic y JSON Schemas (sin $defs para compatibilidad Ollama 0.6.x)



# ---------------------------------------------------------------------------



class FichaPersonajeGemini(BaseModel):



    id: str = Field(..., min_length=1)



    nombre: str = Field(..., min_length=1)



    rol: Literal["protagonista", "antagonista", "secundario", "narrador"]



    descripcion_visual: str = Field(..., min_length=1)



    vestuario: str = ""



class FichaAudioGemini(BaseModel):



    timestamp: str = Field(..., min_length=1)



    hablante: str = Field(..., min_length=1)



    emocion: str = ""



    dialogo: str = ""



class FichaPlanoGemini(BaseModel):



    id: int = Field(..., ge=1)



    inicio: str = Field(..., min_length=1)



    fin: str = Field(..., min_length=1)



    accion: str = Field(..., min_length=1)



    encuadre: str = Field(..., min_length=1)



    angulo: str = ""



    movimiento: str = ""



    escenario: str = ""



    iluminacion: str = ""



class FichaMaestraGemini(BaseModel):



    idioma: str = "es-419"



    duracion_s: int = Field(..., ge=1)



    total_planos: int = Field(..., ge=0)



    tesis_central: str = Field(..., min_length=3)



    hook_texto: str = Field(..., min_length=1)



    hook_categoria: Literal[



        "pregunta_retorica",



        "dato_sorprendente",



        "conflicto",



        "promesa",



        "demostracion",



    ]



    cta_texto: str = "ninguno"



    personajes: list[FichaPersonajeGemini] = Field(default_factory=list)



    audio_timeline: list[FichaAudioGemini] = Field(default_factory=list)



    planos: list[FichaPlanoGemini] = Field(default_factory=list)



class PersonajeVersion(BaseModel):



    id: str = Field(..., min_length=1)



    nombre: str = Field(..., min_length=1)



    rol: str = Field(..., min_length=1)



    rasgo_visual: str = Field(..., min_length=1)



    descripcion_completa: str = Field(..., min_length=1)



class VersionHistoria(BaseModel):



    id: int = Field(..., ge=1)



    titulo: str = Field(..., min_length=1)



    angulo: str = Field(..., min_length=1)



    source: Literal["ollama", "gemini", "manual"] = "ollama"



    personajes: list[PersonajeVersion] = Field(..., min_length=1)



    sinopsis: str = Field(..., min_length=10)



    gancho_final: str = Field(..., min_length=3)



    tesis_central: str = Field(..., min_length=5)



    hook_categoria: Literal[



        "pregunta_retorica",



        "dato_sorprendente",



        "conflicto",



        "promesa",



        "demostracion",



    ] = "conflicto"



def _build_version_item_schema() -> dict[str, Any]:



    """Schema JSON plano por versión (sin $defs ni $ref para Ollama 0.6.x)."""



    return {



        "type": "object",



        "properties": {



            "titulo": {"type": "string"},



            "angulo": {"type": "string"},



            "personajes": {



                "type": "array",



                "items": {



                    "type": "object",



                    "properties": {



                        "id": {"type": "string"},



                        "nombre": {"type": "string"},



                        "rol": {



                            "type": "string",



                            "enum": list(ROLES_VALIDOS),



                        },



                        "rasgo_visual": {"type": "string"},



                        "descripcion_completa": {"type": "string"},



                    },



                    "required": [



                        "id",



                        "nombre",



                        "rol",



                        "rasgo_visual",



                        "descripcion_completa",



                    ],



                },



            },



            "sinopsis": {"type": "string"},



            "gancho_final": {"type": "string"},



            "tesis_central": {"type": "string"},



            "hook_categoria": {



                "type": "string",



                "enum": list(HOOK_CATEGORIAS_VALIDAS),



            },



        },



        "required": [



            "titulo",



            "angulo",



            "personajes",



            "sinopsis",



            "gancho_final",



            "tesis_central",



            "hook_categoria",



        ],



    }



SCHEMA_3_VERSIONES_OLLAMA: dict[str, Any] = {



    "type": "object",



    "properties": {



        "version_1": _build_version_item_schema(),



        "version_2": _build_version_item_schema(),



        "version_3": _build_version_item_schema(),



    },



    "required": ["version_1", "version_2", "version_3"],



}



# ---------------------------------------------------------------------------



# Gestión de estado del proyecto y serialización JSON / SQLite



# ---------------------------------------------------------------------------



def crear_proyecto_nuevo(session_id: Optional[str] = None) -> dict[str, Any]:



    """Inicializa el diccionario global `proyecto` conforme al SPEC UI V2."""



    ahora = datetime.now().isoformat(timespec="seconds")



    return {



        "session_id": session_id or uuid.uuid4().hex[:12],



        "modo": None,



        "idea_inicial": "",



        "video_referencia": None,



        "idioma": "es-419",



        "duracion_modo": "largo",



        "duracion_s": 72,



        "estilo_id": None,



        "estilo_custom_imagen": None,



        "estilo_custom_notas": "",



        "estilo_data": None,



        "run_id": None,



        "motor": "ollama",



        "paso_actual": "inicio",



        "pasos_completos": [],



        "ficha_maestra": None,



        "versiones_generadas": [],



        "excluded_angles": [],



        "version_elegida": None,



        "tesis_editada": "",



        "l7a_titulos": {},



        "breakdown": None,



        "breakdown_editado": False,



        "personajes_borrador": [],



        "personajes_completos": [],



        "personajes_editados": False,



        "nota_coherencia_grupal": "",



        "escenarios_borrador": [],



        "escenarios": [],



        "planos_con_prompts": [],



        "titulo_elegido": "",



        "descripcion_portada": "",



        "hashtags": [],



        "created_at": ahora,



        "updated_at": ahora,



    }



def _guardar_sesion_sqlite(proyecto: dict[str, Any], db_path: Path) -> None:



    """Sincroniza de forma segura la sesión con la tabla `sesiones_proyecto` en SQLite."""



    if not db_path.parent.exists():



        return



    try:



        conn = sqlite3.connect(str(db_path), timeout=5.0)



        try:



            with conn:



                conn.execute(



                    """



                    CREATE TABLE IF NOT EXISTS sesiones_proyecto (



                        id INTEGER PRIMARY KEY AUTOINCREMENT,



                        session_id TEXT NOT NULL UNIQUE,



                        modo TEXT,



                        estilo_id TEXT,



                        run_id TEXT,



                        motor TEXT DEFAULT 'ollama',



                        paso_actual TEXT DEFAULT 'inicio',



                        estado_json TEXT,



                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,



                        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP



                    )



                    """



                )



                estado_json = json.dumps(proyecto, ensure_ascii=False)



                conn.execute(



                    """



                    INSERT INTO sesiones_proyecto



                        (session_id, modo, estilo_id, run_id, motor, paso_actual, estado_json, updated_at)



                    VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))



                    ON CONFLICT(session_id) DO UPDATE SET



                        modo = excluded.modo,



                        estilo_id = excluded.estilo_id,



                        run_id = excluded.run_id,



                        motor = excluded.motor,



                        paso_actual = excluded.paso_actual,



                        estado_json = excluded.estado_json,



                        updated_at = datetime('now')



                    """,



                    (



                        proyecto["session_id"],



                        proyecto.get("modo"),



                        proyecto.get("estilo_id"),



                        proyecto.get("run_id"),



                        proyecto.get("motor") or "ollama",



                        proyecto.get("paso_actual") or "inicio",



                        estado_json,



                    ),



                )



        finally:



            conn.close()



    except sqlite3.Error:



        pass



def guardar_sesion_proyecto(



    proyecto: dict[str, Any],



    sessions_dir: Path = SESSIONS_DIR,



    db_path: Optional[Path] = DB_PATH,



) -> Path:



    """Serializa `proyecto` de forma atómica a `data/sessions/<session_id>.json`."""



    sessions_dir.mkdir(parents=True, exist_ok=True)



    proyecto["updated_at"] = datetime.now().isoformat(timespec="seconds")



    sid = re.sub(r"[^A-Za-z0-9_-]", "_", str(proyecto.get("session_id") or "default"))



    destino = sessions_dir / f"{sid}.json"



    temporal = sessions_dir / f"{sid}.json.tmp"



    temporal.write_text(



        json.dumps(proyecto, indent=2, ensure_ascii=False),



        encoding="utf-8",



    )



    os.replace(temporal, destino)



    if db_path is not None:



        _guardar_sesion_sqlite(proyecto, db_path)



    return destino



def cargar_sesion_proyecto(



    session_id: str,



    sessions_dir: Path = SESSIONS_DIR,



) -> Optional[dict[str, Any]]:



    """Carga un archivo `data/sessions/<session_id>.json` fusionado con valores por defecto."""



    ruta = sessions_dir / f"{session_id}.json"



    if not ruta.is_file():



        return None



    try:



        datos = json.loads(ruta.read_text(encoding="utf-8"))



    except (OSError, json.JSONDecodeError):



        return None



    if not isinstance(datos, dict):



        return None



    base = crear_proyecto_nuevo(session_id=str(datos.get("session_id") or session_id))



    base.update(datos)



    return base



def listar_sesiones_guardadas(sessions_dir: Path = SESSIONS_DIR) -> list[dict[str, Any]]:



    """Lista las sesiones guardadas en `data/sessions/*.json` ordenadas por actualización."""



    if not sessions_dir.is_dir():



        return []



    sesiones: list[dict[str, Any]] = []



    for archivo in sessions_dir.glob("*.json"):



        try:



            datos = json.loads(archivo.read_text(encoding="utf-8"))



            if isinstance(datos, dict) and datos.get("session_id"):



                sesiones.append(



                    {



                        "session_id": str(datos["session_id"]),



                        "modo": datos.get("modo") or "sin modo",



                        "estilo_id": datos.get("estilo_id") or "sin estilo",



                        "paso_actual": datos.get("paso_actual") or "inicio",



                        "updated_at": str(datos.get("updated_at") or ""),



                    }



                )



        except (OSError, json.JSONDecodeError):



            continue



    sesiones.sort(key=lambda item: item["updated_at"], reverse=True)



    return sesiones



def validar_paso_completo(proyecto: dict[str, Any], paso_id: str) -> bool:



    """Verifica que los datos requeridos de `paso_id` están completos y válidos."""



    if paso_id == "inicio":



        modo = proyecto.get("modo")



        if modo not in MODOS_INFO:



            return False



        if modo in ("remake", "segunda_parte"):



            return bool(proyecto.get("video_referencia"))



        return True



    if paso_id == "estilo":



        estilo_id = proyecto.get("estilo_id")



        if not estilo_id:



            return False



        if estilo_id == "estilo_propio":



            return bool(proyecto.get("estilo_custom_imagen"))



        return True



    if paso_id == "historia":



        elegida = proyecto.get("version_elegida")



        return isinstance(elegida, dict) and bool(elegida.get("sinopsis"))



    if paso_id == "desglose":



        bd = proyecto.get("breakdown")



        return isinstance(bd, dict) and bool(bd.get("scenes"))



    if paso_id == "personajes":



        pers = proyecto.get("personajes_completos")



        return isinstance(pers, list) and len(pers) > 0



    if paso_id == "escenarios":



        escs = proyecto.get("escenarios")



        return isinstance(escs, list) and len(escs) > 0



    if paso_id == "animacion":



        planos = proyecto.get("planos_con_prompts")



        return isinstance(planos, list) and len(planos) > 0



    if paso_id == "titulo_portada":



        return bool(str(proyecto.get("titulo_elegido") or "").strip())



    if paso_id == "publicacion":



        return True



    return False



def marcar_paso_completo(proyecto: dict[str, Any], paso_id: str) -> None:



    """Registra `paso_id` en `pasos_completos` manteniendo el orden del flujo."""



    completos = set(proyecto.get("pasos_completos") or [])



    if validar_paso_completo(proyecto, paso_id):



        completos.add(paso_id)



    else:



        completos.discard(paso_id)



    proyecto["pasos_completos"] = [pid for pid in PASOS_IDS if pid in completos]



def paso_desbloqueado(proyecto: dict[str, Any], paso_id: str) -> bool:



    """Un paso está desbloqueado solo si todos los pasos anteriores están completos."""



    if paso_id not in PASOS_IDS:



        return False



    idx = PASOS_IDS.index(paso_id)



    if idx == 0:



        return True



    completos = set(proyecto.get("pasos_completos") or [])



    for prev_id in PASOS_IDS[:idx]:



        if prev_id not in completos or not validar_paso_completo(proyecto, prev_id):



            return False



    return True



def _sincronizar_pasos_completos(proyecto: dict[str, Any]) -> None:



    """Recalcula la consistencia de `pasos_completos` según los datos vigentes."""



    completos = set(proyecto.get("pasos_completos") or [])



    validados = [



        pid



        for pid in PASOS_IDS



        if pid in completos and validar_paso_completo(proyecto, pid)



    ]



    proyecto["pasos_completos"] = validados



    actual = proyecto.get("paso_actual") or "inicio"



    if actual not in PASOS_IDS or not paso_desbloqueado(proyecto, actual):



        # Retroceder al paso desbloqueado más lejano



        proyecto["paso_actual"] = "inicio"



        for pid in PASOS_IDS:



            if paso_desbloqueado(proyecto, pid):



                proyecto["paso_actual"] = pid



# ---------------------------------------------------------------------------



# Catálogo de estilos y helpers visuales



# ---------------------------------------------------------------------------



def cargar_catalogo_estilos(catalogo_path: Path = ESTILOS_CATALOGO_PATH) -> list[dict[str, Any]]:



    """Lee `data/estilos_catalogo.json` en UTF-8."""



    if not catalogo_path.is_file():



        return []



    raw = json.loads(catalogo_path.read_text(encoding="utf-8"))



    return raw if isinstance(raw, list) else []



def aplanar_estilos_regulares(catalogo: list[dict[str, Any]]) -> list[dict[str, Any]]:



    """Devuelve la lista plana de estilos del catálogo excluyendo el personalizado."""



    lista: list[dict[str, Any]] = []



    for cat in catalogo:



        cat_nombre = str(cat.get("categoria") or "Otros")



        cat_desc = str(cat.get("descripcion_categoria") or "")



        for est in cat.get("estilos") or []:



            if not isinstance(est, dict) or est.get("requiere_imagen"):



                continue



            item = dict(est)



            item["categoria"] = cat_nombre



            item["descripcion_categoria"] = cat_desc



            lista.append(item)



    return lista



def obtener_estilo_personalizado(catalogo: list[dict[str, Any]]) -> dict[str, Any]:



    """Extrae la definición de `estilo_propio` del catálogo (o fallback seguro)."""



    for cat in catalogo:



        for est in cat.get("estilos") or []:



            if isinstance(est, dict) and est.get("id") == "estilo_propio":



                item = dict(est)



                item["categoria"] = str(cat.get("categoria") or "Personalizado")



                return item



    return {



        "id": "estilo_propio",



        "nombre": "Tu propio estilo",



        "descripcion": (



            "Sube una imagen de referencia y Gemini extrae automáticamente el "



            "estilo visual para aplicarlo a todos los personajes y escenas."



        ),



        "ideal_para": ["cualquier generó"],



        "style_prompt": None,



        "negative_rules": None,



        "preview_ref": None,



        "requiere_imagen": True,



        "categoria": "Personalizado",



    }



def buscar_imagen_estilo(



    preview_ref: Optional[str],



    preview_dirs: tuple[Path, ...] = ESTILOS_PREVIEW_DIRS,



) -> Optional[Path]:



    """Busca la imagen `preview_ref` en los directorios conocidos del proyecto."""



    if not preview_ref:



        return None



    nombre = Path(preview_ref).name



    for carpeta in preview_dirs:



        candidato = carpeta / nombre



        if candidato.is_file():



            return candidato



    return None



def _render_chips_html(etiquetas: list[str], acento: str = "#3B82F6") -> str:



    """Genera HTML seguro para chips/etiquetas inline."""



    if not etiquetas:



        return ""



    chips = []



    for tag in etiquetas:



        limpio = html.escape(str(tag))



        chips.append(



            f"<span style='display:inline-block;padding:2px 9px;margin:2px 4px 2px 0;"



            f"border-radius:999px;font-size:12px;font-weight:500;"



            f"border:1px solid {acento}55;background:{acento}1A;'>{limpio}</span>"



        )



    return "".join(chips)



def _render_preview_estilo(estilo: dict[str, Any], altura_px: int = 135) -> None:



    """Muestra la imagen de referencia si existe en disco, o un arte placeholder estilizado."""



    ruta = buscar_imagen_estilo(estilo.get("preview_ref"))



    if ruta is not None:



        st.image(str(ruta), use_column_width=True)



        return



    categoria = str(estilo.get("categoria") or "Realistas")



    c1, c2, icono_cat = _CATEGORIA_PALETAS.get(categoria, ("#1F2937", "#3B82F6", "🎬"))



    icono = _ESTILO_ICONOS.get(str(estilo.get("id") or ""), icono_cat)



    nombre = html.escape(str(estilo.get("nombre") or "Estilo"))



    cat_esc = html.escape(categoria)



    st.markdown(



        f"""



        <div style="height:{altura_px}px; border-radius:10px; background:linear-gradient(135deg, {c1} 0%, {c2} 100%); display:flex; flex-direction:column; align-items:center; justify-content:center; color:#FFFFFF; text-align:center; padding:12px; margin-bottom:8px; box-shadow:inset 0 0 0 1px rgba(255,255,255,0.18);">



            <div style="font-size:{38 if altura_px < 180 else 64}px;line-height:1.1;">{icono}</div>



            <div style="font-weight:700;font-size:{15 if altura_px < 180 else 20}px;margin-top:6px;">{nombre}</div>



            <div style="font-size:11px;opacity:0.85;letter-spacing:0.4px;text-transform:uppercase;margin-top:2px;">{cat_esc}</div>



        </div>



        """,



        unsafe_allow_html=True,



    )



# ---------------------------------------------------------------------------



# Archivos subidos, pipeline CLI, BD y checkpoints (compatibles con app.py)



# ---------------------------------------------------------------------------



def guardar_archivo_subido(



    nombre_archivo: str,



    contenido: bytes,



    destino_dir: Path,



) -> Path:



    """Guarda los bytes en `destino_dir` conservando el nombre base del archivo."""



    destino_dir.mkdir(parents=True, exist_ok=True)



    nombre_limpio = Path(nombre_archivo).name



    ruta_destino = destino_dir / nombre_limpio



    ruta_destino.write_bytes(contenido)



    return ruta_destino



def _guardar_upload_si_cambia(



    uploaded_file: Any,



    destino_dir: Path,



    cache_key: str,



    nombre_override: Optional[str] = None,



) -> Path:



    """Evita reescribir archivos grandes en disco en cada rerun si firma no cambió."""



    nombre = nombre_override or Path(uploaded_file.name).name



    firma = (nombre, int(uploaded_file.size), str(destino_dir))



    ruta_previa = st.session_state.get(f"{cache_key}_path")



    if (



        st.session_state.get(f"{cache_key}_firma") == firma



        and ruta_previa



        and Path(str(ruta_previa)).is_file()



    ):



        return Path(str(ruta_previa))



    ruta = guardar_archivo_subido(



        nombre,



        bytes(uploaded_file.getbuffer()),



        destino_dir,



    )



    st.session_state[f"{cache_key}_firma"] = firma



    st.session_state[f"{cache_key}_path"] = str(ruta)



    return ruta



def listar_videos_disponibles(videos_dir: Path = INPUT_VIDEOS_DIR) -> list[Path]:



    """Devuelve los videos guardados en `data/input_videos`."""



    if not videos_dir.is_dir():



        return []



    videos = [



        p



        for p in videos_dir.iterdir()



        if p.is_file() and p.suffix.lower().lstrip(".") in VIDEO_EXTENSIONS



    ]



    videos.sort(key=lambda p: p.name.lower())



    return videos



def parsear_linea_pipeline(linea: str) -> dict[str, Any]:



    """Parsea una línea de stdout/stderr de `main.py run`."""



    texto = linea.strip()



    resultado: dict[str, Any] = {



        "step": None,



        "total_steps": None,



        "substage": None,



        "run_id": None,



        "completed": False,



        "error": False,



        "progress": None,



        "message": texto,



    }



    if not texto:



        return resultado



    m_run = _RE_RUN_ID.search(texto)



    if m_run:



        resultado["run_id"] = m_run.group(1)



    if "Kit generado" in texto:



        resultado["step"] = 6



        resultado["total_steps"] = 6



        resultado["completed"] = True



        resultado["progress"] = 1.0



        resultado["message"] = "?????? Kit generado"



        return resultado



    if texto.startswith("??????") or texto.startswith("ERR_"):



        resultado["error"] = True



        resultado["message"] = texto



        return resultado



    m_step = _RE_STEP.search(texto)



    if m_step:



        paso = int(m_step.group(1))



        total = int(m_step.group(2))



        detalle = m_step.group(3).strip()



        resultado["step"] = paso



        resultado["total_steps"] = total



        resultado["progress"] = _STEP_PROGRESS.get(



            paso, min(max(paso / max(total, 1), 0.0), 0.99)



        )



        resultado["message"] = detalle



        return resultado



    m_sub = _RE_SUBSTAGE.search(texto)



    if m_sub:



        sub = m_sub.group(1)



        prog, msg = _SUBSTAGE_INFO[sub]



        resultado["step"] = 5



        resultado["total_steps"] = 6



        resultado["substage"] = sub



        resultado["progress"] = prog



        resultado["message"] = msg



        return resultado



    return resultado



def construir_comando_run(



    video_path: Path,



    duracion: int,



    estilo: str,



    plan: str = "B1",



    tesis: str = "",



    python_exe: str = sys.executable,



    main_script: Path = MAIN_SCRIPT,



) -> list[str]:



    """Construye los argumentos CLI para invocar `src/main.py run`."""



    cmd = [



        python_exe,



        str(main_script),



        "run",



        str(video_path),



        "--duracion",



        str(duracion),



        "--estilo",



        estilo,



        "--plan",



        plan,



    ]



    tesis_limpia = tesis.strip()



    if tesis_limpia:



        cmd += ["--tesis", tesis_limpia]



    return cmd



def _normalizar_personaje_checkpoint(raw: dict[str, Any]) -> dict[str, str]:



    """Normaliza un personaje leído desde `l3a_personajes` del checkpoint."""



    return {



        "id_personaje": str(raw.get("id_personaje") or "P1"),



        "nombre": str(



            raw.get("nombre_es")



            or raw.get("nombre_en")



            or raw.get("nombre")



            or raw.get("id_personaje")



            or "Personaje"



        ),



        "descripcion": str(



            raw.get("descripcion_es")



            or raw.get("descripcion_en")



            or raw.get("descripcion")



            or "???????"



        ),



        "vestuario": str(



            raw.get("rasgos_vestuario_es")



            or raw.get("rasgos_vestuario_en")



            or raw.get("vestuario")



            or "No especificado"



        ),



    }



def leer_checkpoint(



    run_id: str,



    checkpoints_dir: Path = CHECKPOINTS_DIR,



) -> dict[str, Any]:



    """Lee `<checkpoints_dir>/<run_id>.json` y extrae esqueleto, personajes y títulos."""



    ruta = checkpoints_dir / f"{run_id}.json"



    if not run_id or not ruta.is_file():



        return {"esqueleto": {}, "personajes": [], "titulos": {}, "raw": {}}



    try:



        raw = json.loads(ruta.read_text(encoding="utf-8"))



    except (OSError, json.JSONDecodeError):



        return {"esqueleto": {}, "personajes": [], "titulos": {}, "raw": {}}



    datos = raw.get("datos") if isinstance(raw.get("datos"), dict) else raw



    esqueleto_raw = datos.get("l2_esqueleto") or raw.get("l2_esqueleto") or {}



    personajes_raw = datos.get("l3a_personajes") or raw.get("l3a_personajes") or []



    titulos_raw = datos.get("l7a_titulos") or raw.get("l7a_titulos") or {}



    return {



        "esqueleto": esqueleto_raw if isinstance(esqueleto_raw, dict) else {},



        "personajes": [



            _normalizar_personaje_checkpoint(p)



            for p in personajes_raw



            if isinstance(p, dict)



        ],



        "titulos": titulos_raw if isinstance(titulos_raw, dict) else {},



        "raw": raw,



    }



def obtener_resultado_bd(



    run_id: str,



    db_path: Path = DB_PATH,



) -> dict[str, Any]:



    """Consulta guion y estado de un `run_id` desde SQLite (`viral.db`)."""



    if not run_id or not db_path.is_file():



        return {}



    conn = sqlite3.connect(str(db_path), timeout=10.0)



    conn.row_factory = sqlite3.Row



    try:



        hist = conn.execute(



            "SELECT tesis_central, hook_texto, hook_categoria, cta_texto, guion_completo_es "



            "FROM proyectos_historial WHERE run_id = ?",



            (run_id,),



        ).fetchone()



        proy = conn.execute(



            "SELECT duracion_objetivo_s, estilo, estado, machine_time_s "



            "FROM proyectos WHERE run_id = ?",



            (run_id,),



        ).fetchone()



    except sqlite3.Error:



        return {}



    finally:



        conn.close()



    datos: dict[str, Any] = {"run_id": run_id}



    if hist is not None:



        datos.update(dict(hist))



    if proy is not None:



        datos.update(dict(proy))



    return datos



def obtener_historial_runs(



    db_path: Path = DB_PATH,



    limit: int = 10,



) -> list[dict[str, Any]]:



    """Devuelve los últimos `limit` runs completados de `proyectos`."""



    if not db_path.is_file():



        return []



    conn = sqlite3.connect(str(db_path), timeout=10.0)



    conn.row_factory = sqlite3.Row



    try:



        filas = conn.execute(



            "SELECT run_id, estilo, duracion_objetivo_s AS duracion_s, estado, created_at "



            "FROM proyectos WHERE estado = 'completado' "



            "ORDER BY created_at DESC LIMIT ?",



            (limit,),



        ).fetchall()



        return [dict(f) for f in filas]



    except sqlite3.Error:



        return []



    finally:



        conn.close()



def _entorno_subproceso() -> dict[str, str]:



    env = os.environ.copy()



    env["PYTHONUNBUFFERED"] = "1"



    env["PYTHONIOENCODING"] = "utf-8"



    return env



def _ejecutar_pipeline_en_ui(cmd: list[str]) -> tuple[bool, Optional[str], list[str]]:



    """Ejecuta `main.py run` vía Popen con progreso y log en tiempo real."""



    lineas_log: list[str] = []



    run_id_detectado: Optional[str] = None



    progreso_actual = 0.0



    with st.status("Iniciando pipeline Ollama?????", expanded=True) as status:



        barra = st.progress(0.0)



        log_placeholder = st.empty()



        proc = subprocess.Popen(



            cmd,



            stdout=subprocess.PIPE,



            stderr=subprocess.STDOUT,



            text=True,



            encoding="utf-8",



            errors="replace",



            bufsize=1,



            cwd=str(ROOT_DIR),



            env=_entorno_subproceso(),



        )



        assert proc.stdout is not None



        for linea_raw in proc.stdout:



            linea = linea_raw.rstrip("\r\n")



            if linea:



                lineas_log.append(linea)



                log_placeholder.code("\n".join(lineas_log[-25:]), language="text")



            info = parsear_linea_pipeline(linea)



            if info["run_id"]:



                run_id_detectado = info["run_id"]



            if info["progress"] is not None:



                progreso_actual = max(progreso_actual, float(info["progress"]))



                barra.progress(min(progreso_actual, 1.0))



            if info["step"] is not None and not info["completed"]:



                etiqueta = f"Paso {info['step']}/{info['total_steps']}: {info['message']}"



                status.update(label=etiqueta, state="running")



        returncode = proc.wait()



        if returncode == 0:



            barra.progress(1.0)



            status.update(label="?????? Pipeline completado", state="complete", expanded=False)



            return True, run_id_detectado, lineas_log



        status.update(



            label=f"?????? Error en el pipeline (código {returncode})",



            state="error",



            expanded=True,



        )



        return False, run_id_detectado, lineas_log



# ---------------------------------------------------------------------------



# Frames de video y helpers de Tab Gemini



# ---------------------------------------------------------------------------



def _formatear_mmss(segundos: float) -> str:



    total = max(0, int(round(segundos)))



    mins, secs = divmod(total, 60)



    return f"{mins:02d}:{secs:02d}"



def _parsear_mmss(mmss: str) -> float:



    """Convierte 'MM:SS' o 'HH:MM:SS' a segundos."""



    partes = [p.strip() for p in str(mmss).split(":")]



    try:



        nums = [float(p) for p in partes]



    except ValueError:



        return -1.0



    if len(nums) == 2:



        return nums[0] * 60 + nums[1]



    if len(nums) == 3:



        return nums[0] * 3600 + nums[1] * 60 + nums[2]



    return -1.0



def obtener_duracion_video_s(video_path: Path) -> float:



    """Obtiene la duración de un video usando `ffprobe` (o 0.0 si falla)."""



    if not video_path.is_file():



        return 0.0



    cmd = [



        FFPROBE_BIN,



        "-v",



        "error",



        "-show_entries",



        "format=duration",



        "-of",



        "default=noprint_wrappers=1:nokey=1",



        str(video_path),



    ]



    try:



        r = subprocess.run(



            cmd,



            capture_output=True,



            text=True,



            encoding="utf-8",



            errors="replace",



            timeout=20,



            check=False,



        )



        if r.returncode == 0 and r.stdout.strip():



            dur = float(r.stdout.strip())



            return dur if dur > 0 else 0.0



    except (OSError, ValueError, subprocess.TimeoutExpired):



        pass



    return 0.0



def obtener_o_extraer_frames(



    video_path: Path,



    preprocessed_dir: Path = PREPROCESSED_DIR,



) -> list[dict[str, Any]]:



    """



    Devuelve micro-fotogramas del video (cada 1-2s, máx 60 frames).



    Reutiliza los frames ya generados por el preprocesador o los extrae con ffmpeg.



    """



    if not video_path.is_file():



        return []



    carpeta_base = preprocessed_dir / video_path.stem



    carpeta_pre = carpeta_base / "frames"



    carpeta_gemini = carpeta_base / "frames_gemini"



    duracion_s = obtener_duracion_video_s(video_path)



    # 1) Reutilizar frames si ya existen de una corrida previa



    existentes = sorted(carpeta_pre.glob("frame_*.jpg")) if carpeta_pre.is_dir() else []



    if existentes:



        n = len(existentes)



        dur = duracion_s or float(n * 1.5)



        frames: list[dict[str, Any]] = []



        for idx, img_path in enumerate(existentes, start=1):



            ts = round(dur * (idx - 0.5) / n, 2)



            frames.append(



                {



                    "index": idx,



                    "path": img_path,



                    "timestamp_s": ts,



                    "timestamp_fmt": _formatear_mmss(ts),



                }



            )



        return frames



    # 2) Reutilizar cache de frames_gemini si ya fue extraído



    meta_path = carpeta_gemini / "frames_meta.json"



    if carpeta_gemini.is_dir() and meta_path.is_file():



        try:



            meta = json.loads(meta_path.read_text(encoding="utf-8"))



            cached_frames = []



            for item in meta.get("frames", []):



                p = Path(item["path"])



                if p.is_file():



                    cached_frames.append({**item, "path": p})



            if cached_frames:



                return cached_frames



        except (OSError, json.JSONDecodeError, KeyError):



            pass



    # 3) Extraer frames cada 1-2 segundos con ffmpeg



    if duracion_s <= 0:



        return []



    carpeta_gemini.mkdir(parents=True, exist_ok=True)



    intervalo = 1.0 if duracion_s <= 30 else (1.5 if duracion_s <= 75 else 2.0)



    n_frames = min(MAX_FRAMES_GEMINI, max(4, int(round(duracion_s / intervalo))))



    tiempos = [round(duracion_s * (i + 0.5) / n_frames, 3) for i in range(n_frames)]



    extraidos: list[dict[str, Any]] = []



    for idx, t in enumerate(tiempos, start=1):



        dst = carpeta_gemini / f"frame_{idx:04d}.jpg"



        cmd = [



            FFMPEG_BIN,



            "-hide_banner",



            "-loglevel",



            "error",



            "-y",



            "-ss",



            f"{t:.3f}",



            "-i",



            str(video_path),



            "-frames:v",



            "1",



            "-vf",



            "scale=360:-2",



            "-q:v",



            "4",



            str(dst),



        ]



        try:



            res = subprocess.run(cmd, capture_output=True, timeout=30, check=False)



            if res.returncode == 0 and dst.is_file():



                extraidos.append(



                    {



                        "index": idx,



                        "path": dst,



                        "timestamp_s": t,



                        "timestamp_fmt": _formatear_mmss(t),



                    }



                )



        except (OSError, subprocess.TimeoutExpired):



            break



    if extraidos:



        serializable = [{**f, "path": str(f["path"])} for f in extraidos]



        meta_path.write_text(



            json.dumps({"duration_s": duracion_s, "frames": serializable}, ensure_ascii=False, indent=2),



            encoding="utf-8",



        )



    return extraidos



def asociar_encuadre_a_frame(timestamp_s: float, planos: list[dict[str, Any]]) -> str:



    """Busca qué plano cubre `timestamp_s` para etiquetar el tipo de plano en la grilla."""



    for p in planos:



        ini = _parsear_mmss(str(p.get("inicio") or ""))



        fin = _parsear_mmss(str(p.get("fin") or ""))



        if ini >= 0 and fin >= ini and ini <= timestamp_s <= fin:



            return str(p.get("encuadre") or "Plano")



    return "Por analizar"



def copiar_al_portapapeles(texto: str) -> bool:



    """Copia `texto` al portapapeles de Windows usando PowerShell Set-Clipboard / clip."""



    try:



        proc = subprocess.run(



            ["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value ([Console]::In.ReadToEnd())"],



            input=texto,



            text=True,



            encoding="utf-8",



            capture_output=True,



            timeout=5,



            check=False,



        )



        if proc.returncode == 0:



            return True



    except (OSError, subprocess.TimeoutExpired):



        pass



    try:



        proc = subprocess.run(



            ["clip"],



            input=texto.encode("utf-16le"),



            capture_output=True,



            timeout=5,



            check=False,



        )



        return proc.returncode == 0



    except (OSError, subprocess.TimeoutExpired):



        return False



def limpiar_y_parsear_json_gemini(texto: str) -> FichaMaestraGemini:



    """



    Limpia bloques Markdown (```json ... ```) si existen, parsea el JSON



    y valida la ficha de Gemini contra `FichaMaestraGemini`.



    """



    limpio = (texto or "").strip()



    if not limpio:



        raise ValueError("El campo está vacío. Pega el JSON devuelto por Gemini.")



    if limpio.startswith("```"):



        limpio = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", limpio)



        limpio = re.sub(r"\s*```$", "", limpio).strip()



    try:



        data = json.loads(limpio)



    except json.JSONDecodeError as exc:



        raise ValueError(f"JSON inválido en la línea {exc.lineno}, columna {exc.colno}: {exc.msg}") from exc



    if not isinstance(data, dict):



        raise ValueError("El JSON raíz debe ser un objeto con las claves de la ficha maestra.")



    # Normalizar variantes menores de rol / hook_categoria antes de validar



    hook_cat = str(data.get("hook_categoria") or "").strip().lower()



    if hook_cat in HOOK_CATEGORIAS_VALIDAS:



        data["hook_categoria"] = hook_cat



    for p in data.get("personajes") or []:



        if isinstance(p, dict) and isinstance(p.get("rol"), str):



            rol = p["rol"].strip().lower()



            if rol in ROLES_VALIDOS:



                p["rol"] = rol



    try:



        return FichaMaestraGemini.model_validate(data)



    except ValidationError as exc:



        errores = "; ".join(



            f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}"



            for err in exc.errors()[:5]



        )



        raise ValueError(f"La ficha JSON no cumple el esquema del SPEC: {errores}") from exc



# ---------------------------------------------------------------------------



# Unificación de ficha maestra y generación de 3 versiones (1 llamado JSON)



# ---------------------------------------------------------------------------



def construir_ficha_desde_pipeline(



    run_id: str,



    datos_bd: dict[str, Any],



    cp: dict[str, Any],



    duracion_s: int,



) -> dict[str, Any]:



    """Convierte la salida del pipeline Ollama (`main.py run`) al esquema de ficha maestra."""



    esq = cp.get("esqueleto") or {}



    tesis = str(



        datos_bd.get("tesis_central")



        or esq.get("tesis_central")



        or "Historia adaptada del video de referencia"



    )



    hook_texto = str(datos_bd.get("hook_texto") or esq.get("hook_texto") or "")



    hook_cat = str(datos_bd.get("hook_categoria") or esq.get("hook_categoria") or "conflicto")



    if hook_cat not in HOOK_CATEGORIAS_VALIDAS:



        hook_cat = "conflicto"



    cta_texto = str(datos_bd.get("cta_texto") or esq.get("cta_texto") or "ninguno")



    personajes = []



    for idx, p in enumerate(cp.get("personajes") or [], start=1):



        personajes.append(



            {



                "id": p.get("id_personaje") or f"P{idx}",



                "nombre": p.get("nombre") or f"Personaje {idx}",



                "rol": "protagonista" if idx == 1 else "secundario",



                "descripcion_visual": p.get("descripcion") or "",



                "vestuario": p.get("vestuario") or "",



            }



        )



    bloques = esq.get("bloques") or []



    planos = []



    acum = 0



    for idx, b in enumerate(bloques, start=1):



        dur_b = int(b.get("duracion_s") or 6)



        planos.append(



            {



                "id": idx,



                "inicio": _formatear_mmss(acum),



                "fin": _formatear_mmss(acum + dur_b),



                "accion": str(b.get("texto_es") or b.get("tipo") or ""),



                "encuadre": "plano medio",



                "angulo": "frontal",



                "movimiento": "fija",



                "escenario": "Escenario principal",



                "iluminacion": "natural",



            }



        )



        acum += dur_b



    return {



        "idioma": "es-419",



        "duracion_s": int(datos_bd.get("duracion_objetivo_s") or duracion_s or DURACION_DEFAULT_S),



        "total_planos": len(planos),



        "tesis_central": tesis,



        "hook_texto": hook_texto,



        "hook_categoria": hook_cat,



        "cta_texto": cta_texto,



        "guion_completo_es": str(datos_bd.get("guion_completo_es") or ""),



        "personajes": personajes,



        "audio_timeline": [],



        "planos": planos,



        "run_id": run_id,



    }



def _ollama_chat_con_timeout(kwargs: dict[str, Any], timeout_s: int = OLLAMA_TIMEOUT_S) -> Any:



    """Ejecuta `ollama.chat` en un hilo con timeout para no colgar la UI."""



    resultado: list[Any] = [None]



    excepcion: list[Optional[Exception]] = [None]



    def _run() -> None:



        try:



            resultado[0] = ollama.chat(**kwargs)



        except Exception as exc:  # noqa: BLE001



            excepcion[0] = exc



    hilo = threading.Thread(target=_run, daemon=True)



    hilo.start()



    hilo.join(timeout=timeout_s)



    if hilo.is_alive():



        raise TimeoutError(f"Ollama superó el tiempo límite de {timeout_s}s.")



    if excepcion[0] is not None:



        raise excepcion[0]



    return resultado[0]



def _normalizar_version_dict(



    raw: dict[str, Any],



    idx: int,



    tesis_base: str,



    angulo_default: str,



    motor: str,



) -> dict[str, Any]:



    """Normaliza y valida una versión generada por LLM al esquema exacto del SPEC."""



    personajes_norm: list[dict[str, str]] = []



    for p_idx, p in enumerate(raw.get("personajes") or [], start=1):



        if not isinstance(p, dict):



            continue



        rol = str(p.get("rol") or "secundario").strip().lower()



        if rol not in ROLES_VALIDOS:



            rol = "protagonista" if p_idx == 1 else "secundario"



        nombre = str(p.get("nombre") or f"Personaje {p_idx}").strip()



        rasgo = str(p.get("rasgo_visual") or "rasgo distintivo del estilo elegido").strip()



        desc = str(p.get("descripcion_completa") or f"{nombre}, {rasgo}").strip()



        personajes_norm.append(



            {



                "id": str(p.get("id") or f"P{p_idx}").strip(),



                "nombre": nombre,



                "rol": rol,



                "rasgo_visual": rasgo,



                "descripcion_completa": desc,



            }



        )



    if not personajes_norm:



        personajes_norm.append(



            {



                "id": "P1",



                "nombre": "Protagonista",



                "rol": "protagonista",



                "rasgo_visual": "personaje principal del estilo elegido",



                "descripcion_completa": "Protagonista adaptado al estilo visual seleccionado.",



            }



        )



    hook_cat = str(raw.get("hook_categoria") or "conflicto").strip().lower()



    if hook_cat not in HOOK_CATEGORIAS_VALIDAS:



        hook_cat = "conflicto"



    candidato = {



        "id": idx,



        "titulo": str(raw.get("titulo") or f"Versión {idx}").strip(),



        "angulo": str(raw.get("angulo") or angulo_default).strip(),



        "source": motor if motor in ("ollama", "gemini", "manual") else "ollama",



        "personajes": personajes_norm,



        "sinopsis": str(raw.get("sinopsis") or "").strip(),



        "gancho_final": str(raw.get("gancho_final") or "?Qué suceder? después?").strip(),



        "tesis_central": tesis_base.strip() or str(raw.get("tesis_central") or "").strip(),



        "hook_categoria": hook_cat,



    }



    validado = VersionHistoria.model_validate(candidato)



    return validado.model_dump()



def _construir_prompt_3_versiones(



    ficha_maestra: dict[str, Any],



    estilo_data: Optional[dict[str, Any]],



    excluded_angles: list[str],



    modo: Optional[str] = None,



) -> list[dict[str, str]]:



    """Arma el prompt para que el LLM genere 3 ángulos con la misma tesis en 1 llamado."""



    tesis = str(ficha_maestra.get("tesis_central") or "Historia viral original")



    hook = str(ficha_maestra.get("hook_texto") or "")



    guion = str(ficha_maestra.get("guion_completo_es") or "")[:900]



    personajes_resumen = "\n".join(



        f"- {p.get('id', 'Pé')}: {p.get('nombre', '')} ({p.get('rol', 'personaje')}): "



        f"{p.get('descripcion_visual', p.get('descripcion', ''))[:160]}"



        for p in (ficha_maestra.get("personajes") or [])[:6]



    )



    planos_resumen = "\n".join(



        f"- {pl.get('inicio', '')}-{pl.get('fin', '')}: {pl.get('accion', '')[:120]}"



        for pl in (ficha_maestra.get("planos") or [])[:8]



    )



    estilo_nombre = (estilo_data or {}).get("nombre") or "Estilo elegido"



    estilo_prompt = (estilo_data or {}).get("style_prompt") or (estilo_data or {}).get("descripcion") or ""



    custom_notas = (estilo_data or {}).get("custom_notas") or ""



    if custom_notas:



        estilo_prompt = f"{estilo_prompt} {custom_notas}".strip()



    excluidos_txt = (



        "\nNO repitas ni recicles ninguno de estos títulos o giros previos:\n- "



        + "\n- ".join(excluded_angles)



        if excluded_angles



        else ""



    )



    modo_nota = {



        "remake": (



            "REGLA ABSOLUTA: La historia emocional del video de referencia debe permanecer INTACTA ??????? "



            "los mismos eventos, el mismo arco emocional, el mismo conflicto y resolución. "



            "El estilo visual SOLO cambia el ASPECTO de los personajes y escenarios (humanos ??????? criaturas del estilo, "



            "hospitales ??????? equivalentes del mundo del estilo), NUNCA la trama ni la tesis. "



            "Ejemplo: si un niño tiene cáncer y motociclistas lo apoyan, en estilo 'animales marinos' "



            "sería un pez pequeño con una aleta herida y rayas tatuadas que lo apoyan — misma emoción, otro aspecto."



        ),



        "segunda_parte": (



            "Continúa la historia DESPU????S de los eventos del video de referencia. "



            "Mantén exactamente los mismos personajes (con su aspecto en el estilo elegido) y la continuidad emocional. "



            "El estilo visual cambia solo el aspecto, no la esencia de los personajes."



        ),



        "nueva_historia": (



            "Desarrolla una historia original inspirada en la tesis y el hook del video. "



            "Los personajes se ven según el estilo elegido, pero la trama es original y coherente."



        ),



    }.get(str(modo or ""), "Adapta el aspecto visual al estilo elegido sin cambiar la trama ni la tesis.")



    sistema = (



        "Eres un showrunner experto en guiones virales cortos para TikTok en español.\n"



        "Debes devolver ÚNICAMENTE un JSON válido con 3 versiones distintas (version_1, version_2, version_3) "



        "que compartan EXACTAMENTE la misma tesis_central, pero cada una ataque un ángulo narrativo distinto:\n"



        "- version_1: Adaptación fiel/dramática ??????? preserva el arco emocional del video base aplicando el estilo visual.\n"



        "- version_2: Giro del mecanismo ??????? el MISMO conflicto pero con el objeto o mecanismo clave reemplazado "



        "(el estilo visual sigue igual, solo cambia un elemento de la trama).\n"



        "- version_3: Cambio de regla central ??????? el mismo conflicto con una condición diferente: '?qué pasa si...?'.\n\n"



        "REGLA DE ORO: El estilo visual cambia C????MO SE VEN los personajes y escenarios, NUNCA la historia emocional.\n"



        "Reglas adicionales:\n"



        "1. Personajes: mantén el rol y la relación emocional del video; aplica el estilo solo al aspecto (rasgo_visual).\n"



        "2. Cada `sinopsis` debe ser un párrafo vívido en español con la misma tensión emocional del video original.\n"



        "3. `gancho_final` debe ser una pregunta o cliffhanger que refleje el conflicto real del video.\n"



        "4. `tesis_central` debe ser IDÉNTICA a la tesis indicada — cópiala exactamente.\n"



        f"{excluidos_txt}"



    )



    usuario = (



        f"Instrucción de modo: {modo_nota}\n\n"



        f"Estilo visual elegido: {estilo_nombre}\n"



        f"Reglas de aspecto del estilo (aplica SOLO a la apariencia, no a la trama): {estilo_prompt}\n\n"



        f"TESIS CENTRAL (copia exacta obligatoria en las 3 versiones): {tesis}\n"



        f"Hook del video original: {hook}\n\n"



        f"Personajes del video (mantén su rol y relación, cambia solo el aspecto al estilo):\n"



        f"{personajes_resumen or '(2-3 personajes con roles claros)'}\n\n"



        f"Eventos clave del video (arco emocional a preservar):\n"



        f"{planos_resumen or guion or '(historia basada en la tesis y el hook)'}\n\n"



        "Genera version_1, version_2 y version_3 en un solo JSON. "



        "Cada versión debe sentirse como el mismo video pero contado desde un ángulo distinto."



    )



    return [



        {"role": "system", "content": sistema},



        {"role": "user", "content": usuario},



    ]



def generar_3_versiones_ollama(



    ficha_maestra: dict[str, Any],



    estilo_data: Optional[dict[str, Any]],



    excluded_angles: Optional[list[str]] = None,



    motor: str = "ollama",



    modo: Optional[str] = None,



    chat_fn: Optional[Callable[..., Any]] = None,



) -> list[dict[str, Any]]:



    """Genera 3 versiones vía orquestador LLM (Groq -> Gemini -> Ollama)."""



    # Intentar con el orquestador si no se fuerza un chat_fn de test



    if chat_fn is None:



        try:



            from llm import orchestrator as _orch



            from llm.steps import build_historia_request as _build_hist



            _req = _build_hist(



                ficha=ficha_maestra,



                estilo_data=estilo_data or {},



                excluded_angles=list(excluded_angles or []),



                modo=str(modo or "nueva_historia"),



                provider="groq",  # schema para Groq (el orquestador maneja la cadena)



            )



            _resp = _orch.call("historia", _req, ficha=ficha_maestra)



            parsed = _resp.parsed_json or {}



            versiones_raw = [parsed.get(f"version_{i}") for i in (1, 2, 3)]



            if all(isinstance(v, dict) for v in versiones_raw):



                tesis_base = str(ficha_maestra.get("tesis_central") or "")



                angulos_default = [



                    "Adaptación fiel/dramática",



                    "Giro del mecanismo",



                    "Cambio de regla central",



                ]



                return [



                    _normalizar_version_dict(



                        item, idx=i,



                        tesis_base=tesis_base,



                        angulo_default=angulos_default[i - 1],



                        motor=_resp.provider,



                    )



                    for i, item in enumerate(versiones_raw, start=1)



                    if isinstance(item, dict)



                ]



        except Exception as _orch_err:  # noqa: BLE001



            import logging



            raise RuntimeError(f"Orquestador historia: {type(_orch_err).__name__}: {_orch_err}") from _orch_err



    """



    Genera 3 versiones de historia (misma tesis, 3 ángulos distintos) en un solo llamado JSON



    usando Ollama `qwen3:4b`.



    """



    excluidos = list(excluded_angles or [])



    tesis_base = str(ficha_maestra.get("tesis_central") or "Historia viral para TikTok")



    mensajes = _construir_prompt_3_versiones(ficha_maestra, estilo_data, excluidos, modo=modo)



    angulos_default = (



        "Adaptación fiel al concepto original con el estilo elegido",



        "Giro del mecanismo: cambia el objeto o detonante clave de la trama",



        "Cambio de regla o prueba central: ?qué pasa si se invierte la regla?",



    )



    ultimo_error: Optional[Exception] = None



    for intento in range(1, OLLAMA_MAX_RETRIES + 1):



        kwargs = {



            "model": OLLAMA_MODEL_MAIN,



            "messages": mensajes,



            "format": SCHEMA_3_VERSIONES_OLLAMA,



            "options": {"temperature": 0.35},



            "keep_alive": OLLAMA_KEEPALIVE_S,



        }



        try:



            resp = chat_fn(**kwargs) if chat_fn is not None else _ollama_chat_con_timeout(kwargs)



            contenido = (



                resp["message"]["content"]



                if isinstance(resp, dict)



                else resp.message.content



            )



            crudo = json.loads(contenido)



            if isinstance(crudo, dict) and isinstance(crudo.get("versiones"), list):



                lista_raw = crudo["versiones"][:3]



            else:



                lista_raw = [



                    crudo["version_1"],



                    crudo["version_2"],



                    crudo["version_3"],



                ]



            if len(lista_raw) != 3:



                raise ValueError(f"Se esperaban 3 versiones y llegaron {len(lista_raw)}")



            return [



                _normalizar_version_dict(



                    item,



                    idx=i,



                    tesis_base=tesis_base,



                    angulo_default=angulos_default[i - 1],



                    motor=motor,



                )



                for i, item in enumerate(lista_raw, start=1)



            ]



        except Exception as exc:  # noqa: BLE001



            ultimo_error = exc



            if intento < OLLAMA_MAX_RETRIES:



                time.sleep(0.5)



    raise RuntimeError(f"No se pudieron generar las 3 versiones con Ollama: {ultimo_error}")



def sintetizar_versiones_base_desde_ficha(



    ficha_maestra: dict[str, Any],



    estilo_data: Optional[dict[str, Any]],



    motor: str = "gemini",



) -> list[dict[str, Any]]:



    """



    Plan de contingencia cuando Ollama no responde tras validar la ficha de Gemini:



    construye 3 versiones iniciales estructuradas a partir de la ficha maestra y el estilo



    para que el usuario no pierda su trabajo y pueda editar o regenerar.



    """



    tesis = str(ficha_maestra.get("tesis_central") or "Historia principal del video")



    hook_cat = str(ficha_maestra.get("hook_categoria") or "conflicto")



    if hook_cat not in HOOK_CATEGORIAS_VALIDAS:



        hook_cat = "conflicto"



    estilo_nombre = str((estilo_data or {}).get("nombre") or "estilo elegido")



    estilo_prompt = str((estilo_data or {}).get("style_prompt") or "estética visual consistente")



    personajes_base = []



    for i, p in enumerate(ficha_maestra.get("personajes") or [], start=1):



        desc_vis = str(p.get("descripcion_visual") or p.get("descripcion") or "personaje expresivo")



        vest = str(p.get("vestuario") or "").strip()



        personajes_base.append(



            {



                "id": str(p.get("id") or f"P{i}"),



                "nombre": str(p.get("nombre") or f"Personaje {i}"),



                "rol": str(p.get("rol") or ("protagonista" if i == 1 else "secundario")),



                "rasgo_visual": f"{desc_vis[:60]} ({estilo_nombre})",



                "descripcion_completa": f"{estilo_nombre}. {desc_vis}. {vest}. {estilo_prompt}".strip(),



            }



        )



    if not personajes_base:



        personajes_base.append(



            {



                "id": "P1",



                "nombre": "Protagonista",



                "rol": "protagonista",



                "rasgo_visual": f"diseño {estilo_nombre}",



                "descripcion_completa": f"Personaje principal en estilo {estilo_nombre}. {estilo_prompt}",



            }



        )



    planos = ficha_maestra.get("planos") or []



    resumen_accion = " ".join(str(pl.get("accion") or "") for pl in planos[:3]).strip()



    if not resumen_accion:



        resumen_accion = str(ficha_maestra.get("hook_texto") or tesis)



    plantillas = [



        (



            1,



            f"Adaptación fiel → {estilo_nombre}",



            "Adaptación fiel al video original con el estilo elegido",



            f"En estética {estilo_nombre}, la historia sigue fielmente el conflicto central: {resumen_accion}. Todo escala hacia una revelación inesperada ligada a la idea central.",



            "¿Podrán enfrentar la verdad antes de que termine el tiempo?",



        ),



        (



            2,



            f"Giro del mecanismo → {estilo_nombre}",



            "Giro del mecanismo: cambia el objeto o detonante clave de la trama",



            f"Con estética {estilo_nombre}, el detonante de '{tesis}' cambia por un objeto imprevisto que obliga a los personajes a improvisar sobre la marcha.",



            "?Y si ese cambio revela un secreto mucho mayor?",



        ),



        (



            3,



            f"Cambio de regla → {estilo_nombre}",



            "Cambio de regla o prueba central: ?qué pasa si se invierte la situación?",



            f"En el universo de {estilo_nombre}, se invierte la regla principal: ahora quien tenía el control queda en evidencia frente a todos.",



            "?Qué harías t? si las reglas cambiaran en el último segundo?",



        ),



    ]



    return [



        VersionHistoria(



            id=vid,



            titulo=titulo,



            angulo=angulo,



            source=motor if motor in ("ollama", "gemini", "manual") else "gemini",



            personajes=[PersonajeVersion(**p) for p in personajes_base],



            sinopsis=sinopsis,



            gancho_final=gancho,



            tesis_central=tesis,



            hook_categoria=hook_cat,  # type: ignore[arg-type]



        ).model_dump()



        for vid, titulo, angulo, sinopsis, gancho in plantillas



    ]



# ---------------------------------------------------------------------------



# Barra de progreso superior (8 pasos + Inicio)



# ---------------------------------------------------------------------------



def _render_barra_progreso(proyecto: dict[str, Any]) -> None:



    """



    Barra superior con los pasos del flujo:



    - Paso actual en azul



    - Completados en verde (??????)



    - Bloqueados en gris



    """



    paso_actual = proyecto.get("paso_actual") or "inicio"



    completos = set(proyecto.get("pasos_completos") or [])



    cols = st.columns(len(PASOS_FLUJO))



    for col, paso in zip(cols, PASOS_FLUJO):



        pid = paso["id"]



        es_actual = pid == paso_actual



        es_completo = pid in completos and validar_paso_completo(proyecto, pid)



        desbloqueado = paso_desbloqueado(proyecto, pid)



        if es_actual:



            borde = "#2563EB"



            fondo = "rgba(37, 99, 235, 0.14)"



            color_txt = "#2563EB"



            estado_txt = "?????? Actual" if es_completo else "?????? Actual"



        elif es_completo:



            borde = "#16A34A"



            fondo = "rgba(22, 163, 74, 0.13)"



            color_txt = "#16A34A"



            estado_txt = "?????? Listo"



        elif desbloqueado:



            borde = "#60A5FA"



            fondo = "rgba(96, 165, 250, 0.08)"



            color_txt = "#3B82F6"



            estado_txt = "Disponible"



        else:



            borde = "rgba(156, 163, 175, 0.45)"



            fondo = "rgba(156, 163, 175, 0.08)"



            color_txt = "#6B7280"



            estado_txt = "???????? Bloqueado"



        with col:



            st.markdown(



                f"""



                <div style="border:2px solid {borde}; background:{fondo}; border-radius:10px; padding:6px 4px; text-align:center; margin-bottom:4px;">



                    <div style="font-size:12px;font-weight:700;color:{color_txt};white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">



                        {html.escape(paso['corto'])}



                    </div>



                    <div style="font-size:11px;color:{color_txt};margin-top:2px;">



                        {estado_txt}



                    </div>



                </div>



                """,



                unsafe_allow_html=True,



            )



            if st.button(



                "Ir" if not es_actual else "Aquí",



                key=f"nav_paso_{pid}",



                disabled=(not desbloqueado or es_actual),



                use_container_width=True,



                type="primary" if es_actual else "secondary",



                help=paso["nombre"],



            ):



                proyecto["paso_actual"] = pid



                guardar_sesion_proyecto(proyecto)



                st.rerun()



    st.divider()



# ---------------------------------------------------------------------------



# Sidebar: estado y reanudación de sesión



# ---------------------------------------------------------------------------



def _limpiar_claves_ui_sesion() -> None:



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



def _render_sidebar(proyecto: dict[str, Any]) -> None:



    with st.sidebar:



        st.header("Proyecto actual")



        st.caption(f"Sesión: `{proyecto['session_id']}`")



        st.write(f"**Modo:** {proyecto.get('modo') or '???????'}")



        st.write(f"**Estilo:** {proyecto.get('estilo_id') or '???????'}")



        st.write(f"**Motor:** {proyecto.get('motor') or 'ollama'}")



        if proyecto.get("video_referencia"):



            st.write(f"**Video:** `{Path(proyecto['video_referencia']).name}`")



        if proyecto.get("run_id"):



            st.write(f"**Run ID:** `{proyecto['run_id']}`")



        if st.button("????? Nuevo proyecto", use_container_width=True):



            nuevo = crear_proyecto_nuevo()



            st.session_state["proyecto"] = nuevo



            _limpiar_claves_ui_sesion()



            guardar_sesion_proyecto(nuevo)



            st.rerun()



        st.divider()



        st.caption("??? RAM de Ollama")



        if st.button("Liberar RAM (descargar bge-m3)", use_container_width=True, key="btn_liberar_bge"):



            try:



                import urllib.request, json as _json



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



        st.subheader("Reanudar sesión")



        sesiones = listar_sesiones_guardadas()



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



            if st.button("???????? Cargar sesión", use_container_width=True):



                cargada = cargar_sesion_proyecto(elegida)



                if cargada is not None:



                    _sincronizar_pasos_completos(cargada)



                    st.session_state["proyecto"] = cargada



                    _limpiar_claves_ui_sesion()



                    st.rerun()



                else:



                    st.error("No se pudo leer el archivo JSON de esa sesión.")



# ---------------------------------------------------------------------------



# Paso 0 ??????? Inicio



# ---------------------------------------------------------------------------



def _seleccionar_video_en_tarjeta(modo: str, key_prefix: str, proyecto: dict[str, Any]) -> Optional[str]:



    """Renderiza uploader + selector opcional de video existente para Remake / Segunda parte."""



    video_subido = st.file_uploader(



        "Sube video (.mp4, .mov, .webm)",



        type=VIDEO_EXTENSIONS,



        key=f"{key_prefix}_uploader",



    )



    if video_subido is not None:



        guardado = _guardar_upload_si_cambia(



            video_subido,



            get_input_videos_dir(),



            cache_key=f"upload_cache_{key_prefix}",



        )



        return str(guardado)



    existentes = listar_videos_disponibles()



    if existentes:



        nombres = ["(Ninguno seleccionado)"] + [p.name for p in existentes]



        actual_name = (



            Path(proyecto["video_referencia"]).name



            if proyecto.get("video_referencia") and proyecto.get("modo") == modo



            else "(Ninguno seleccionado)"



        )



        idx_default = nombres.index(actual_name) if actual_name in nombres else 0



        elegido = st.selectbox(



            "O usa un video ya guardado",



            options=nombres,



            index=idx_default,



            key=f"{key_prefix}_existente",



        )



        if elegido != "(Ninguno seleccionado)":



            return str(get_input_videos_dir() / elegido)



    if proyecto.get("modo") == modo and proyecto.get("video_referencia"):



        return str(proyecto["video_referencia"])



    return None



def _render_paso_0_inicio(proyecto: dict[str, Any]) -> None:



    st.header("Paso 0 ??????? Inicio")



    st.write("Elige cómo quieres iniciar tu nuevo video para TikTok:")



    col1, col2, col3 = st.columns(3)



    # Tarjeta 1: Nueva historia



    with col1:



        info = MODOS_INFO["nueva_historia"]



        es_activo = proyecto.get("modo") == "nueva_historia"



        with st.container(border=True):



            st.subheader(f"{info['icono']} {info['titulo']}")



            st.write(info["descripcion"])



            st.caption(f"Requisito: **{info['requiere']}**")



            if es_activo:



                st.success("Modo seleccionado actualmente")



            idea = st.text_area(



                "Tu idea inicial (opcional)",



                value=str(proyecto.get("idea_inicial") or ""),



                placeholder="Ej. Una zanahoria descubre que su vecino es espía...",



                height=95,



                key="paso0_idea_inicial",



            )



            if st.button(



                "Elegir Nueva historia",



                key="btn_modo_nueva_historia",



                type="primary" if es_activo else "secondary",



                use_container_width=True,



            ):



                proyecto["modo"] = "nueva_historia"



                proyecto["idea_inicial"] = idea.strip()



                marcar_paso_completo(proyecto, "inicio")



                proyecto["paso_actual"] = "estilo"



                guardar_sesion_proyecto(proyecto)



                st.rerun()



    # Tarjeta 2: Remake



    with col2:



        info = MODOS_INFO["remake"]



        es_activo = proyecto.get("modo") == "remake"



        with st.container(border=True):



            st.subheader(f"{info['icono']} {info['titulo']}")



            st.write(info["descripcion"])



            st.caption(f"Requisito: **{info['requiere']}**")



            if es_activo:



                st.success("Modo seleccionado actualmente")



            video_remake = _seleccionar_video_en_tarjeta("remake", "paso0_remake", proyecto)



            if video_remake:



                st.info(f"Video listo: `{Path(video_remake).name}`")



            if st.button(



                "Elegir Remake",



                key="btn_modo_remake",



                type="primary" if es_activo else "secondary",



                use_container_width=True,



            ):



                proyecto["modo"] = "remake"



                if video_remake:



                    proyecto["video_referencia"] = video_remake



                    marcar_paso_completo(proyecto, "inicio")



                    proyecto["paso_actual"] = "estilo"



                    guardar_sesion_proyecto(proyecto)



                    st.rerun()



                else:



                    proyecto["video_referencia"] = None



                    marcar_paso_completo(proyecto, "inicio")



                    guardar_sesion_proyecto(proyecto)



                    st.warning("Sube o selecciona un video de referencia para avanzar al Paso 1.")



    # Tarjeta 3: Segunda parte



    with col3:



        info = MODOS_INFO["segunda_parte"]



        es_activo = proyecto.get("modo") == "segunda_parte"



        with st.container(border=True):



            st.subheader(f"{info['icono']} {info['titulo']}")



            st.write(info["descripcion"])



            st.caption(f"Requisito: **{info['requiere']}**")



            if es_activo:



                st.success("Modo seleccionado actualmente")



            video_parte2 = _seleccionar_video_en_tarjeta("segunda_parte", "paso0_parte2", proyecto)



            if video_parte2:



                st.info(f"Video listo: `{Path(video_parte2).name}`")



            if st.button(



                "Elegir Segunda parte",



                key="btn_modo_segunda_parte",



                type="primary" if es_activo else "secondary",



                use_container_width=True,



            ):



                proyecto["modo"] = "segunda_parte"



                if video_parte2:



                    proyecto["video_referencia"] = video_parte2



                    marcar_paso_completo(proyecto, "inicio")



                    proyecto["paso_actual"] = "estilo"



                    guardar_sesion_proyecto(proyecto)



                    st.rerun()



                else:



                    proyecto["video_referencia"] = None



                    marcar_paso_completo(proyecto, "inicio")



                    guardar_sesion_proyecto(proyecto)



                    st.warning("Sube o selecciona el video de la primera parte para avanzar al Paso 1.")



    if validar_paso_completo(proyecto, "inicio"):



        st.divider()



        # --- Idioma ---



        st.markdown("### ?En qué idioma quieres tu TikTok ")



        st.caption("Diélogos, voces y publicación. El video original puede estar en cualquier idioma.")



        IDIOMAS_V2 = {



            "es-419": ("????????????", "Español",  "🤔 ¡Neta, en serio? ?Ese es MI pastel! ?"),



            "en-US":  ("????????????", "Inglés",   "😂 Bro, for real? That's MY cake! ?"),



            "fr-FR":  ("????????????", "Francés",  "😅 T'es sérieux, là ? C'est mon gâteau ! ?"),



            "de-DE":  ("????????????", "Alemán",   "? Alter, echt jetzt? Das ist MEIN Kuchen! ?"),



        }



        idioma_actual = proyecto.get("idioma") or "es-419"



        cols_idioma = st.columns(len(IDIOMAS_V2))



        for col, (codigo, (bandera, nombre, frase)) in zip(cols_idioma, IDIOMAS_V2.items()):



            elegido = idioma_actual == codigo



            borde = "#2563EB" if elegido else "rgba(156,163,175,0.4)"



            fondo = "rgba(37,99,235,0.1)" if elegido else "transparent"



            with col:



                st.markdown(



                    f"""<div style="border:2px solid {borde};background:{fondo};border-radius:10px;



                    padding:10px 6px;text-align:center;margin-bottom:4px;">



                    <div style="font-size:28px">{bandera}</div>



                    <div style="font-weight:700;font-size:14px">{nombre}</div>



                    <div style="font-size:11px;opacity:0.75;font-style:italic">{frase}</div>



                    {"<div style='color:#2563EB;font-weight:700;font-size:12px;margin-top:4px'>?????? ELEGIDO</div>" if elegido else ""}



                    </div>""",



                    unsafe_allow_html=True,



                )



                if st.button("Elegir" if not elegido else "??????", key=f"v2_idioma_{codigo}", use_container_width=True):



                    proyecto["idioma"] = codigo



                    guardar_sesion_proyecto(proyecto)



                    st.rerun()



        st.markdown("---")



        # --- Duración ---



        st.markdown("### ?Qué duración quieres para tus videos?")



        duracion_modo = proyecto.get("duracion_modo") or "largo"



        col_d1, col_d2 = st.columns(2)



        with col_d1:



            borde = "#2563EB" if duracion_modo == "largo" else "rgba(156,163,175,0.4)"



            fondo = "rgba(37,99,235,0.1)" if duracion_modo == "largo" else "transparent"



            st.markdown(



                f"""<div style="border:2px solid {borde};background:{fondo};border-radius:10px;padding:14px;">



                <span style="background:#374151;color:#FFF;border-radius:6px;padding:2px 8px;font-size:11px;font-weight:700">M???S DE 1 MIN</span>



                <div style="font-size:17px;font-weight:700;margin-top:8px">Videos de más de 1 min</div>



                <div style="font-size:13px;margin-top:4px;opacity:0.8">66 a 90 segundos por parte, 8 a 12 escenas. El formato clásico.</div>



                </div>""",



                unsafe_allow_html=True,



            )



            if st.button("Elegir más de 1 min", key="v2_dur_largo", use_container_width=True,



                         type="primary" if duracion_modo == "largo" else "secondary"):



                proyecto["duracion_modo"] = "largo"



                proyecto["duracion_s"] = 72



                guardar_sesion_proyecto(proyecto)



                st.rerun()



        with col_d2:



            borde = "#2563EB" if duracion_modo == "corto" else "rgba(156,163,175,0.4)"



            fondo = "rgba(37,99,235,0.1)" if duracion_modo == "corto" else "transparent"



            st.markdown(



                f"""<div style="border:2px solid {borde};background:{fondo};border-radius:10px;padding:14px;">



                <span style="background:#92400E;color:#FFF;border-radius:6px;padding:2px 8px;font-size:11px;font-weight:700">MENOS DE 10K</span>



                <div style="font-size:17px;font-weight:700;margin-top:8px">Menos de 10K: video de ~40 seg</div>



                <div style="font-size:13px;margin-top:4px;opacity:0.8">Para cuentas de menos de 10 000 seguidores. 4 a 6 escenas.</div>



                </div>""",



                unsafe_allow_html=True,



            )



            if st.button("Elegir menos de 10K", key="v2_dur_corto", use_container_width=True,



                         type="primary" if duracion_modo == "corto" else "secondary"):



                proyecto["duracion_modo"] = "corto"



                proyecto["duracion_s"] = 40



                guardar_sesion_proyecto(proyecto)



                st.rerun()



        st.markdown("---")



        if st.button("Continuar a Paso 1: Estilo ???????", type="primary", key="paso0_continuar"):



            proyecto["paso_actual"] = "estilo"



            guardar_sesion_proyecto(proyecto)



            st.rerun()



# ---------------------------------------------------------------------------



# Paso 1 ??????? Estilo



# ---------------------------------------------------------------------------



def _mostrar_modal_estilo(estilos_regulares: list[dict[str, Any]], proyecto: dict[str, Any]) -> None:



    """Modal interactivo con imagen grande, descripción técnica, chips y Anterior/Siguiente."""



    @st.dialog("Detalle del estilo visual", width="large")



    def _dialog() -> None:



        total = len(estilos_regulares)



        if total == 0:



            st.warning("No hay estilos disponibles en el catálogo.")



            return



        idx = int(st.session_state.get("estilo_modal_idx", 0)) % total



        estilo = estilos_regulares[idx]



        col_head, col_pos = st.columns([4, 1])



        with col_head:



            st.subheader(estilo["nombre"])



            st.caption(f"Categoría: **{estilo.get('categoria', '')}**")



        with col_pos:



            st.markdown(



                f"<div style='text-align:right;font-weight:700;padding-top:12px;'>{idx + 1} / {total}</div>",



                unsafe_allow_html=True,



            )



        _render_preview_estilo(estilo, altura_px=250)



        st.markdown("**Descripción**")



        st.write(estilo.get("descripcion") or "???????")



        ideal = estilo.get("ideal_para") or []



        if ideal:



            st.markdown("**Ideal para:**")



            st.markdown(_render_chips_html(ideal, acento="#2563EB"), unsafe_allow_html=True)



        st.markdown("**Descripción técnica (`style_prompt`)**")



        st.code(str(estilo.get("style_prompt") or "???????"), language="text")



        if estilo.get("negative_rules"):



            st.markdown("**Reglas negativas (`negative_rules`)**")



            st.code(str(estilo["negative_rules"]), language="text")



        st.divider()



        col_prev, col_choose, col_next = st.columns([1, 2, 1])



        def _anterior() -> None:



            st.session_state["estilo_modal_idx"] = (idx - 1) % total



        def _siguiente() -> None:



            st.session_state["estilo_modal_idx"] = (idx + 1) % total



        with col_prev:



            st.button(



                "⬅ Anterior",



                key="modal_estilo_anterior",



                on_click=_anterior,



                use_container_width=True,



            )



        with col_next:



            st.button(



                "Siguiente ➡",



                key="modal_estilo_siguiente",



                on_click=_siguiente,



                use_container_width=True,



            )



        with col_choose:



            if st.button(



                "✓ Elegir este estilo",



                key="modal_estilo_elegir",



                type="primary",



                use_container_width=True,



            ):



                proyecto["estilo_id"] = estilo["id"]



                proyecto["estilo_custom_imagen"] = None



                proyecto["estilo_data"] = estilo



                marcar_paso_completo(proyecto, "estilo")



                proyecto["paso_actual"] = "historia"



                guardar_sesion_proyecto(proyecto)



                st.rerun()



    _dialog()



def _render_paso_1_estilo(proyecto: dict[str, Any]) -> None:



    st.header("Paso 1 ??????? Estilo visual")



    st.write("Explora el catálogo agrupado por categoría, inspecciona cada estilo en detalle o sube el tuyo.")



    catalogo = cargar_catalogo_estilos()



    if not catalogo:



        st.error(f"No se encontró el catálogo de estilos en `{ESTILOS_CATALOGO_PATH}`.")



        return



    estilos_regulares = aplanar_estilos_regulares(catalogo)



    indice_por_id = {est["id"]: i for i, est in enumerate(estilos_regulares)}



    if proyecto.get("estilo_id") and proyecto.get("estilo_data"):



        est_sel = proyecto["estilo_data"]



        st.success(f"Estilo seleccionado actualmente: **{est_sel.get('nombre', proyecto['estilo_id'])}**")



    for cat in catalogo:



        regulares_cat = [



            e for e in (cat.get("estilos") or [])



            if isinstance(e, dict) and not e.get("requiere_imagen")



        ]



        if not regulares_cat:



            continue



        st.subheader(str(cat.get("categoria") or "Estilos"))



        if cat.get("descripcion_categoria"):



            st.caption(str(cat["descripcion_categoria"]))



        for inicio_fila in range(0, len(regulares_cat), 3):



            fila = regulares_cat[inicio_fila : inicio_fila + 3]



            cols = st.columns(3)



            for col, est in zip(cols, fila):



                est_view = dict(est)



                est_view["categoria"] = str(cat.get("categoria") or "")



                es_elegido = proyecto.get("estilo_id") == est["id"]



                with col:



                    with st.container(border=True):



                        _render_preview_estilo(est_view, altura_px=135)



                        titulo_card = f"**{est['nombre']}**"



                        if es_elegido:



                            titulo_card += " ??????"



                        st.markdown(titulo_card)



                        st.caption(str(est.get("descripcion") or ""))



                        ideal = est.get("ideal_para") or []



                        if ideal:



                            st.markdown(



                                _render_chips_html(ideal, acento="#2563EB"),



                                unsafe_allow_html=True,



                            )



                        if st.button(



                            "??????? Ver estilo",



                            key=f"btn_ver_estilo_{est['id']}",



                            type="primary" if es_elegido else "secondary",



                            use_container_width=True,



                        ):



                            st.session_state["estilo_modal_idx"] = indice_por_id.get(est["id"], 0)



                            _mostrar_modal_estilo(estilos_regulares, proyecto)



    # Tarjeta especial al final de la rejilla: "Tu propio estilo"



    st.divider()



    custom_info = obtener_estilo_personalizado(catalogo)



    es_custom_elegido = proyecto.get("estilo_id") == "estilo_propio"



    st.subheader("Personalizado")



    with st.container(border=True):



        col_izq, col_der = st.columns([2, 1])



        with col_izq:



            st.markdown(f"### ????????? {custom_info['nombre']}" + (" ??????" if es_custom_elegido else ""))



            st.write(custom_info.get("descripcion") or "")



            st.markdown(



                _render_chips_html(custom_info.get("ideal_para") or ["cualquier generó"], acento="#8B5CF6"),



                unsafe_allow_html=True,



            )



            img_subida = st.file_uploader(



                "Sube una imagen de referencia para tu propio estilo (.png, .jpg, .jpeg, .webp)",



                type=IMAGE_EXTENSIONS,



                key="uploader_estilo_propio",



            )



            ruta_custom: Optional[str] = proyecto.get("estilo_custom_imagen")



            if img_subida is not None:



                nombre_unico = f"{proyecto['session_id']}_{Path(img_subida.name).name}"



                guardada = _guardar_upload_si_cambia(



                    img_subida,



                    CUSTOM_STYLES_DIR,



                    cache_key="upload_cache_estilo_custom",



                    nombre_override=nombre_unico,



                )



                ruta_custom = str(guardada)



                if proyecto.get("estilo_custom_imagen") != ruta_custom:



                    proyecto["estilo_custom_imagen"] = ruta_custom



                    guardar_sesion_proyecto(proyecto)



            notas_custom = st.text_input(



                "Descripción breve opcional del estilo (?til para el generador de historias)",



                value=str(proyecto.get("estilo_custom_notas") or ""),



                placeholder="Ej. Ilustración acuarela pastel con bordes dorados",



                key="input_estilo_custom_notas",



            )



        with col_der:



            if ruta_custom and Path(ruta_custom).is_file():



                st.image(ruta_custom, caption="Imagen de referencia cargada", use_column_width=True)



            else:



                _render_preview_estilo(custom_info, altura_px=165)



        if st.button(



            "?????? Elegir Tu propio estilo",



            key="btn_elegir_estilo_propio",



            disabled=not bool(ruta_custom),



            type="primary" if es_custom_elegido else "secondary",



        ):



            custom_data = dict(custom_info)



            custom_data["custom_notas"] = notas_custom.strip()



            custom_data["style_prompt"] = (



                notas_custom.strip()



                or "Custom visual style extracted from user reference image"



            )



            proyecto["estilo_id"] = "estilo_propio"



            proyecto["estilo_custom_imagen"] = ruta_custom



            proyecto["estilo_custom_notas"] = notas_custom.strip()



            proyecto["estilo_data"] = custom_data



            marcar_paso_completo(proyecto, "estilo")



            proyecto["paso_actual"] = "historia"



            guardar_sesion_proyecto(proyecto)



            st.rerun()



    if validar_paso_completo(proyecto, "estilo"):



        st.divider()



        if st.button("Continuar a Paso 2: Historia ???????", type="primary", key="paso1_continuar"):



            proyecto["paso_actual"] = "historia"



            guardar_sesion_proyecto(proyecto)



            st.rerun()



# ---------------------------------------------------------------------------



# Paso 2 ??????? Historia (Tab Ollama, Tab Gemini, Grid 2????2 + Crear mi historia)



# ---------------------------------------------------------------------------



def _elegir_estilo_narrativo_default(proyecto: dict[str, Any]) -> int:



    ideal = [str(x).upper() for x in ((proyecto.get("estilo_data") or {}).get("ideal_para") or [])]



    for tag in ideal:



        if tag in ESTILOS_NARRATIVOS:



            return ESTILOS_NARRATIVOS.index(tag)



    return ESTILOS_NARRATIVOS.index("HISTORIA")



def _render_tab_ollama(proyecto: dict[str, Any]) -> None:



    st.subheader("Modo Ollama (gratis, local)")



    st.caption(



        "Ejecuta el pipeline local (`main.py run`) para extraer contexto y luego genera "



        "3 versiones con distintos ángulos en un único llamado JSON a `qwen3:4b`."



    )



    video_subido = st.file_uploader(



        "Sube un video (.mp4, .mov, .webm)",



        type=VIDEO_EXTENSIONS,



        key="ollama_uploader_video",



    )



    ruta_video: Optional[Path] = None



    if video_subido is not None:



        ruta_video = _guardar_upload_si_cambia(



            video_subido,



            get_input_videos_dir(),



            cache_key="upload_cache_ollama_video",



        )



        if proyecto.get("video_referencia") != str(ruta_video):



            proyecto["video_referencia"] = str(ruta_video)



            guardar_sesion_proyecto(proyecto)



        st.success(f"Video guardado en `{ruta_video}`")



    elif proyecto.get("video_referencia"):



        candidato = Path(str(proyecto["video_referencia"]))



        if candidato.is_file():



            ruta_video = candidato



            st.info(f"Usando video de referencia del proyecto: `{ruta_video.name}`")



    col1, col2 = st.columns(2)



    with col1:



        duracion = st.slider(



            "Duración objetivo (s)",



            min_value=DURACION_MIN_S,



            max_value=DURACION_MAX_S,



            value=DURACION_DEFAULT_S,



            key="ollama_duracion_slider",



        )



        estilo_narrativo = st.selectbox(



            "Estilo narrativo del guion",



            options=ESTILOS_NARRATIVOS,



            index=_elegir_estilo_narrativo_default(proyecto),



            key="ollama_estilo_selectbox",



        )



    with col2:



        tesis_input = st.text_input(



            "Tesis o idea central (opcional)",



            value=str(proyecto.get("idea_inicial") or ""),



            placeholder="Deja vacío para que el pipeline la infiera",



            key="ollama_tesis_input",



        )



        plan = st.radio(



            "Plan de extracción visual",



            options=list(PLAN_OPCIONES.keys()),



            format_func=lambda k: PLAN_OPCIONES[k],



            index=0,



            horizontal=True,



            key="ollama_plan_radio",



        )



    corriendo = bool(st.session_state.get("pipeline_corriendo", False))



    col_btn1, col_btn2 = st.columns([2, 2])



    with col_btn1:



        generar_video = st.button(



            "????? Generar",



            type="primary",



            disabled=(ruta_video is None or corriendo),



            key="btn_ollama_generar",



            use_container_width=True,



        )



    with col_btn2:



        generar_solo_idea = False



        if proyecto.get("modo") == "nueva_historia":



            generar_solo_idea = st.button(



                "???? Generar 3 versiones desde idea (sin video)",



                disabled=(not tesis_input.strip() or corriendo),



                key="btn_ollama_solo_idea",



                use_container_width=True,



            )



    if generar_video and ruta_video is not None:



        st.session_state["pipeline_corriendo"] = True



        cmd = construir_comando_run(



            video_path=ruta_video,



            duracion=duracion,



            estilo=estilo_narrativo,



            plan=plan,



            tesis=tesis_input,



        )



        ok, run_id, _logs = _ejecutar_pipeline_en_ui(cmd)



        st.session_state["pipeline_corriendo"] = False



        if not ok or not run_id:



            st.error("El pipeline Ollama falló o no devolvió un `run_id`. Revisa el log arriba.")



            return



        datos_bd = obtener_resultado_bd(run_id)



        cp = leer_checkpoint(run_id)



        ficha = construir_ficha_desde_pipeline(run_id, datos_bd, cp, duracion)



        proyecto["motor"] = "ollama"



        proyecto["run_id"] = run_id



        proyecto["ficha_maestra"] = ficha



        proyecto["l7a_titulos"] = cp.get("titulos") or {}



        with st.spinner("Generando 3 versiones de historia (3 ángulos distintos) en un llamado JSON?????"):



            try:



                versiones = generar_3_versiones_ollama(



                    ficha_maestra=ficha,



                    estilo_data=proyecto.get("estilo_data"),



                    excluded_angles=proyecto.get("excluded_angles") or [],



                    motor="ollama",



                    modo=proyecto.get("modo"),



                )



                proyecto["versiones_generadas"] = versiones



                guardar_sesion_proyecto(proyecto)



                st.success("?3 versiones generadas correctamente!")



                st.rerun()



            except Exception as exc:  # noqa: BLE001



                guardar_sesion_proyecto(proyecto)



                st.error(f"El pipeline terminó (`run_id={run_id}`), pero falló la generación de las 3 versiones: {exc}")



    if generar_solo_idea and tesis_input.strip():



        ficha_idea = {



            "idioma": "es-419",



            "duracion_s": duracion,



            "total_planos": 0,



            "tesis_central": tesis_input.strip(),



            "hook_texto": tesis_input.strip(),



            "hook_categoria": "conflicto",



            "cta_texto": "Sígueme para la siguiente parte",



            "personajes": [],



            "audio_timeline": [],



            "planos": [],



        }



        proyecto["motor"] = "ollama"



        proyecto["idea_inicial"] = tesis_input.strip()



        proyecto["ficha_maestra"] = ficha_idea



        with st.spinner("Generando 3 versiones de historia desde tu idea?????"):



            try:



                versiones = generar_3_versiones_ollama(



                    ficha_maestra=ficha_idea,



                    estilo_data=proyecto.get("estilo_data"),



                    excluded_angles=proyecto.get("excluded_angles") or [],



                    motor="ollama",



                    modo=proyecto.get("modo"),



                )



                proyecto["versiones_generadas"] = versiones



                guardar_sesion_proyecto(proyecto)



                st.rerun()



            except Exception as exc:  # noqa: BLE001



                st.error(f"Error al generar versiones con Ollama: {exc}")



    # Atajo opcional para reutilizar un run completado existente en BD



    runs_previos = obtener_historial_runs(limit=8)



    if runs_previos:



        with st.expander("Reutilizar un run completado existente (opcional)"):



            opciones = {



                r["run_id"]: f"{r['run_id']} → {r['estilo']} → {r['duracion_s']}s → {r['created_at']}"



                for r in runs_previos



            }



            rid_elegido = st.selectbox(



                "Runs completados en viral.db",



                options=list(opciones.keys()),



                format_func=lambda rid: opciones[rid],



                key="ollama_select_run_previo",



            )



            if st.button("Cargar run y generar 3 versiones", key="btn_cargar_run_previo"):



                datos_bd = obtener_resultado_bd(rid_elegido)



                cp = leer_checkpoint(rid_elegido)



                ficha = construir_ficha_desde_pipeline(rid_elegido, datos_bd, cp, duracion)



                proyecto["motor"] = "ollama"



                proyecto["run_id"] = rid_elegido



                proyecto["ficha_maestra"] = ficha



                proyecto["l7a_titulos"] = cp.get("titulos") or {}



                with st.spinner("Generando 3 versiones desde el run seleccionado?????"):



                    try:



                        proyecto["versiones_generadas"] = generar_3_versiones_ollama(



                            ficha_maestra=ficha,



                            estilo_data=proyecto.get("estilo_data"),



                            excluded_angles=proyecto.get("excluded_angles") or [],



                            motor="ollama",



                            modo=proyecto.get("modo"),



                        )



                        guardar_sesion_proyecto(proyecto)



                        st.rerun()



                    except Exception as exc:  # noqa: BLE001



                        st.error(f"Error al generar versiones: {exc}")



def _render_tab_gemini(proyecto: dict[str, Any]) -> None:



    st.subheader("Modo Gemini (más preciso, anélisis visual por frames)")



    st.caption(



        "Revisa los micro-fotogramas del video, copia el prompt de extracción, ejecútalo en Gemini "



        "adjuntando el video y pega el JSON resultante (editable antes de continuar)."



    )



    video_gemini = st.file_uploader(



        "Sube o cambia el video para extraer frames (.mp4, .mov, .webm)",



        type=VIDEO_EXTENSIONS,



        key="gemini_uploader_video",



    )



    ruta_video: Optional[Path] = None



    if video_gemini is not None:



        ruta_video = _guardar_upload_si_cambia(



            video_gemini,



            get_input_videos_dir(),



            cache_key="upload_cache_gemini_video",



        )



        if proyecto.get("video_referencia") != str(ruta_video):



            proyecto["video_referencia"] = str(ruta_video)



            guardar_sesion_proyecto(proyecto)



    elif proyecto.get("video_referencia"):



        candidato = Path(str(proyecto["video_referencia"]))



        if candidato.is_file():



            ruta_video = candidato



    # Paso B1: Grilla de frames



    st.markdown("#### 1. Grilla de micro-fotogramas del video")



    if ruta_video is None:



        st.info("Sube un video para visualizar la grilla de frames (cada 1-2 segundos).")



    else:



        with st.spinner(f"Cargando micro-fotogramas de `{ruta_video.name}`?????"):



            frames = obtener_o_extraer_frames(ruta_video)



        if not frames:



            st.warning("No se pudieron extraer frames del video con ffmpeg.")



        else:



            planos_actuales = (proyecto.get("ficha_maestra") or {}).get("planos") or []



            st.caption(f"{len(frames)} frames detectados en `{ruta_video.name}`")



            with st.expander(f"Ver grilla completa ({len(frames)} frames)", expanded=True):



                n_cols = 5



                for inicio in range(0, len(frames), n_cols):



                    fila = frames[inicio : inicio + n_cols]



                    cols = st.columns(n_cols)



                    for col, fr in zip(cols, fila):



                        tipo_plano = asociar_encuadre_a_frame(fr["timestamp_s"], planos_actuales)



                        etiqueta = f"#{fr['index']:02d} → {fr['timestamp_fmt']} → {tipo_plano}"



                        with col:



                            st.image(str(fr["path"]), caption=etiqueta, use_column_width=True)



    # Paso B2: Prompt + Copiar + Textarea JSON + Continuar



    st.markdown("#### 2. Prompt de extracción para Gemini")



    col_copy, col_hint = st.columns([1, 3])



    with col_copy:



        if st.button("???????? Copiar prompt", key="btn_copiar_prompt_gemini", use_container_width=True):



            copiar_al_portapapeles(GEMINI_EXTRACTION_PROMPT)



            st.session_state["prompt_gemini_copiado"] = True



    with col_hint:



        if st.session_state.get("prompt_gemini_copiado"):



            st.success("Prompt copiado al portapapeles. Pégalo en Gemini junto con tu video.")



        else:



            st.caption("Copia el prompt, adjunta el video en Gemini Pro/Thinking y pega el JSON abajo.")



    with st.expander("Ver prompt completo de extracción (SPEC)", expanded=False):



        st.code(GEMINI_EXTRACTION_PROMPT, language="text")



    st.markdown("#### 3. Pega y revisa la ficha JSON de Gemini")



    valor_inicial = ""



    if proyecto.get("ficha_maestra") and proyecto.get("motor") == "gemini":



        valor_inicial = json.dumps(proyecto["ficha_maestra"], indent=2, ensure_ascii=False)



    ficha_texto = st.text_area(



        "Ficha JSON de Gemini (editable para corregir nombres, diálogos o planos)",



        value=valor_inicial,



        height=260,



        placeholder='{\n  "idioma": "es-419",\n  "duracion_s": 60,\n  "total_planos": 8,\n  ...\n}',



        key="gemini_ficha_textarea",



    )



    if st.button("Continuar", type="primary", key="btn_gemini_continuar"):



        try:



            ficha_validada = limpiar_y_parsear_json_gemini(ficha_texto)



        except ValueError as exc:



            st.error(str(exc))



            return



        ficha_dict = ficha_validada.model_dump()



        proyecto["motor"] = "gemini"



        proyecto["ficha_maestra"] = ficha_dict



        st.info(



            "???? Generando 3 versiones (Groq -> Gemini -> Ollama). "



            "Si se queda colgado más de 2 minutos, libera RAM desde el sidebar ??????? **??? Liberar RAM de Ollama**."



        )



        with st.spinner("Generando 3 versiones adaptadas a tu estilo desde la ficha de Gemini?????"):



            try:



                versiones = generar_3_versiones_ollama(



                    ficha_maestra=ficha_dict,



                    estilo_data=proyecto.get("estilo_data"),



                    excluded_angles=proyecto.get("excluded_angles") or [],



                    motor="gemini",



                    modo=proyecto.get("modo"),



                )



            except Exception as exc:  # noqa: BLE001



                st.warning(



                    f"Ollama no respondi? para enriquecer las 3 variaciones ({exc}). "



                    "Se generaron 3 propuestas base directamente desde tu ficha de Gemini."



                )



                versiones = sintetizar_versiones_base_desde_ficha(



                    ficha_dict,



                    proyecto.get("estilo_data"),



                    motor="gemini",



                )



        proyecto["versiones_generadas"] = versiones



        guardar_sesion_proyecto(proyecto)



        st.success("Ficha de Gemini validada correctamente.")



        st.rerun()



def _render_editor_historia_manual(proyecto: dict[str, Any]) -> None:



    """Modo editable para la tarjeta 4 ('Crear mi historia')."""



    st.divider()



    st.subheader("???????? Crear mi historia (edición manual)")



    versiones = proyecto.get("versiones_generadas") or []



    ficha = proyecto.get("ficha_maestra") or {}



    fuentes: dict[str, dict[str, Any]] = {}



    for v in versiones:



        fuentes[f"v{v['id']}"] = {



            "label": f"Partir de Versión {v['id']}: {v['titulo']}",



            "data": v,



        }



    fuentes["base"] = {



        "label": "Partir desde cero / ficha base",



        "data": {



            "titulo": "Mi historia personalizada",



            "angulo": "Versión creada manualmente por el autor",



            "tesis_central": ficha.get("tesis_central") or proyecto.get("idea_inicial") or "",



            "hook_categoria": ficha.get("hook_categoria") or "conflicto",



            "sinopsis": ficha.get("hook_texto") or "",



            "gancho_final": "?Qué pasar? al final?",



            "personajes": [



                {



                    "id": p.get("id") or f"P{idx}",



                    "nombre": p.get("nombre") or f"Personaje {idx}",



                    "rol": p.get("rol") or "protagonista",



                    "rasgo_visual": p.get("descripcion_visual") or p.get("descripcion") or "rasgo principal",



                    "descripcion_completa": p.get("descripcion_visual") or p.get("descripcion") or "",



                }



                for idx, p in enumerate(ficha.get("personajes") or [], start=1)



            ],



        },



    }



    plantilla_key = st.selectbox(



        "Base inicial para editar",



        options=list(fuentes.keys()),



        format_func=lambda k: fuentes[k]["label"],



        key="manual_base_select",



    )



    base_data = fuentes[plantilla_key]["data"]



    with st.form("form_crear_mi_historia"):



        titulo = st.text_input("Título de tu historia", value=str(base_data.get("titulo") or ""))



        angulo = st.text_input("??ángulo narrativo", value=str(base_data.get("angulo") or "Versión manual"))



        tesis = st.text_input("Tesis central", value=str(base_data.get("tesis_central") or ""))



        hook_cat_actual = str(base_data.get("hook_categoria") or "conflicto")



        idx_hook = (



            HOOK_CATEGORIAS_VALIDAS.index(hook_cat_actual)



            if hook_cat_actual in HOOK_CATEGORIAS_VALIDAS



            else 2



        )



        hook_categoria = st.selectbox(



            "Categoría de hook",



            options=HOOK_CATEGORIAS_VALIDAS,



            index=idx_hook,



        )



        sinopsis = st.text_area(



            "Sinopsis completa",



            value=str(base_data.get("sinopsis") or ""),



            height=130,



        )



        gancho_final = st.text_input(



            "Gancho final / cierre de tensión",



            value=str(base_data.get("gancho_final") or ""),



        )



        personajes_texto = st.text_area(



            "Personajes (una línea por personaje: Nombre | Rol | Rasgo visual)",



            value="\n".join(



                f"{p.get('nombre', '')} | {p.get('rol', 'protagonista')} | {p.get('rasgo_visual', '')}"



                for p in (base_data.get("personajes") or [])



            )



            or "Protagonista | protagonista | rasgo visual principal",



            height=100,



        )



        guardar_manual = st.form_submit_button("?????? Guardar mi historia", type="primary")



    if guardar_manual:



        personajes_editados: list[dict[str, str]] = []



        for idx, linea in enumerate(personajes_texto.splitlines(), start=1):



            limpia = linea.strip()



            if not limpia:



                continue



            partes = [pt.strip() for pt in limpia.split("|")]



            nombre_p = partes[0] if len(partes) > 0 and partes[0] else f"Personaje {idx}"



            rol_p = partes[1] if len(partes) > 1 and partes[1] else "protagonista"



            rasgo_p = partes[2] if len(partes) > 2 and partes[2] else "rasgo distintivo"



            personajes_editados.append(



                {



                    "id": f"P{idx}",



                    "nombre": nombre_p,



                    "rol": rol_p,



                    "rasgo_visual": rasgo_p,



                    "descripcion_completa": f"{nombre_p} ({rol_p}): {rasgo_p}",



                }



            )



        try:



            version_manual = VersionHistoria(



                id=4,



                titulo=titulo.strip(),



                angulo=angulo.strip(),



                source="manual",



                personajes=[PersonajeVersion(**p) for p in personajes_editados],



                sinopsis=sinopsis.strip(),



                gancho_final=gancho_final.strip(),



                tesis_central=tesis.strip(),



                hook_categoria=hook_categoria,  # type: ignore[arg-type]



            ).model_dump()



        except ValidationError as exc:



            st.error(f"Completa todos los campos requeridos de tu historia: {exc.errors()[0]['msg']}")



            return



        proyecto["version_elegida"] = version_manual



        proyecto["tesis_editada"] = version_manual["tesis_central"]



        marcar_paso_completo(proyecto, "historia")



        guardar_sesion_proyecto(proyecto)



        st.session_state["modo_historia_manual"] = False



        st.success("Tu historia personalizada ha sido guardada.")



        st.rerun()



def _render_grid_versiones_historia(proyecto: dict[str, Any]) -> None:



    """Grid 2????2 compartido: 3 versiones generadas + tarjeta 'Crear mi historia'."""



    versiones = proyecto.get("versiones_generadas") or []



    if not versiones:



        return



    st.divider()



    motor = str(proyecto.get("motor") or "ollama").upper()



    st.subheader(f"Propuestas de historia (Motor: {motor})")



    elegida = proyecto.get("version_elegida") or {}



    elegida_id = elegida.get("id")



    elegida_titulo = elegida.get("titulo")



    elegida_source = elegida.get("source")



    # Grid 2x2: tarjetas 1, 2 arriba; tarjeta 3 y "Crear mi historia" abajo



    fila1 = st.columns(2)



    fila2 = st.columns(2)



    celdas = [fila1[0], fila1[1], fila2[0], fila2[1]]



    for idx in range(3):



        if idx >= len(versiones):



            continue



        v = versiones[idx]



        es_elegida = (



            elegida_id == v.get("id")



            and elegida_titulo == v.get("titulo")



            and elegida_source != "manual"



        )



        with celdas[idx]:



            with st.container(border=True):



                st.markdown(



                    f"#### Versión {v['id']}: {v['titulo']}" + (" ??????" if es_elegida else "")



                )



                st.caption(f"??ángulo: **{v['angulo']}** ? Hook: `{v.get('hook_categoria', 'conflicto')}`")



                chips_personajes = [



                    f"{p.get('nombre', '')} → {p.get('rol', '')} → {p.get('rasgo_visual', '')}"



                    for p in (v.get("personajes") or [])



                ]



                if chips_personajes:



                    st.markdown("**Personajes:**")



                    st.markdown(



                        _render_chips_html(chips_personajes, acento="#10B981"),



                        unsafe_allow_html=True,



                    )



                st.markdown("**Sinopsis**")



                st.write(v.get("sinopsis") or "")



                st.markdown(f"**Gancho final:** _{v.get('gancho_final') or ''}_")



                st.caption(f"Tesis: {v.get('tesis_central') or ''}")



                if st.button(



                    "✓ Elegir esta versión",



                    key=f"btn_elegir_version_{v['id']}",



                    type="primary" if es_elegida else "secondary",



                    use_container_width=True,



                ):



                    proyecto["version_elegida"] = v



                    proyecto["tesis_editada"] = str(v.get("tesis_central") or "")



                    marcar_paso_completo(proyecto, "historia")



                    guardar_sesion_proyecto(proyecto)



                    st.session_state["modo_historia_manual"] = False



                    st.rerun()



    # Tarjeta 4: Crear mi historia



    with celdas[3]:



        es_manual_elegida = elegida_source == "manual"



        with st.container(border=True):



            st.markdown("#### Versión 4: Crear mi historia" + (" ✏" if es_manual_elegida else ""))



            st.caption("Edición manual completa")



            st.write(



                "Parte de la historia base o de cualquiera de las 3 propuestas y edita "



                "manualmente el título, los personajes, la tesis, la sinopsis y el gancho."



            )



            if es_manual_elegida and elegida.get("sinopsis"):



                st.info(f"Versión manual guardada: **{elegida.get('titulo')}**")



            if st.button(



                "✏️ Crear mi historia",



                key="btn_abrir_crear_historia",



                type="primary" if es_manual_elegida else "secondary",



                use_container_width=True,



            ):



                st.session_state["modo_historia_manual"] = True



    if st.session_state.get("modo_historia_manual"):



        _render_editor_historia_manual(proyecto)



    # Botón inferior: Generar otras 3 versiones



    st.write("")



    if st.button("🔄 Generar otras 3 versiones", key="btn_regenerar_3_versiones", use_container_width=True):



        ficha = proyecto.get("ficha_maestra")



        if not isinstance(ficha, dict):



            st.error("No hay una ficha maestra activa para regenerar.")



            return



        excluidos = list(proyecto.get("excluded_angles") or [])



        for v in versiones:



            tit = str(v.get("titulo") or "").strip()



            if tit and tit not in excluidos:



                excluidos.append(tit)



        proyecto["excluded_angles"] = excluidos



        with st.spinner("Generando 3 versiones nuevas evitando ángulos anteriores?????"):



            try:



                nuevas = generar_3_versiones_ollama(



                    ficha_maestra=ficha,



                    estilo_data=proyecto.get("estilo_data"),



                    excluded_angles=excluidos,



                    motor=str(proyecto.get("motor") or "ollama"),



                    modo=proyecto.get("modo"),



                )



                proyecto["versiones_generadas"] = nuevas



                guardar_sesion_proyecto(proyecto)



                st.rerun()



            except Exception as exc:  # noqa: BLE001



                st.error(f"No se pudieron regenerar 3 versiones nuevas: {exc}")



def _render_paso_2_historia(proyecto: dict[str, Any]) -> None:



    st.header("Paso 2 ??????? Historia")



    estilo_nombre = (proyecto.get("estilo_data") or {}).get("nombre") or proyecto.get("estilo_id") or "🎬"



    modo_titulo = MODOS_INFO.get(str(proyecto.get("modo") or ""), {}).get("titulo", "???????")



    st.caption(f"Modo: **{modo_titulo}** • Estilo visual: **{estilo_nombre}**")



    # Tab default: Gemini solo si ya tiene ficha_maestra de Gemini; si no, siempre Ollama primero.



    _tab_default = (



        1



        if (proyecto.get("motor") == "gemini" and proyecto.get("ficha_maestra"))



        else 0



    )



    tab_ollama, tab_gemini = st.tabs(["?????? Ollama (gratis)", "???? Gemini (preciso)"])



    with tab_ollama:



        _render_tab_ollama(proyecto)



    with tab_gemini:



        _render_tab_gemini(proyecto)



    # Si el motor es gemini pero nunca se completó (sin ficha), mostrar aviso de rescate



    if proyecto.get("motor") == "gemini" and not proyecto.get("ficha_maestra"):



        st.info(



            "?????? Puedes usar **Ollama (gratis)** para generar las 3 versiones sin necesidad del JSON de Gemini. "



            "Cambia al tab Ollama y presiona **????? Generar**."



        )



    if proyecto.get("ficha_maestra") and not proyecto.get("versiones_generadas"):



        st.divider()



        st.warning(



            "Ya existe una ficha maestra guardada para este proyecto, pero aún no se generaron "



            "las 3 versiones de historia."



        )



        if st.button("???? Generar 3 versiones desde la ficha guardada", type="primary", key="btn_reintentar_3_versiones"):



            with st.spinner("Generando 3 versiones con Ollama?????"):



                try:



                    proyecto["versiones_generadas"] = generar_3_versiones_ollama(



                        ficha_maestra=proyecto["ficha_maestra"],



                        estilo_data=proyecto.get("estilo_data"),



                        excluded_angles=proyecto.get("excluded_angles") or [],



                        motor=str(proyecto.get("motor") or "ollama"),



                        modo=proyecto.get("modo"),



                    )



                    guardar_sesion_proyecto(proyecto)



                    st.rerun()



                except Exception as exc:  # noqa: BLE001



                    st.error(f"Error al generar las 3 versiones: {exc}")



    _render_grid_versiones_historia(proyecto)



    if validar_paso_completo(proyecto, "historia"):



        st.divider()



        elegida = proyecto["version_elegida"]



        st.success(f"Historia seleccionada: **{elegida['titulo']}** (tesis: {proyecto.get('tesis_editada', '')})")



        if st.button("Continuar a Paso 3: Desglose ???????", type="primary", key="paso2_continuar"):



            proyecto["paso_actual"] = "desglose"



            guardar_sesion_proyecto(proyecto)



            st.rerun()



# --- NUEVO PASO 3 ---



# Paso 3 ??????? Desglose escena por escena



# ---------------------------------------------------------------------------



SCHEMA_DESGLOSE: dict[str, Any] = {



    "type": "object",



    "properties": {



        "characters": {



            "type": "array",



            "items": {



                "type": "object",



                "properties": {



                    "id": {"type": "string"},



                    "nombre": {"type": "string"},



                    "rasgo": {"type": "string"},



                    "rol": {



                        "type": "string",



                        "enum": ["protagonista", "antagonista", "secundario", "narrador"],



                    },



                    "edad_aparente": {"type": "string"},



                },



                "required": ["id", "nombre", "rasgo", "rol", "edad_aparente"],



            },



        },



        "hooks": {



            "type": "array",



            "items": {



                "type": "object",



                "properties": {



                    "id": {"type": "string"},



                    "categoria": {"type": "string"},



                    "texto_preview": {"type": "string"},



                    "dialogues": {



                        "type": "array",



                        "items": {



                            "type": "object",



                            "properties": {



                                "character_id": {"type": "string"},



                                "text": {"type": "string"},



                            },



                            "required": ["character_id", "text"],



                        },



                    },



                },



                "required": ["id", "categoria", "texto_preview", "dialogues"],



            },



        },



        "scenes": {



            "type": "array",



            "items": {



                "type": "object",



                "properties": {



                    "id": {"type": "integer"},



                    "titulo": {"type": "string"},



                    "duration_sec": {"type": "integer"},



                    "characters_present": {"type": "array", "items": {"type": "string"}},



                    "action": {"type": "string"},



                    "encuadre": {"type": "string"},



                    "escenario": {"type": "string"},



                    "dialogues": {



                        "type": "array",



                        "items": {



                            "type": "object",



                            "properties": {



                                "character_id": {"type": "string"},



                                "text": {"type": "string"},



                            },



                            "required": ["character_id", "text"],



                        },



                    },



                },



                "required": [



                    "id",



                    "titulo",



                    "duration_sec",



                    "characters_present",



                    "action",



                    "encuadre",



                    "escenario",



                    "dialogues",



                ],



            },



        },



        "has_cta": {"type": "boolean"},



        "total_seconds": {"type": "integer"},



    },



    "required": ["characters", "hooks", "scenes", "has_cta", "total_seconds"],



}



def _limpiar_claves_widgets_prefijo(prefijo: str) -> None:



    """Elimina claves de widgets en `st.session_state` para refrescar su `value`."""



    for clave in list(st.session_state.keys()):



        if clave.startswith(prefijo):



            st.session_state.pop(clave, None)



def _normalizar_desglose(



    raw: dict[str, Any],



    version_elegida: Optional[dict[str, Any]] = None,



    selected_hook_id: Optional[str] = None,



) -> dict[str, Any]:



    """Normaliza la respuesta del LLM al contrato de `breakdown` del SPEC UI V2."""



    chars_raw = raw.get("characters") or []



    characters: list[dict[str, str]] = []



    for idx, ch in enumerate(chars_raw, start=1):



        if not isinstance(ch, dict):



            continue



        rol = str(ch.get("rol") or "secundario").strip().lower()



        if rol not in ROLES_VALIDOS:



            rol = "protagonista" if idx == 1 else "secundario"



        characters.append(



            {



                "id": str(ch.get("id") or f"P{idx}").strip(),



                "nombre": str(ch.get("nombre") or f"Personaje {idx}").strip(),



                "rasgo": str(ch.get("rasgo") or "rasgo distintivo").strip(),



                "rol": rol,



                "edad_aparente": str(ch.get("edad_aparente") or "25 años").strip(),



            }



        )



    if not characters and isinstance(version_elegida, dict):



        for idx, p in enumerate(version_elegida.get("personajes") or [], start=1):



            rol = str(p.get("rol") or "protagonista").strip().lower()



            if rol not in ROLES_VALIDOS:



                rol = "secundario"



            characters.append(



                {



                    "id": str(p.get("id") or f"P{idx}").strip(),



                    "nombre": str(p.get("nombre") or f"Personaje {idx}").strip(),



                    "rasgo": str(p.get("rasgo_visual") or "rasgo principal").strip(),



                    "rol": rol,



                    "edad_aparente": "25 años",



                }



            )



    char_default_id = characters[0]["id"] if characters else "P1"



    hooks: list[dict[str, Any]] = []



    cats_default = ("reproche/aviso", "pregunta/amenaza", "revelación/cuestión")



    for idx, hk in enumerate(raw.get("hooks") or [], start=1):



        if not isinstance(hk, dict):



            continue



        dlgs_hk: list[dict[str, str]] = []



        for d in hk.get("dialogues") or []:



            if isinstance(d, dict) and str(d.get("text") or "").strip():



                dlgs_hk.append(



                    {



                        "character_id": str(d.get("character_id") or char_default_id).strip(),



                        "text": str(d.get("text") or "").strip(),



                    }



                )



        preview = str(hk.get("texto_preview") or "").strip()



        if not dlgs_hk and preview:



            dlgs_hk = [{"character_id": char_default_id, "text": preview}]



        if not preview and dlgs_hk:



            preview = dlgs_hk[0]["text"]



        hooks.append(



            {



                "id": str(hk.get("id") or f"H{idx}").strip(),



                "categoria": str(



                    hk.get("categoria") or cats_default[(idx - 1) % len(cats_default)]



                ).strip(),



                "texto_preview": preview or f"Gancho {idx}",



                "dialogues": dlgs_hk,



            }



        )



    if not hooks:



        gancho = str((version_elegida or {}).get("gancho_final") or "?Qué está pasando aquí?")



        hooks = [



            {



                "id": "H1",



                "categoria": "reproche/aviso",



                "texto_preview": gancho,



                "dialogues": [{"character_id": char_default_id, "text": gancho}],



            },



            {



                "id": "H2",



                "categoria": "pregunta/amenaza",



                "texto_preview": "?Qué harías si te pasara justo hoy?",



                "dialogues": [



                    {"character_id": char_default_id, "text": "?Qué harías si te pasara justo hoy?"}



                ],



            },



            {



                "id": "H3",



                "categoria": "revelación/cuestión",



                "texto_preview": "Nadie esperaba lo que ocurrió después.",



                "dialogues": [



                    {"character_id": char_default_id, "text": "Nadie esperaba lo que ocurrió después."}



                ],



            },



        ]



    hook_ids = [h["id"] for h in hooks]



    hook_elegido_id = (



        selected_hook_id



        if selected_hook_id in hook_ids



        else (str(raw.get("selected_hook_id") or "") if str(raw.get("selected_hook_id") or "") in hook_ids else hooks[0]["id"])



    )



    scenes: list[dict[str, Any]] = []



    for idx, sc in enumerate(raw.get("scenes") or [], start=1):



        if not isinstance(sc, dict):



            continue



        try:



            dur = int(sc.get("duration_sec") or 8)



        except (TypeError, ValueError):



            dur = 8



        dur = max(4, min(15, dur))



        presentes = [str(x).strip() for x in (sc.get("characters_present") or []) if str(x).strip()]



        if not presentes:



            presentes = [char_default_id]



        dlgs = [



            {



                "character_id": str(d.get("character_id") or presentes[0]).strip(),



                "text": str(d.get("text") or "").strip(),



            }



            for d in (sc.get("dialogues") or [])



            if isinstance(d, dict)



        ]



        scenes.append(



            {



                "id": idx,



                "titulo": str(sc.get("titulo") or f"Escena {idx}").strip(),



                "duration_sec": dur,



                "characters_present": presentes,



                "action": str(sc.get("action") or "Acción en escena.").strip(),



                "encuadre": str(sc.get("encuadre") or "plano medio").strip(),



                "escenario": str(sc.get("escenario") or "Escenario principal").strip(),



                "dialogues": dlgs,



            }



        )



    if not scenes:



        hook_sel = next((h for h in hooks if h["id"] == hook_elegido_id), hooks[0])



        scenes = [



            {



                "id": 1,



                "titulo": "Apertura",



                "duration_sec": 8,



                "characters_present": [char_default_id],



                "action": str((version_elegida or {}).get("sinopsis") or "Inicio de la escena."),



                "encuadre": "primer plano",



                "escenario": "Escenario principal",



                "dialogues": copy.deepcopy(hook_sel["dialogues"]),



            }



        ]



    elif not scenes[0]["dialogues"]:



        hook_sel = next((h for h in hooks if h["id"] == hook_elegido_id), hooks[0])



        scenes[0]["dialogues"] = copy.deepcopy(hook_sel["dialogues"])



    total_sec = sum(s["duration_sec"] for s in scenes)



    seq_summary = " → ".join(f"Escena {s['id']}" for s in scenes)



    return {



        "characters": characters,



        "hooks": hooks,



        "selected_hook_id": hook_elegido_id,



        "scenes": scenes,



        "has_cta": bool(raw.get("has_cta", True)),



        "total_seconds": total_sec,



        "sequence_summary": seq_summary,



    }



def _construir_prompt_desglose(proyecto: dict[str, Any]) -> list[dict[str, str]]:



    """Construye los mensajes para generar el desglose completo con `qwen3:4b`."""



    version = proyecto.get("version_elegida") or {}



    estilo = proyecto.get("estilo_data") or {}



    ficha = proyecto.get("ficha_maestra") or {}



    idioma = str(proyecto.get("idioma") or "es-419")



    dur_modo = str(proyecto.get("duracion_modo") or "largo")



    dur_s = int(proyecto.get("duracion_s") or DURACION_DEFAULT_S)



    rango_escenas = "4 a 6 escenas" if dur_modo == "corto" else "8 a 12 escenas"



    personajes_txt = "\n".join(



        f"- {p.get('id', 'Pé')}: {p.get('nombre', '')} ({p.get('rol', '')}) ??????? {p.get('rasgo_visual', '')}"



        for p in (version.get("personajes") or [])



    )



    planos_ref = "\n".join(



        f"- Plano {pl.get('id', '?')} ({pl.get('encuadre', '')} → {pl.get('escenario', '')}): {pl.get('accion', '')[:120]}"



        for pl in (ficha.get("planos") or [])[:10]



    )



    sistema = (



        "Eres un director y guionista experto en videos virales cortos para TikTok.\n"



        "Genera el desglose completo escena por escena en un único JSON válido.\n"



        "Reglas estrictas:\n"



        f"1. Idioma de todos los textos y diálogos: {idioma}.\n"



        f"2. Duración objetivo: ~{dur_s}s ({rango_escenas}). Cada escena debe durar entre 4 y 15 segundos, "



        "proporcional al largo del diálogo y la acción.\n"



        "3. `action` debe ser concreto y observable: postura, gestos y qué mira cada personaje.\n"



        "4. `hooks`: genera exactamente 3 hooks alternativos para la Escena 1 con ángulos distintos "



        "(reproche/aviso, pregunta/amenaza, revelación/cuestión), con sus `dialogues`.\n"



        "5. `scenes[0]` debe usar los diálogos del primer hook (`H1`).\n"



        "6. Cada personaje en `characters` debe respetar el estilo visual elegido en `rasgo`."



    )



    usuario = (



        f"Estilo visual elegido: {estilo.get('nombre', 'Estilo')}\n"



        f"Reglas visuales: {estilo.get('style_prompt') or estilo.get('descripcion') or ''}\n\n"



        f"Historia elegida: {version.get('titulo', '')}\n"



        f"Tesis central: {proyecto.get('tesis_editada') or version.get('tesis_central', '')}\n"



        f"Sinopsis: {version.get('sinopsis', '')}\n"



        f"Gancho final: {version.get('gancho_final', '')}\n\n"



        f"Personajes base:\n{personajes_txt or '(define los personajes necesarios)'}\n\n"



        f"Referencia de planos previos:\n{planos_ref or '(sin planos previos, créalos desde la sinopsis)'}\n\n"



        "Devuelve el JSON con `characters`, `hooks`, `scenes`, `has_cta` y `total_seconds`."



    )



    return [



        {"role": "system", "content": sistema},



        {"role": "user", "content": usuario},



    ]



def generar_desglose_ollama(



    proyecto: dict[str, Any],



    chat_fn: Optional[Callable[..., Any]] = None,



) -> dict[str, Any]:



    """Genera el desglose vía orquestador LLM (Gemini -> Groq -> Ollama)."""



    if chat_fn is None:



        try:



            from llm import orchestrator as _orch



            from llm.steps import build_desglose_request as _build



            _req = _build(proyecto, provider="gemini")



            _resp = _orch.call(



                "desglose", _req,



                ficha=proyecto.get("ficha_maestra") or {},



                version=proyecto.get("version_elegida") or {},



            )



            if isinstance(_resp.parsed_json, dict) and _resp.parsed_json.get("scenes"):



                return _resp.parsed_json



        except Exception as _orch_err:  # noqa: BLE001



            import logging



            raise RuntimeError(f"Orquestador desglose: {type(_orch_err).__name__}: {_orch_err}") from _orch_err



    mensajes = _construir_prompt_desglose(proyecto)



    ultimo_error: Optional[Exception] = None



    for intento in range(1, OLLAMA_MAX_RETRIES + 1):



        kwargs = {



            "model": OLLAMA_MODEL_MAIN,



            "messages": mensajes,



            "format": SCHEMA_DESGLOSE,



            "options": {"temperature": 0.3},



            "keep_alive": OLLAMA_KEEPALIVE_S,



        }



        try:



            resp = chat_fn(**kwargs) if chat_fn is not None else _ollama_chat_con_timeout(kwargs)



            contenido = (



                resp["message"]["content"]



                if isinstance(resp, dict)



                else resp.message.content



            )



            crudo = json.loads(contenido)



            if not isinstance(crudo, dict):



                raise ValueError("El desglose devuelto no es un objeto JSON.")



            return _normalizar_desglose(crudo, version_elegida=proyecto.get("version_elegida"))



        except Exception as exc:  # noqa: BLE001



            ultimo_error = exc



            if intento < OLLAMA_MAX_RETRIES:



                time.sleep(0.5)



    raise RuntimeError(f"No se pudo generar el desglose con Ollama: {ultimo_error}")



def revisar_desglose_ollama(



    breakdown_actual: dict[str, Any],



    correcciones: str,



    proyecto: dict[str, Any],



    chat_fn: Optional[Callable[..., Any]] = None,



) -> dict[str, Any]:



    """Aplica una revisión parcial al desglose conservando intacto lo no mencionado."""



    estilo = proyecto.get("estilo_data") or {}



    sistema = (



        "Eres un script supervisor aplicando correcciones puntuales sobre un desglose existente.\n"



        "REGLA CR???TICA: realiza ÚNICAMENTE los cambios pedidos por el usuario y conserva "



        "INTACTOS todos los personajes, hooks, escenas, escenarios y diálogos que no fueron mencionados.\n"



        "Devuelve el JSON completo actualizado con `characters`, `hooks`, `scenes`, `has_cta` y `total_seconds`."



    )



    usuario = (



        f"Estilo visual: {estilo.get('nombre', '')} ({estilo.get('style_prompt') or ''})\n"



        f"Desglose actual en JSON:\n{json.dumps(breakdown_actual, ensure_ascii=False)}\n\n"



        f"Correcciones solicitadas por el usuario:\n{correcciones.strip()}\n\n"



        "Aplica únicamente esas correcciones y conserva intacto todo lo demás."



    )



    mensajes = [



        {"role": "system", "content": sistema},



        {"role": "user", "content": usuario},



    ]



    ultimo_error: Optional[Exception] = None



    for intento in range(1, OLLAMA_MAX_RETRIES + 1):



        kwargs = {



            "model": OLLAMA_MODEL_MAIN,



            "messages": mensajes,



            "format": SCHEMA_DESGLOSE,



            "options": {"temperature": 0.2},



            "keep_alive": OLLAMA_KEEPALIVE_S,



        }



        try:



            resp = chat_fn(**kwargs) if chat_fn is not None else _ollama_chat_con_timeout(kwargs)



            contenido = (



                resp["message"]["content"]



                if isinstance(resp, dict)



                else resp.message.content



            )



            crudo = json.loads(contenido)



            if not isinstance(crudo, dict):



                raise ValueError("La revisión devuelta no es un objeto JSON.")



            return _normalizar_desglose(



                crudo,



                version_elegida=proyecto.get("version_elegida"),



                selected_hook_id=breakdown_actual.get("selected_hook_id"),



            )



        except Exception as exc:  # noqa: BLE001



            ultimo_error = exc



            if intento < OLLAMA_MAX_RETRIES:



                time.sleep(0.5)



    raise RuntimeError(f"No se pudo revisar el desglose con Ollama: {ultimo_error}")



def _seleccionar_hook_p3(proyecto: dict[str, Any], hk: dict[str, Any], sid: str) -> None:



    """Callback pre-render para elegir hook y actualizar Escena 1 sin rerun extra."""



    breakdown = proyecto.get("breakdown")



    if isinstance(breakdown, dict):



        breakdown["selected_hook_id"] = hk.get("id")



        if breakdown.get("scenes"):



            breakdown["scenes"][0]["dialogues"] = copy.deepcopy(hk.get("dialogues") or [])



        proyecto["breakdown"] = breakdown



        proyecto["breakdown_editado"] = True



        marcar_paso_completo(proyecto, "desglose")



        guardar_sesion_proyecto(proyecto)



        _limpiar_claves_widgets_prefijo(f"p3_dlg_{sid}_0_")



        st.session_state["p3_hook_actualizado_aviso"] = True



def _ir_a_paso(proyecto: dict[str, Any], destino: str) -> None:



    """Callback de transición limpia de paso antes del render."""



    proyecto["paso_actual"] = destino



    guardar_sesion_proyecto(proyecto)



def _render_paso_3_desglose(proyecto: dict[str, Any]) -> None:



    sid = proyecto["session_id"]



    err_key = f"p3_error_{sid}"



    col_tit, col_reg = st.columns([4, 1])



    with col_tit:



        st.header("Paso 3 ??????? Desglose")



        st.caption("Personajes, selector de hook de Escena 1 y guion escena por escena.")



    with col_reg:



        st.write("")



        regenerar_click = st.button(



            "🔄 Regenerar",



            key=f"p3_regenerar_{sid}",



            use_container_width=True,



        )



    if regenerar_click or (not proyecto.get("breakdown") and not st.session_state.get(err_key)):



        with st.status("Generando desglose escena por escena con qwen3:4bé????", expanded=True) as status:



            try:



                breakdown_dict = generar_desglose_ollama(proyecto)



                proyecto["breakdown"] = breakdown_dict



                proyecto["breakdown_editado"] = False



                marcar_paso_completo(proyecto, "desglose")



                guardar_sesion_proyecto(proyecto)



                st.session_state.pop(err_key, None)



                _limpiar_claves_widgets_prefijo(f"p3_dlg_{sid}_")



                _limpiar_claves_widgets_prefijo(f"p3_cta_toggle_{sid}")



                status.update(label="?????? Desglose generado", state="complete", expanded=False)



            except Exception as exc:  # noqa: BLE001



                st.session_state[err_key] = str(exc)



                status.update(label="?????? Error al generar desglose", state="error", expanded=True)



    if st.session_state.get(err_key) and not proyecto.get("breakdown"):



        st.error(f"No se pudo generar el desglose: {st.session_state[err_key]}")



        if st.button("???????? Reintentar generación", type="primary", key=f"p3_retry_{sid}"):



            st.session_state.pop(err_key, None)



            st.rerun()



        return



    breakdown = proyecto.get("breakdown")



    if not isinstance(breakdown, dict) or not breakdown.get("scenes"):



        st.warning("No hay un desglose disponible todavía.")



        return



    if st.session_state.get(err_key):



        st.error(f"Error al regenerar: {st.session_state.pop(err_key)}")



    # --- Bloque 1: Tus personajes ---



    st.subheader("1. Tus personajes")



    chars = breakdown.get("characters") or []



    char_map = {c.get("id", ""): c for c in chars}



    for inicio in range(0, len(chars), 4):



        fila = chars[inicio : inicio + 4]



        cols_c = st.columns(len(fila))



        for col, ch in zip(cols_c, fila):



            with col:



                with st.container(border=True):



                    st.markdown(f"### {ch.get('nombre', 'Personaje')}")



                    st.markdown(



                        _render_chips_html([str(ch.get("rasgo") or "")], acento="#F59E0B"),



                        unsafe_allow_html=True,



                    )



                    st.caption(



                        f"**ID:** `{ch.get('id', '')}` ? **Rol:** {ch.get('rol', '')} ? "



                        f"**Edad:** {ch.get('edad_aparente', '???????')}"



                    )



    st.info("💡 ¿Cambiar fruta, rol o añadir personaje? Escríbelo en la caja de correcciones al final.")



    # --- Bloque 2: Selector de HOOK ---



    st.subheader("2. Selector de HOOK (Escena 1)")



    if st.session_state.pop("p3_hook_actualizado_aviso", False):



        st.success("Se actualizó el diálogo de la Escena 1.")



    hooks = breakdown.get("hooks") or []



    selected_hook_id = breakdown.get("selected_hook_id")



    if hooks:



        cols_h = st.columns(len(hooks))



        for col, hk in zip(cols_h, hooks):



            es_hk = hk.get("id") == selected_hook_id



            borde = "#2563EB" if es_hk else "rgba(156, 163, 175, 0.45)"



            fondo = "rgba(37, 99, 235, 0.10)" if es_hk else "transparent"



            cat_esc = html.escape(str(hk.get("categoria") or "Hook"))



            prev_esc = html.escape(str(hk.get("texto_preview") or ""))



            with col:



                st.markdown(



                    f"""



                    <div style="border:2px solid {borde}; background:{fondo}; border-radius:10px; padding:12px; min-height:115px; margin-bottom:6px;">



                        <div style="font-weight:700;font-size:14px;color:{'#2563EB' if es_hk else 'inherit'};">



                            {cat_esc} {"??????" if es_hk else ""}



                        </div>



                        <div style="font-size:13px;margin-top:6px;">{prev_esc}</div>



                    </div>



                    """,



                    unsafe_allow_html=True,



                )



                st.button(



                    "?????? Elegido" if es_hk else "Elegir",



                    key=f"p3_btn_hook_{sid}_{hk.get('id')}",



                    type="primary" if es_hk else "secondary",



                    on_click=_seleccionar_hook_p3,



                    args=(proyecto, hk, sid),



                    use_container_width=True,



                )



    # --- Bloque 3: Tarjetas de escena ---



    st.subheader("3. Tarjetas de escena")



    scenes = breakdown.get("scenes") or []



    hubo_cambio_dialogo = False



    for i, sc in enumerate(scenes):



        titulo_exp = f"ESCENA {sc.get('id', i + 1)} → {sc.get('titulo', '')} → {sc.get('duration_sec', 8)}s"



        with st.expander(titulo_exp, expanded=(i == 0)):



            presentes = sc.get("characters_present") or []



            etiquetas_presentes = [



                f"{cid} ({char_map[cid]['nombre']})" if cid in char_map else str(cid)



                for cid in presentes



            ]



            if etiquetas_presentes:



                st.markdown(



                    _render_chips_html(etiquetas_presentes, acento="#10B981"),



                    unsafe_allow_html=True,



                )



            st.caption(



                f"Encuadre: **{sc.get('encuadre', 'plano medio')}** ? "



                f"Escenario: **{sc.get('escenario', '???????')}**"



            )



            st.write(sc.get("action") or "")



            dialogues = sc.get("dialogues") or []



            for j, dlg in enumerate(dialogues):



                char_id = str(dlg.get("character_id") or "P1")



                nuevo_txt = st.text_area(



                    f"{char_id}:",



                    value=str(dlg.get("text") or ""),



                    height=75,



                    key=f"p3_dlg_{sid}_{i}_{j}",



                )



                if nuevo_txt != dlg.get("text"):



                    proyecto["breakdown"]["scenes"][i]["dialogues"][j]["text"] = nuevo_txt



                    hubo_cambio_dialogo = True



    if hubo_cambio_dialogo:



        proyecto["breakdown_editado"] = True



        guardar_sesion_proyecto(proyecto)



    # --- Bloque 4: Cierre ---



    st.subheader("4. Cierre y secuencia")



    cta_actual = bool(breakdown.get("has_cta", True))



    cta_nuevo = st.toggle(



        "?Tiene llamado a la acción al final?",



        value=cta_actual,



        key=f"p3_cta_toggle_{sid}",



    )



    if cta_nuevo != cta_actual:



        proyecto["breakdown"]["has_cta"] = cta_nuevo



        proyecto["breakdown_editado"] = True



        guardar_sesion_proyecto(proyecto)



    total_seconds = sum(int(s.get("duration_sec") or 0) for s in scenes)



    secuencia_txt = " → ".join(f"Escena {s.get('id', idx + 1)}" for idx, s in enumerate(scenes))



    breakdown["total_seconds"] = total_seconds



    breakdown["sequence_summary"] = secuencia_txt



    st.info(f"??????? **{secuencia_txt}** ? **{total_seconds}s total**")



    correcciones = st.text_area(



        "?Algo que corregirá",



        placeholder="Ej. Cambia a P1 por una piña con gafas, o acorta la Escena 2.",



        height=90,



        key=f"p3_correcciones_{sid}",



    )



    if st.button(



        "????????? Revisar desglose",



        key=f"p3_btn_revisar_{sid}",



        disabled=not bool(correcciones.strip()),



    ):



        with st.status("Aplicando correcciones parciales con qwen3:4bé????", expanded=True) as status:



            try:



                revisado = revisar_desglose_ollama(breakdown, correcciones, proyecto)



                proyecto["breakdown"] = revisado



                proyecto["breakdown_editado"] = True



                marcar_paso_completo(proyecto, "desglose")



                guardar_sesion_proyecto(proyecto)



                st.session_state.pop(err_key, None)



                _limpiar_claves_widgets_prefijo(f"p3_dlg_{sid}_")



                _limpiar_claves_widgets_prefijo(f"p3_cta_toggle_{sid}")



                status.update(label="?????? Desglose actualizado", state="complete", expanded=False)



                st.rerun()



            except Exception as exc:  # noqa: BLE001



                status.update(label="?????? Error al revisar desglose", state="error", expanded=True)



                st.error(f"No se pudo revisar el desglose: {exc}")



    st.divider()



    col_g1, col_g2 = st.columns(2)



    with col_g1:



        if st.button("?????? Guardar desglose", key=f"p3_btn_guardar_{sid}", use_container_width=True):



            proyecto["breakdown"] = breakdown



            proyecto["breakdown_editado"] = True



            marcar_paso_completo(proyecto, "desglose")



            guardar_sesion_proyecto(proyecto)



            st.success("Desglose guardado correctamente.")



    with col_g2:



        st.button(



            "Continuar a Paso 4: Personajes ???????",



            type="primary",



            key=f"p3_btn_continuar_{sid}",



            disabled=not validar_paso_completo(proyecto, "desglose"),



            on_click=_ir_a_paso,



            args=(proyecto, "personajes"),



            use_container_width=True,



        )



# --- NUEVO PASO 4 ---



# Paso 4 ??????? Personajes (Biblia visual y consistencia)



# ---------------------------------------------------------------------------



SCHEMA_PERSONAJES: dict[str, Any] = {



    "type": "object",



    "properties": {



        "personajes": {



            "type": "array",



            "items": {



                "type": "object",



                "properties": {



                    "id": {"type": "string"},



                    "nombre": {"type": "string"},



                    "rol": {"type": "string"},



                    "resumen_narrativo": {"type": "string"},



                    "apariencia": {"type": "string"},



                    "vestuario": {"type": "string"},



                    "paleta_colores": {"type": "string"},



                    "expresiones": {"type": "string"},



                    "ancla_consistencia": {"type": "string"},



                    "reglas_continuidad": {"type": "array", "items": {"type": "string"}},



                    "prompt_visual_final": {"type": "string"},



                },



                "required": [



                    "id",



                    "nombre",



                    "rol",



                    "resumen_narrativo",



                    "apariencia",



                    "vestuario",



                    "expresiones",



                    "ancla_consistencia",



                    "reglas_continuidad",



                    "prompt_visual_final",



                ],



            },



        },



        "nota_coherencia_grupal": {"type": "string"},



    },



    "required": ["personajes", "nota_coherencia_grupal"],



}



def ensamblar_prompt_personaje(



    ancla_consistencia: str,



    estilo_data: Optional[dict[str, Any]],



) -> str:



    """Combina `ancla_consistencia` + `estilo.style_prompt`."""



    ancla = str(ancla_consistencia or "").strip()



    style_prompt = str((estilo_data or {}).get("style_prompt") or "").strip()



    if ancla and style_prompt:



        return f"{ancla}\n\n{style_prompt}"



    return ancla or style_prompt



def _valor_a_texto(valor: Any) -> str:



    """Convierte strings, listas o sub-dicts en texto limpio para campos editables."""



    if isinstance(valor, dict):



        return ", ".join(f"{k}: {v}" for k, v in valor.items() if v)



    if isinstance(valor, list):



        return ", ".join(str(x) for x in valor if x)



    return str(valor or "").strip()



def _normalizar_personajes_resultado(



    raw: dict[str, Any],



    characters_base: list[dict[str, Any]],



    estilo_data: Optional[dict[str, Any]],



) -> tuple[list[dict[str, Any]], str]:



    """Normaliza la lista de fichas completas de personajes y ensambla `prompt_visual_final`."""



    lista_raw = raw.get("personajes") or []



    base_por_id = {str(c.get("id") or ""): c for c in characters_base}



    normalizados: list[dict[str, Any]] = []



    for idx, p in enumerate(lista_raw, start=1):



        if not isinstance(p, dict):



            continue



        pid = str(p.get("id") or f"P{idx}").strip()



        ref = base_por_id.get(pid) or (



            characters_base[idx - 1] if idx - 1 < len(characters_base) else {}



        )



        ancla = _valor_a_texto(p.get("ancla_consistencia")) or (



            f"{p.get('nombre', ref.get('nombre', 'Personaje'))}, {ref.get('rasgo', '')}."



        ).strip()



        reglas_raw = p.get("reglas_continuidad") or []



        if isinstance(reglas_raw, str):



            reglas = [ln.strip() for ln in reglas_raw.splitlines() if ln.strip()]



        else:



            reglas = [str(r).strip() for r in reglas_raw if str(r).strip()]



        normalizados.append(



            {



                "id": pid,



                "nombre": str(p.get("nombre") or ref.get("nombre") or f"Personaje {idx}").strip(),



                "rol": str(p.get("rol") or ref.get("rol") or "protagonista").strip(),



                "resumen_narrativo": _valor_a_texto(p.get("resumen_narrativo")),



                "apariencia": _valor_a_texto(p.get("apariencia")),



                "vestuario": _valor_a_texto(p.get("vestuario")),



                "paleta_colores": _valor_a_texto(p.get("paleta_colores")),



                "expresiones": _valor_a_texto(p.get("expresiones")),



                "ancla_consistencia": ancla,



                "reglas_continuidad": reglas,



                "prompt_visual_final": ensamblar_prompt_personaje(ancla, estilo_data),



            }



        )



    nota = str(raw.get("nota_coherencia_grupal") or "").strip()



    return normalizados, nota



def generar_personajes_ollama(



    proyecto: dict[str, Any],



    chat_fn: Optional[Callable[..., Any]] = None,



) -> tuple[list[dict[str, Any]], str]:



    """Genera fichas de personajes vía orquestador LLM (Gemini -> Groq -> Ollama)."""



    if chat_fn is None:



        try:



            from llm import orchestrator as _orch



            from llm.steps import build_personajes_request as _build



            _req = _build(proyecto, provider="gemini")



            _resp = _orch.call(



                "personajes", _req,



                ficha=proyecto.get("ficha_maestra") or {},



            )



            if isinstance(_resp.parsed_json, dict):



                personajes = _resp.parsed_json.get("personajes") or []



                if personajes:



                    return personajes, _resp.provider



        except Exception as _orch_err:  # noqa: BLE001



            import logging



            raise RuntimeError(f"Orquestador personajes: {type(_orch_err).__name__}: {_orch_err}") from _orch_err



    """Genera las fichas visuales completas de personajes con `qwen3:4b`."""



    breakdown = proyecto.get("breakdown") or {}



    characters = breakdown.get("characters") or []



    version = proyecto.get("version_elegida") or {}



    estilo = proyecto.get("estilo_data") or {}



    idioma = str(proyecto.get("idioma") or "es-419")



    chars_txt = "\n".join(



        f"- {c.get('id', '')}: {c.get('nombre', '')} | rol={c.get('rol', '')} | "



        f"rasgo={c.get('rasgo', '')} | edad={c.get('edad_aparente', '')}"



        for c in characters



    )



    sistema = (



        "Eres un diseñador de personajes y supervisor de continuidad visual para animación 3D/TikTok.\n"



        f"Genera una ficha visual completa por cada personaje en idioma {idioma} (con términos claros).\n"



        "Reglas:\n"



        "1. Respeta exactamente los IDs y nombres de la lista de personajes del desglose.\n"



        "2. `ancla_consistencia`: bloque compacto de 35-60 palabras con rasgos físicos fijos, vestuario e iluminación.\n"



        "3. `reglas_continuidad`: 2-4 elementos invariables entre planos.\n"



        "4. `nota_coherencia_grupal`: cómo dialogan visualmente los personajes entre s? y con el estilo."



    )



    usuario = (



        f"Estilo visual: {estilo.get('nombre', '')}\n"



        f"Style prompt: {estilo.get('style_prompt') or estilo.get('descripcion') or ''}\n"



        f"Reglas negativas: {estilo.get('negative_rules') or ''}\n\n"



        f"Historia: {version.get('titulo', '')} ??????? {version.get('sinopsis', '')}\n\n"



        f"Personajes a desarrollar:\n{chars_txt}\n\n"



        "Devuelve el JSON con `personajes` y `nota_coherencia_grupal`."



    )



    mensajes = [



        {"role": "system", "content": sistema},



        {"role": "user", "content": usuario},



    ]



    ultimo_error: Optional[Exception] = None



    for intento in range(1, OLLAMA_MAX_RETRIES + 1):



        kwargs = {



            "model": OLLAMA_MODEL_MAIN,



            "messages": mensajes,



            "format": SCHEMA_PERSONAJES,



            "options": {"temperature": 0.3},



            "keep_alive": OLLAMA_KEEPALIVE_S,



        }



        try:



            resp = chat_fn(**kwargs) if chat_fn is not None else _ollama_chat_con_timeout(kwargs)



            contenido = (



                resp["message"]["content"]



                if isinstance(resp, dict)



                else resp.message.content



            )



            crudo = json.loads(contenido)



            if not isinstance(crudo, dict):



                raise ValueError("La respuesta de personajes no es un objeto JSON.")



            fichas, nota = _normalizar_personajes_resultado(crudo, characters, estilo)



            if not fichas:



                raise ValueError("El modelo devolvió una lista vacía de personajes.")



            return fichas, nota



        except Exception as exc:  # noqa: BLE001



            ultimo_error = exc



            if intento < OLLAMA_MAX_RETRIES:



                time.sleep(0.5)



    raise RuntimeError(f"No se pudieron generar los personajes con Ollama: {ultimo_error}")



def _render_placeholder_visual(



    titulo: str,



    estilo_data: Optional[dict[str, Any]],



    icono: str = "🎬",



    altura_px: int = 190,



) -> None:



    """Dibuja un placeholder con el gradiente de color de la categoría del estilo."""



    categoria = str((estilo_data or {}).get("categoria") or "Realistas")



    c1, c2, _ = _CATEGORIA_PALETAS.get(categoria, ("#1F2937", "#3B82F6", "????"))



    titulo_esc = html.escape(titulo)



    cat_esc = html.escape(categoria)



    st.markdown(



        f"""



        <div style="height:{altura_px}px; border-radius:12px; background:linear-gradient(135deg, {c1} 0%, {c2} 100%); display:flex; flex-direction:column; align-items:center; justify-content:center; color:#FFFFFF; text-align:center; padding:12px; margin-bottom:8px; box-shadow:inset 0 0 0 1px rgba(255,255,255,0.18);">



            <div style="font-size:52px;line-height:1.1;">{icono}</div>



            <div style="font-weight:700;font-size:17px;margin-top:8px;">{titulo_esc}</div>



            <div style="font-size:11px;opacity:0.85;margin-top:2px;">{cat_esc}</div>



        </div>



        """,



        unsafe_allow_html=True,



    )



def _render_paso_4_personajes(proyecto: dict[str, Any]) -> None:



    sid = proyecto["session_id"]



    err_key = f"p4_error_{sid}"



    estilo_data = proyecto.get("estilo_data") or {}



    col_tit, col_reg = st.columns([4, 1])



    with col_tit:



        st.header("Paso 4 ??????? Personajes")



        st.caption("Biblia visual de personajes con ancla de consistencia y prompt listo para copiar.")



    with col_reg:



        st.write("")



        regenerar_click = st.button(



            "🔄 Regenerar",



            key=f"p4_regenerar_{sid}",



            use_container_width=True,



        )



    tiene_datos = bool(proyecto.get("personajes_completos") or proyecto.get("personajes_borrador"))



    if regenerar_click or (not tiene_datos and not st.session_state.get(err_key)):



        with st.status("Generando fichas completas de personajes con qwen3:4bé????", expanded=True) as status:



            try:



                fichas, nota = generar_personajes_ollama(proyecto)



                proyecto["personajes_borrador"] = fichas



                if proyecto.get("personajes_completos"):



                    proyecto["personajes_completos"] = copy.deepcopy(fichas)



                proyecto["nota_coherencia_grupal"] = nota



                guardar_sesion_proyecto(proyecto)



                st.session_state.pop(err_key, None)



                _limpiar_claves_widgets_prefijo(f"p4_")



                status.update(label="?????? Fichas de personajes generadas", state="complete", expanded=False)



            except Exception as exc:  # noqa: BLE001



                st.session_state[err_key] = str(exc)



                status.update(label="?????? Error al generar personajes", state="error", expanded=True)



    if st.session_state.get(err_key) and not tiene_datos:



        st.error(f"No se pudieron generar los personajes: {st.session_state[err_key]}")



        if st.button("???????? Reintentar generación", type="primary", key=f"p4_retry_{sid}"):



            st.session_state.pop(err_key, None)



            st.rerun()



        return



    lista = proyecto.get("personajes_completos") or proyecto.get("personajes_borrador") or []



    if not lista:



        st.warning("No hay personajes generados todavía.")



        return



    if st.session_state.get(err_key):



        st.error(f"Error al regenerar: {st.session_state.pop(err_key)}")



    icono_estilo = _ESTILO_ICONOS.get(str(estilo_data.get("id") or ""), "🎨")



    personajes_editados: list[dict[str, Any]] = []



    for idx, p in enumerate(lista):



        nombre = str(p.get("nombre") or f"Personaje {idx + 1}")



        rol = str(p.get("rol") or "protagonista")



        with st.expander(f"{nombre} ??????? {rol}", expanded=True):



            col_izq, col_der = st.columns([1, 2])



            with col_izq:



                _render_placeholder_visual(nombre, estilo_data, icono=icono_estilo, altura_px=210)



                st.button(



                    "Generar imagen de referencia (próximamente)",



                    key=f"p4_btn_img_{sid}_{idx}",



                    disabled=True,



                    use_container_width=True,



                )



            with col_der:



                resumen = st.text_area(



                    "Resumen narrativo",



                    value=str(p.get("resumen_narrativo") or ""),



                    height=75,



                    key=f"p4_resumen_{sid}_{idx}",



                )



                apariencia = st.text_area(



                    "Apariencia física",



                    value=str(p.get("apariencia") or ""),



                    height=90,



                    key=f"p4_apariencia_{sid}_{idx}",



                )



                vestuario = st.text_area(



                    "Vestuario y accesorios",



                    value=str(p.get("vestuario") or ""),



                    height=80,



                    key=f"p4_vestuario_{sid}_{idx}",



                )



                expresiones = st.text_area(



                    "Expresiones y gestos",



                    value=str(p.get("expresiones") or ""),



                    height=80,



                    key=f"p4_expresiones_{sid}_{idx}",



                )



                ancla_prev = str(p.get("ancla_consistencia") or "")



                ancla = st.text_area(



                    "Ancla de consistencia (35-60 palabras)",



                    value=ancla_prev,



                    height=95,



                    key=f"p4_ancla_{sid}_{idx}",



                )



                reglas_txt = st.text_area(



                    "Reglas de continuidad",



                    value="\n".join(str(r) for r in (p.get("reglas_continuidad") or [])),



                    height=85,



                    key=f"p4_reglas_{sid}_{idx}",



                )



                # Si cambió ancla_consistencia, recalcular prompt_visual_final automáticamente



                prompt_key = f"p4_prompt_{sid}_{idx}"



                if ancla != ancla_prev:



                    prompt_calculado = ensamblar_prompt_personaje(ancla, estilo_data)



                    st.session_state[prompt_key] = prompt_calculado



                else:



                    prompt_calculado = str(



                        p.get("prompt_visual_final")



                        or ensamblar_prompt_personaje(ancla, estilo_data)



                    )



                col_pr, col_cp = st.columns([5, 1])



                with col_pr:



                    prompt_final = st.text_area(



                        "???? Prompt visual final (listo para copiar)",



                        value=prompt_calculado,



                        height=120,



                        key=prompt_key,



                    )



                with col_cp:



                    st.write("")



                    st.write("")



                    if st.button("???????? Copiar", key=f"p4_copy_{sid}_{idx}", use_container_width=True):



                        copiar_al_portapapeles(prompt_final)



                        st.session_state[f"p4_copied_{sid}_{idx}"] = True



                if st.session_state.pop(f"p4_copied_{sid}_{idx}", False):



                    st.success("Prompt copiado al portapapeles.")



                actualizado = dict(p)



                actualizado["resumen_narrativo"] = resumen



                actualizado["apariencia"] = apariencia



                actualizado["vestuario"] = vestuario



                actualizado["expresiones"] = expresiones



                actualizado["ancla_consistencia"] = ancla



                actualizado["reglas_continuidad"] = [



                    ln.strip() for ln in reglas_txt.splitlines() if ln.strip()



                ]



                actualizado["prompt_visual_final"] = prompt_final



                personajes_editados.append(actualizado)



    proyecto["personajes_borrador"] = personajes_editados



    if proyecto.get("personajes_completos"):



        proyecto["personajes_completos"] = copy.deepcopy(personajes_editados)



    nota_grup = str(proyecto.get("nota_coherencia_grupal") or "").strip()



    if nota_grup:



        st.info(f"???? **Nota de coherencia grupal:** {nota_grup}")



    st.divider()



    col_g1, col_g2 = st.columns(2)



    with col_g1:



        if st.button(



            "?????? Guardar personajes",



            type="primary",



            key=f"p4_btn_guardar_{sid}",



            use_container_width=True,



        ):



            proyecto["personajes_completos"] = copy.deepcopy(personajes_editados)



            proyecto["personajes_editados"] = True



            marcar_paso_completo(proyecto, "personajes")



            guardar_sesion_proyecto(proyecto)



            st.success("Personajes guardados correctamente.")



            st.rerun()



    with col_g2:



        st.button(



            "Continuar a Paso 5: Escenarios ???????",



            type="primary" if validar_paso_completo(proyecto, "personajes") else "secondary",



            key=f"p4_btn_continuar_{sid}",



            disabled=not validar_paso_completo(proyecto, "personajes"),



            on_click=_ir_a_paso,



            args=(proyecto, "escenarios"),



            use_container_width=True,



        )



# --- NUEVO PASO 5 ---



# Paso 5 ??????? Escenarios (Extracción sin LLM + prompts ensamblados)



# ---------------------------------------------------------------------------



def ensamblar_prompt_escenario(



    descripcion_visual: str,



    estilo_data: Optional[dict[str, Any]],



) -> str:



    """Combina `descripcion_visual` + `estilo.style_prompt`."""



    desc = str(descripcion_visual or "").strip()



    style_prompt = str((estilo_data or {}).get("style_prompt") or "").strip()



    if desc and style_prompt:



        return f"{desc}\n\n{style_prompt}"



    return desc or style_prompt



SCHEMA_ESCENARIOS_ENRIQUECIDOS: dict[str, Any] = {



    "type": "object",



    "properties": {



        "escenarios": {



            "type": "array",



            "items": {



                "type": "object",



                "properties": {



                    "id": {"type": "string"},



                    "nombre": {"type": "string"},



                    "descripcion_visual": {"type": "string"},



                    "iluminacion": {"type": "string"},



                    "elementos_clave": {"type": "string"},



                    "prompt_visual_final": {"type": "string"},



                },



                "required": ["id", "nombre", "descripcion_visual", "iluminacion", "elementos_clave", "prompt_visual_final"],



            },



        }



    },



    "required": ["escenarios"],



}



def enriquecer_escenarios_ollama(



    escenarios_base: list[dict[str, Any]],



    estilo_data: Optional[dict[str, Any]],



    idioma: str = "es-419",



    chat_fn: Optional[Callable[..., Any]] = None,



) -> list[dict[str, Any]]:



    """Enriquece cada escenario con Ollama: iluminación detallada, elementos clave y prompt visual completo."""



    estilo_nombre = str((estilo_data or {}).get("nombre") or "estilo cinematográfico 3D")



    style_prompt = str((estilo_data or {}).get("style_prompt") or "")



    resumen_esc = "\n".join(



        f"- {e['id']}: {e['nombre']} (planos {e['planos_que_lo_usan']}): {e.get('descripcion_visual','')}"



        for e in escenarios_base



    )



    sistema = (



        f"Eres un director de fotografía y diseñador de producción experto en animación {estilo_nombre}.\n"



        f"Enriquece cada escenario con descripción visual detallada, iluminación exacta y elementos clave.\n"



        f"Reglas visuales del estilo: {style_prompt}\n"



        f"Idioma de todos los textos: {idioma}.\n"



        "Devuelve ÚNICAMENTE JSON válido con el array `escenarios`."



    )



    usuario = (



        f"Escenarios a enriquecer:\n{resumen_esc}\n\n"



        "Para cada escenario genera:\n"



        "- descripcion_visual: descripción detallada del lugar (20-40 palabras)\n"



        "- iluminacion: tipo de luz, color, hora del día, dirección\n"



        "- elementos_clave: 3-5 objetos o detalles visuales fijos del escenario\n"



        "- prompt_visual_final: todo lo anterior + reglas del estilo en un bloque de 50-80 palabras listo para generador de imágenes"



    )



    kwargs: dict[str, Any] = {



        "model": OLLAMA_MODEL_MAIN,



        "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],



        "format": SCHEMA_ESCENARIOS_ENRIQUECIDOS,



        "options": {"temperature": 0.3},



        "keep_alive": OLLAMA_KEEPALIVE_S,



    }



    ultimo_error: Optional[Exception] = None



    for intento in range(1, OLLAMA_MAX_RETRIES + 1):



        try:



            resp = chat_fn(**kwargs) if chat_fn is not None else _ollama_chat_con_timeout(kwargs)



            contenido = resp["message"]["content"] if isinstance(resp, dict) else resp.message.content



            crudo = json.loads(contenido)



            enriquecidos = crudo.get("escenarios") or []



            # Fusionar con los datos base (planos_que_lo_usan se conserva)



            id_map = {e["id"]: e for e in escenarios_base}



            resultado = []



            for esc_llm in enriquecidos:



                base = id_map.get(str(esc_llm.get("id") or ""), {})



                merged = {**base, **{k: v for k, v in esc_llm.items() if v}}



                resultado.append(merged)



            # Si el LLM no devolvió todos los escenarios, completar con los base



            ids_devueltos = {e.get("id") for e in resultado}



            for base in escenarios_base:



                if base["id"] not in ids_devueltos:



                    resultado.append(base)



            return resultado



        except Exception as exc:  # noqa: BLE001



            ultimo_error = exc



            if intento < OLLAMA_MAX_RETRIES:



                time.sleep(0.5)



    raise RuntimeError(f"No se pudieron enriquecer los escenarios con Ollama: {ultimo_error}")



def extraer_escenarios_unicos(



    scenes: list[dict[str, Any]],



    estilo_data: Optional[dict[str, Any]] = None,



) -> list[dict[str, Any]]:



    """Extrae escenarios únicos de `scenes` agrupando por `escenario` (sin LLM)."""



    vistos: dict[str, dict[str, Any]] = {}



    for escena in scenes:



        nombre_esc = str(escena.get("escenario") or "Escenario principal").strip()



        key = nombre_esc.lower()



        if key not in vistos:



            desc = str(escena.get("action") or "").strip()



            vistos[key] = {



                "id": f"E{len(vistos) + 1}",



                "nombre": nombre_esc,



                "descripcion_visual": desc,



                "prompt_visual_final": ensamblar_prompt_escenario(desc, estilo_data)



                if estilo_data is not None



                else "",



                "planos_que_lo_usan": [],



            }



        escena_id = escena.get("id")



        if escena_id is not None and escena_id not in vistos[key]["planos_que_lo_usan"]:



            vistos[key]["planos_que_lo_usan"].append(escena_id)



    return list(vistos.values())



def _render_paso_5_escenarios(proyecto: dict[str, Any]) -> None:



    sid = proyecto["session_id"]



    estilo_data = proyecto.get("estilo_data") or {}



    scenes = (proyecto.get("breakdown") or {}).get("scenes") or []



    col_tit, col_reg = st.columns([4, 1])



    with col_tit:



        st.header("Paso 5 ??????? Escenarios")



        st.caption("Escenarios únicos extraídos automáticamente del desglose.")



    with col_reg:



        st.write("")



        regenerar_click = st.button(



            "🔄 Regenerar",



            key=f"p5_regenerar_{sid}",



            use_container_width=True,



        )



    tiene_esc = bool(proyecto.get("escenarios") or proyecto.get("escenarios_borrador"))



    if regenerar_click or not tiene_esc:



        extraidos = extraer_escenarios_unicos(scenes, estilo_data=estilo_data)



        if regenerar_click:



            with st.status("✨ Enriqueciendo escenarios con IA", expanded=True) as status_esc:



                try:



                    extraidos = enriquecer_escenarios_ollama(



                        extraidos, estilo_data=estilo_data,



                        idioma=str(proyecto.get("idioma") or "es-419"),



                    )



                    status_esc.update(label="✨ Escenarios enriquecidos", state="complete", expanded=False)



                except Exception as exc_esc:  # noqa: BLE001



                    status_esc.update(label=f"⚠️ Usando extracción básica ({exc_esc})", state="error", expanded=False)



        proyecto["escenarios_borrador"] = extraidos



        if regenerar_click and proyecto.get("escenarios"):



            proyecto["escenarios"] = copy.deepcopy(extraidos)



        guardar_sesion_proyecto(proyecto)



        _limpiar_claves_widgets_prefijo(f"p5_desc_{sid}_")



        _limpiar_claves_widgets_prefijo(f"p5_prompt_{sid}_")



        if regenerar_click:



            st.rerun()



    lista_esc = proyecto.get("escenarios") or proyecto.get("escenarios_borrador") or []



    if not lista_esc:



        st.warning("No se encontraron escenarios en el desglose.")



        return



    escenarios_editados: list[dict[str, Any]] = []



    for idx, esc in enumerate(lista_esc):



        nombre_esc = str(esc.get("nombre") or f"Escenario {idx + 1}")



        with st.container(border=True):



            col_izq, col_der = st.columns([1, 2])



            with col_izq:



                _render_placeholder_visual(nombre_esc, estilo_data, icono="🎬", altura_px=195)



                st.button(



                    "Generar imagen de referencia (próximamente)",



                    key=f"p5_btn_img_{sid}_{idx}",



                    disabled=True,



                    use_container_width=True,



                )



            with col_der:



                st.subheader(f"{esc.get('id', f'E{idx + 1}')} → {nombre_esc}")



                planos_tags = [f"Escena {pid}" for pid in (esc.get("planos_que_lo_usan") or [])]



                if planos_tags:



                    st.markdown(



                        _render_chips_html(planos_tags, acento="#2563EB"),



                        unsafe_allow_html=True,



                    )



                desc_prev = str(esc.get("descripcion_visual") or "")



                desc_nueva = st.text_area(



                    "Descripción visual",



                    value=desc_prev,



                    height=95,



                    key=f"p5_desc_{sid}_{idx}",



                )



                prompt_key = f"p5_prompt_{sid}_{idx}"



                if desc_nueva != desc_prev:



                    prompt_calc = ensamblar_prompt_escenario(desc_nueva, estilo_data)



                    st.session_state[prompt_key] = prompt_calc



                else:



                    prompt_calc = str(



                        esc.get("prompt_visual_final")



                        or ensamblar_prompt_escenario(desc_nueva, estilo_data)



                    )



                col_pr, col_cp = st.columns([5, 1])



                with col_pr:



                    prompt_final = st.text_area(



                        "???? Prompt visual final",



                        value=prompt_calc,



                        height=100,



                        key=prompt_key,



                    )



                with col_cp:



                    st.write("")



                    st.write("")



                    if st.button("???????? Copiar", key=f"p5_copy_{sid}_{idx}", use_container_width=True):



                        copiar_al_portapapeles(prompt_final)



                        st.session_state[f"p5_copied_{sid}_{idx}"] = True



                if st.session_state.pop(f"p5_copied_{sid}_{idx}", False):



                    st.success("Prompt copiado al portapapeles.")



                actualizado = dict(esc)



                actualizado["descripcion_visual"] = desc_nueva



                actualizado["prompt_visual_final"] = prompt_final



                escenarios_editados.append(actualizado)



    proyecto["escenarios_borrador"] = escenarios_editados



    if proyecto.get("escenarios"):



        proyecto["escenarios"] = copy.deepcopy(escenarios_editados)



    st.divider()



    col_g1, col_g2 = st.columns(2)



    with col_g1:



        if st.button(



            "?????? Guardar escenarios",



            type="primary",



            key=f"p5_btn_guardar_{sid}",



            use_container_width=True,



        ):



            proyecto["escenarios"] = copy.deepcopy(escenarios_editados)



            marcar_paso_completo(proyecto, "escenarios")



            guardar_sesion_proyecto(proyecto)



            st.success("Escenarios guardados correctamente.")



            st.rerun()



    with col_g2:



        st.button(



            "Continuar a Paso 6: Animación ???????",



            type="primary" if validar_paso_completo(proyecto, "escenarios") else "secondary",



            key=f"p5_btn_continuar_{sid}",



            disabled=not validar_paso_completo(proyecto, "escenarios"),



            on_click=_ir_a_paso,



            args=(proyecto, "animacion"),



            use_container_width=True,



        )



# --- NUEVO PASO 6 ---



# Paso 6 ??????? Animación (Ensamblado local + enriquecimiento de prompts con Ollama)



# ---------------------------------------------------------------------------



SCHEMA_PROMPTS_ANIMACION: dict[str, Any] = {



    "type": "object",



    "properties": {



        "planos": {



            "type": "array",



            "items": {



                "type": "object",



                "properties": {



                    "id": {"type": "integer"},



                    "prompt_completo": {"type": "string"},



                    "director_notes": {"type": "string"},



                },



                "required": ["id", "prompt_completo", "director_notes"],



            },



        }



    },



    "required": ["planos"],



}



def enriquecer_prompts_animacion_ollama(



    planos: list[dict[str, Any]],



    estilo_data: Optional[dict[str, Any]],



    idioma: str = "es-419",



    chat_fn: Optional[Callable[..., Any]] = None,



) -> list[dict[str, Any]]:



    """



    Enriquece los prompts de animación con Ollama: añade notas de dirección,



    mejora la descripción visual y refina el prompt para generadores de imagen.



    """



    estilo_nombre = str((estilo_data or {}).get("nombre") or "animación 3D")



    style_prompt = str((estilo_data or {}).get("style_prompt") or "")



    resumen_planos = "\n".join(



        f"- Plano {p['id']} ({p.get('duracion_s',6)}s): {p.get('prompt_completo','')[:200]}"



        for p in planos



    )



    sistema = (



        f"Eres un director de animación experto en {estilo_nombre}.\n"



        f"Reglas visuales del estilo: {style_prompt}\n"



        f"Idioma: {idioma}.\n"



        "Para cada plano:\n"



        "1. Reescribe `prompt_completo` como un prompt de imagen profesional (60-100 palabras): personajes con sus anclas visuales, escenario exacto, acción, encuadre, iluminación, estilo.\n"



        "2. Agrega `director_notes`: 1-2 líneas de instrucción para el animador (movimiento de cámara, transición, ?nfasis emocional).\n"



        "Devuelve ÚNICAMENTE JSON válido."



    )



    usuario = (



        f"Planos a enriquecer:\n{resumen_planos}\n\n"



        "Genera el `prompt_completo` mejorado y las `director_notes` para cada plano."



    )



    kwargs: dict[str, Any] = {



        "model": OLLAMA_MODEL_MAIN,



        "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],



        "format": SCHEMA_PROMPTS_ANIMACION,



        "options": {"temperature": 0.3},



        "keep_alive": OLLAMA_KEEPALIVE_S,



    }



    ultimo_error: Optional[Exception] = None



    for intento in range(1, OLLAMA_MAX_RETRIES + 1):



        try:



            resp = chat_fn(**kwargs) if chat_fn is not None else _ollama_chat_con_timeout(kwargs)



            contenido = resp["message"]["content"] if isinstance(resp, dict) else resp.message.content



            crudo = json.loads(contenido)



            planos_llm = crudo.get("planos") or []



            id_map = {p["id"]: p for p in planos}



            resultado = list(planos)  # copia con todos los datos base



            for pl_llm in planos_llm:



                pid = pl_llm.get("id")



                if pid in id_map:



                    idx = next(i for i, p in enumerate(resultado) if p["id"] == pid)



                    if pl_llm.get("prompt_completo"):



                        resultado[idx]["prompt_completo"] = str(pl_llm["prompt_completo"])



                    if pl_llm.get("director_notes"):



                        resultado[idx]["director_notes"] = str(pl_llm["director_notes"])



            return resultado



        except Exception as exc:  # noqa: BLE001



            ultimo_error = exc



            if intento < OLLAMA_MAX_RETRIES:



                time.sleep(0.5)



    raise RuntimeError(f"No se pudieron enriquecer los prompts de animación con Ollama: {ultimo_error}")



def ensamblar_prompt_plano(



    escena: dict[str, Any],



    personajes_completos: list[dict[str, Any]],



    escenarios: list[dict[str, Any]],



    estilo_data: Optional[dict[str, Any]],



) -> str:



    """Ensambla el prompt completo de un plano a partir de anclas, escenario, acción, encuadre y estilo."""



    anclas = [



        str(p.get("ancla_consistencia") or "").strip()



        for p in personajes_completos



        if p.get("id") in (escena.get("characters_present") or [])



    ]



    esc_nombre = str(escena.get("escenario") or "").strip().lower()



    escenario_match = (



        next(



            (



                e



                for e in escenarios



                if esc_nombre in str(e.get("nombre") or "").lower()



                or str(e.get("nombre") or "").lower() in esc_nombre



            ),



            None,



        )



        if esc_nombre



        else None



    )



    desc_escenario = (



        str(escenario_match.get("descripcion_visual") or "").strip()



        if escenario_match is not None



        else str(escena.get("escenario") or "").strip()



    )



    partes = anclas + [



        desc_escenario,



        str(escena.get("action") or "").strip(),



        str(escena.get("encuadre") or "").strip(),



        str((estilo_data or {}).get("style_prompt") or "").strip(),



    ]



    return "\n\n".join(p.strip() for p in partes if p and p.strip())



def construir_planos_con_prompts(proyecto: dict[str, Any]) -> list[dict[str, Any]]:



    """Construye la lista de planos listos para revisión/animación (sin llamar a Ollama)."""



    scenes = (proyecto.get("breakdown") or {}).get("scenes") or []



    personajes = proyecto.get("personajes_completos") or []



    escenarios = proyecto.get("escenarios") or []



    estilo_data = proyecto.get("estilo_data") or {}



    return [



        {



            "id": s["id"],



            "titulo": s.get("titulo", ""),



            "prompt_completo": ensamblar_prompt_plano(s, personajes, escenarios, estilo_data),



            "duracion_s": s.get("duration_sec", 6),



            "estado": "pendiente",



            "characters_present": s.get("characters_present", []),



            "escenario": s.get("escenario", ""),



            "encuadre": s.get("encuadre", ""),



        }



        for s in scenes



    ]



def _buscar_frame_mas_cercano(



    proyecto: dict[str, Any],



    inicio_s: float,



    duracion_total_s: float,



) -> Optional[Path]:



    """Busca en `data/preprocessed/<video_stem>/frames/frame_NNNN.jpg` el frame más cercano a `inicio_s`."""



    video_ref = proyecto.get("video_referencia")



    if not video_ref:



        return None



    stem = Path(str(video_ref)).stem



    carpeta = PREPROCESSED_DIR / stem / "frames"



    if not carpeta.is_dir():



        carpeta = PREPROCESSED_DIR / stem / "frames_gemini"



    if not carpeta.is_dir():



        return None



    archivos = sorted(carpeta.glob("frame_*.jpg"))



    if not archivos:



        return None



    n = len(archivos)



    cache_dur_key = f"p6_dur_{stem}"



    if cache_dur_key not in st.session_state:



        st.session_state[cache_dur_key] = obtener_duracion_video_s(Path(str(video_ref)))



    dur_video = float(st.session_state.get(cache_dur_key) or 0.0) or float(duracion_total_s or n * 1.5)



    mejor_path = archivos[0]



    mejor_dist = float("inf")



    for idx, img_path in enumerate(archivos, start=1):



        ts = dur_video * (idx - 0.5) / n



        dist = abs(ts - inicio_s)



        if dist < mejor_dist:



            mejor_dist = dist



            mejor_path = img_path



    return mejor_path



def _guardar_y_continuar_p6(proyecto: dict[str, Any]) -> None:



    """Sincroniza edits de planos desde `session_state` y avanza al Paso 7."""



    planos = proyecto.get("planos_con_prompts") or []



    for pl in planos:



        pid = pl.get("id")



        pkey = f"prompt_plano_{pid}"



        ekey = f"estado_plano_{pid}"



        if pkey in st.session_state:



            pl["prompt_completo"] = str(st.session_state[pkey])



        if ekey in st.session_state:



            pl["estado"] = str(st.session_state[ekey])



    proyecto["planos_con_prompts"] = planos



    marcar_paso_completo(proyecto, "animacion")



    proyecto["paso_actual"] = "titulo_portada"



    guardar_sesion_proyecto(proyecto)



def _render_paso_6_animacion(proyecto: dict[str, Any]) -> None:



    sid = proyecto["session_id"]



    estilo_data = proyecto.get("estilo_data") or {}



    scenes = (proyecto.get("breakdown") or {}).get("scenes") or []



    personajes = proyecto.get("personajes_completos") or []



    char_map = {str(p.get("id") or ""): p for p in personajes}



    col_tit, col_reg = st.columns([4, 1])



    with col_tit:



        st.header("Paso 6 ??????? Animación")



        st.caption("Revisión plano por plano con prompts ensamblados desde personajes, escenario y estilo.")



    with col_reg:



        st.write("")



        reensamblar = st.button(



            "🔄 Reensamblar",



            key=f"p6_reensamblar_{sid}",



            use_container_width=True,



        )



    if reensamblar or not proyecto.get("planos_con_prompts"):



        planos_base = construir_planos_con_prompts(proyecto)



        if reensamblar:



            with st.status("✨ Enriqueciendo prompts de animación con IA", expanded=True) as status_p6:



                try:



                    planos_base = enriquecer_prompts_animacion_ollama(



                        planos_base, estilo_data=estilo_data,



                        idioma=str(proyecto.get("idioma") or "es-419"),



                    )



                    status_p6.update(label="✨ Prompts de animación enriquecidos", state="complete", expanded=False)



                except Exception as exc_p6:  # noqa: BLE001



                    status_p6.update(label=f"⚠️ Usando prompts básicos ({exc_p6})", state="error", expanded=False)



        proyecto["planos_con_prompts"] = planos_base



        marcar_paso_completo(proyecto, "animacion")



        guardar_sesion_proyecto(proyecto)



        _limpiar_claves_widgets_prefijo("prompt_plano_")



        _limpiar_claves_widgets_prefijo("estado_plano_")



        if reensamblar:



            st.rerun()



    planos = proyecto.get("planos_con_prompts") or []



    if not planos:



        st.warning("No hay escenas en el desglose para construir los planos.")



        return



    total_s_ref = sum(int(s.get("duration_sec") or 6) for s in scenes) or sum(



        int(pl.get("duracion_s") or 6) for pl in planos



    )



    acum_s = 0.0



    hubo_cambio = False



    for i, pl in enumerate(planos):



        pid = pl["id"]



        dur_s = int(pl.get("duracion_s") or 6)



        inicio_plano_s = acum_s



        acum_s += dur_s



        with st.expander(f"ESCENA {pid} → {pl.get('titulo', '')} → {dur_s}s", expanded=False):



            col_izq, col_der = st.columns([2, 3])



            with col_izq:



                frame_path = _buscar_frame_mas_cercano(proyecto, inicio_plano_s, float(total_s_ref))



                if frame_path is not None and frame_path.is_file():



                    st.image(str(frame_path), caption=f"Frame ref ? Escena {pid}", use_column_width=True)



                else:



                    categoria = str(estilo_data.get("categoria") or "Realistas")



                    c1, c2, _ = _CATEGORIA_PALETAS.get(categoria, ("#1F2937", "#3B82F6", "????"))



                    st.markdown(



                        f"""



                        <div style="height:175px; border-radius:12px; background:linear-gradient(135deg, {c1} 0%, {c2} 100%); display:flex; flex-direction:column; align-items:center; justify-content:center; color:#FFFFFF; margin-bottom:8px; box-shadow:inset 0 0 0 1px rgba(255,255,255,0.18);">



                            <div style="font-size:46px;font-weight:800;line-height:1;">#{pid}</div>



                            <div style="font-size:12px;opacity:0.85;margin-top:6px;">ESCENA {pid}</div>



                        </div>



                        """,



                        unsafe_allow_html=True,



                    )



                presentes = [



                    f"{cid} ({char_map[cid]['nombre']})" if cid in char_map else str(cid)



                    for cid in (pl.get("characters_present") or [])



                ]



                if presentes:



                    st.markdown(



                        _render_chips_html(presentes, acento="#10B981"),



                        unsafe_allow_html=True,



                    )



                st.caption(f"Escenario: {pl.get('escenario', '???????')}")



                st.caption(f"Encuadre: {pl.get('encuadre', '???????')}")



            with col_der:



                nuevo_prompt = st.text_area(



                    "???? Prompt completo",



                    value=str(pl.get("prompt_completo") or ""),



                    height=160,



                    key=f"prompt_plano_{pid}",



                )



                if st.button("???????? Copiar", key=f"p6_copy_{sid}_{pid}"):



                    copiar_al_portapapeles(nuevo_prompt)



                    st.session_state[f"p6_copied_{sid}_{pid}"] = True



                if st.session_state.pop(f"p6_copied_{sid}_{pid}", False):



                    st.success("Prompt copiado al portapapeles.")



                if pl.get("director_notes"):



                    st.caption(f"???? Dirección: {pl['director_notes']}")



                estados_opts = ["pendiente", "generado", "aprobado"]



                estado_actual = str(pl.get("estado") or "pendiente")



                idx_est = estados_opts.index(estado_actual) if estado_actual in estados_opts else 0



                nuevo_estado = st.selectbox(



                    "Estado",



                    options=estados_opts,



                    index=idx_est,



                    key=f"estado_plano_{pid}",



                )



                st.button(



                    "???? Generar imagen (próximamente)",



                    key=f"p6_btn_gen_{sid}_{pid}",



                    disabled=True,



                )



                if nuevo_prompt != pl.get("prompt_completo") or nuevo_estado != pl.get("estado"):



                    proyecto["planos_con_prompts"][i]["prompt_completo"] = nuevo_prompt



                    proyecto["planos_con_prompts"][i]["estado"] = nuevo_estado



                    hubo_cambio = True



    if hubo_cambio:



        guardar_sesion_proyecto(proyecto)



    st.divider()



    aprobados = sum(1 for p in planos if p.get("estado") == "aprobado")



    total_s = sum(int(p.get("duracion_s") or 0) for p in planos)



    c_m1, c_m2 = st.columns(2)



    c_m1.metric("Planos aprobados", f"{aprobados}/{len(planos)}")



    c_m2.metric("Duración total", f"{total_s}s")



    st.button(



        "Guardar y continuar ???????",



        type="primary",



        key=f"p6_btn_continuar_{sid}",



        on_click=_guardar_y_continuar_p6,



        args=(proyecto,),



        use_container_width=True,



    )



# --- NUEVO PASO 7 ---



# Paso 7 ??????? Título y Portada



# ---------------------------------------------------------------------------



SCHEMA_TITULOS: dict[str, Any] = {



    "type": "object",



    "properties": {



        "titulo_1": {"type": "string"},



        "titulo_2": {"type": "string"},



        "titulo_3": {"type": "string"},



        "descripcion_portada": {"type": "string"},



        "hashtags": {"type": "array", "items": {"type": "string"}},



    },



    "required": ["titulo_1", "titulo_2", "titulo_3", "descripcion_portada", "hashtags"],



}



def generar_titulos_ollama(



    proyecto: dict[str, Any],



    chat_fn: Optional[Callable[..., Any]] = None,



) -> dict[str, Any]:



    """Genera títulos y portada vía orquestador LLM (Groq -> Gemini -> Ollama)."""



    if chat_fn is None:



        try:



            from llm import orchestrator as _orch



            from llm.steps import build_titulos_request as _build



            _req = _build(proyecto, provider="groq")



            _resp = _orch.call("titulos", _req, ficha=proyecto.get("ficha_maestra") or {})



            if isinstance(_resp.parsed_json, dict) and _resp.parsed_json.get("titulo_1"):



                raw = _resp.parsed_json



                hashtags = [



                    h if str(h).startswith("#") else f"#{str(h).strip()}"



                    for h in (raw.get("hashtags") or []) if str(h).strip()



                ]



                return {



                    "titulo_1": str(raw.get("titulo_1") or "").strip(),



                    "titulo_2": str(raw.get("titulo_2") or "").strip(),



                    "titulo_3": str(raw.get("titulo_3") or "").strip(),



                    "descripcion_portada": str(raw.get("descripcion_portada") or "").strip(),



                    "hashtags": hashtags or ["#tiktok", "#historia", "#viral"],



                }



        except Exception as _orch_err:  # noqa: BLE001



            import logging



            logging.getLogger(__name__).warning("Orquestador títulos falló, usando Ollama: %s", _orch_err)



    """Genera 3 títulos virales, descripción de portada y hashtags con `qwen3:4b`."""



    version = proyecto.get("version_elegida") or {}



    tesis = str(



        proyecto.get("tesis_editada")



        or version.get("tesis_central")



        or (proyecto.get("ficha_maestra") or {}).get("tesis_central")



        or "Historia viral para TikTok"



    )



    estilo_nombre = str((proyecto.get("estilo_data") or {}).get("nombre") or proyecto.get("estilo_id") or "")



    idioma = str(proyecto.get("idioma") or "es-419")



    sistema = (



        "Eres un especialista en títulos virales y retención para TikTok.\n"



        f"Genera 3 opciones de título distintas, una descripción de portada llamativa y 4-6 hashtags en {idioma}.\n"



        "Devuelve ÚNICAMENTE un JSON válido con `titulo_1`, `titulo_2`, `titulo_3`, `descripcion_portada` y `hashtags`."



    )



    usuario = (



        f"Idioma: {idioma}\n"



        f"Estilo visual: {estilo_nombre}\n"



        f"Tesis central: {tesis}\n"



        f"Sinopsis: {version.get('sinopsis', '')}\n"



        "Genera los 3 títulos, la descripción de portada y los hashtags."



    )



    mensajes = [



        {"role": "system", "content": sistema},



        {"role": "user", "content": usuario},



    ]



    ultimo_error: Optional[Exception] = None



    for intento in range(1, OLLAMA_MAX_RETRIES + 1):



        kwargs = {



            "model": OLLAMA_MODEL_MAIN,



            "messages": mensajes,



            "format": SCHEMA_TITULOS,



            "options": {"temperature": 0.4},



            "keep_alive": OLLAMA_KEEPALIVE_S,



        }



        try:



            resp = chat_fn(**kwargs) if chat_fn is not None else _ollama_chat_con_timeout(kwargs)



            contenido = (



                resp["message"]["content"]



                if isinstance(resp, dict)



                else resp.message.content



            )



            crudo = json.loads(contenido)



            if not isinstance(crudo, dict):



                raise ValueError("La respuesta de títulos no es un objeto JSON.")



            hashtags = [



                h if str(h).startswith("#") else f"#{str(h).strip()}"



                for h in (crudo.get("hashtags") or [])



                if str(h).strip()



            ]



            return {



                "titulo_1": str(crudo.get("titulo_1") or tesis[:80]).strip(),



                "titulo_2": str(crudo.get("titulo_2") or f"?Qué pasí con {tesis[:50]}?").strip(),



                "titulo_3": str(crudo.get("titulo_3") or f"No creerás esto: {tesis[:50]}").strip(),



                "descripcion_portada": str(crudo.get("descripcion_portada") or "").strip(),



                "hashtags": hashtags or ["#tiktok", "#historia", "#viral"],



            }



        except Exception as exc:  # noqa: BLE001



            ultimo_error = exc



            if intento < OLLAMA_MAX_RETRIES:



                time.sleep(0.5)



    raise RuntimeError(f"No se pudieron generar los títulos con Ollama: {ultimo_error}")



def _elegir_titulo_p7(proyecto: dict[str, Any], titulo_n: str) -> None:



    """Callback pre-render al elegir una de las 3 tarjetas de título."""



    proyecto["titulo_elegido"] = titulo_n



    st.session_state["titulo_editado"] = titulo_n



    marcar_paso_completo(proyecto, "titulo_portada")



    guardar_sesion_proyecto(proyecto)



def _guardar_y_continuar_p7(proyecto: dict[str, Any]) -> None:



    """Guarda título, descripción y hashtags desde `session_state` y avanza al Paso 8."""



    titulo = str(st.session_state.get("titulo_editado") or proyecto.get("titulo_elegido") or "").strip()



    if not titulo:



        st.session_state["p7_aviso_titulo_vacio"] = True



        return



    proyecto["titulo_elegido"] = titulo



    proyecto["descripcion_portada"] = str(st.session_state.get("desc_portada_input") or "").strip()



    proyecto["hashtags"] = [



        h.strip()



        for h in str(st.session_state.get("hashtags_input") or "").split("\n")



        if h.strip()



    ]



    marcar_paso_completo(proyecto, "titulo_portada")



    proyecto["paso_actual"] = "publicacion"



    guardar_sesion_proyecto(proyecto)



def _render_paso_7_titulo_portada(proyecto: dict[str, Any]) -> None:



    sid = proyecto["session_id"]



    err_key = f"p7_error_{sid}"



    col_tit, col_reg = st.columns([4, 1])



    with col_tit:



        st.header("Paso 7 ??????? Título y Portada")



        st.caption("Elige o edita el título final, descripción de portada, hashtags y vista previa 9:16.")



    with col_reg:



        st.write("")



        regenerar_tit = st.button(



            "🔄 Regenerar",



            key=f"p7_regenerar_{sid}",



            use_container_width=True,



        )



    titulos_actuales = proyecto.get("l7a_titulos") or {}



    if not regenerar_tit and not titulos_actuales.get("titulo_1"):



        cp = leer_checkpoint(proyecto.get("run_id") or "")



        titulos_cp = cp.get("titulos") or {}



        if isinstance(titulos_cp, dict) and titulos_cp.get("titulo_1"):



            titulos_actuales = titulos_cp



            proyecto["l7a_titulos"] = titulos_actuales



            if not proyecto.get("descripcion_portada"):



                proyecto["descripcion_portada"] = str(titulos_cp.get("descripcion_portada") or "")



            if not proyecto.get("hashtags"):



                proyecto["hashtags"] = list(titulos_cp.get("hashtags") or [])



            guardar_sesion_proyecto(proyecto)



    if regenerar_tit or (not titulos_actuales.get("titulo_1") and not st.session_state.get(err_key)):



        with st.status("Generando opciones de título y portada con qwen3:4bé????", expanded=True) as status:



            try:



                nuevos_tit = generar_titulos_ollama(proyecto)



                proyecto["l7a_titulos"] = nuevos_tit



                if regenerar_tit or not proyecto.get("descripcion_portada"):



                    proyecto["descripcion_portada"] = nuevos_tit.get("descripcion_portada", "")



                    st.session_state["desc_portada_input"] = proyecto["descripcion_portada"]



                if regenerar_tit or not proyecto.get("hashtags"):



                    proyecto["hashtags"] = list(nuevos_tit.get("hashtags") or [])



                    st.session_state["hashtags_input"] = "\n".join(proyecto["hashtags"])



                guardar_sesion_proyecto(proyecto)



                st.session_state.pop(err_key, None)



                status.update(label="?????? Títulos generados", state="complete", expanded=False)



                titulos_actuales = nuevos_tit



            except Exception as exc:  # noqa: BLE001



                st.session_state[err_key] = str(exc)



                status.update(label="?????? Error al generar títulos", state="error", expanded=True)



    if st.session_state.get(err_key):



        st.warning(f"No se pudieron generar sugerencias automáticas ({st.session_state.pop(err_key)}). Puedes escribir tu título manualmente.")



    if st.session_state.pop("p7_aviso_titulo_vacio", False):



        st.error("Elige una opción o escribe un título antes de continuar.")



    col_izq, col_der = st.columns([55, 45])



    with col_izq:



        st.markdown("### Elige un título")



        titulo_elegido_actual = str(



            st.session_state.get("titulo_editado") or proyecto.get("titulo_elegido") or ""



        )



        opciones_tit = [



            str(titulos_actuales.get(k) or "").strip()



            for k in ("titulo_1", "titulo_2", "titulo_3")



            if str(titulos_actuales.get(k) or "").strip()



        ]



        for idx, titulo_n in enumerate(opciones_tit, start=1):



            es_sel = titulo_elegido_actual.strip() == titulo_n



            with st.container(border=True):



                if es_sel:



                    st.markdown(



                        "<div style='border:2px solid #2563EB;border-radius:8px;padding:6px 10px;background:rgba(37,99,235,0.10);margin-bottom:6px;color:#2563EB;font-weight:700;font-size:12px;'>?????? Título seleccionado</div>",



                        unsafe_allow_html=True,



                    )



                st.markdown(f"**{titulo_n}**")



                st.button(



                    "?????? Elegido" if es_sel else "Elegir este título",



                    key=f"p7_btn_titulo_{sid}_{idx}",



                    type="primary" if es_sel else "secondary",



                    on_click=_elegir_titulo_p7,



                    args=(proyecto, titulo_n),



                )



        titulo_elegido_key = str(



            st.session_state.get("titulo_editado", proyecto.get("titulo_elegido") or "")



        )



        titulo_editado = st.text_input(



            "???????? Editar título elegido",



            value=titulo_elegido_key,



            key="titulo_editado",



        )



        desc_portada = st.text_area(



            "Descripción de portada",



            value=str(proyecto.get("descripcion_portada") or ""),



            key="desc_portada_input",



            height=80,



        )



        hashtags_txt = st.text_area(



            "Hashtags (uno por línea)",



            value="\n".join(str(h) for h in (proyecto.get("hashtags") or [])),



            key="hashtags_input",



            height=80,



        )



        # Sincronizar cambios en tiempo real al dict del proyecto



        hashtags_list = [h.strip() for h in hashtags_txt.split("\n") if h.strip()]



        if (



            titulo_editado != proyecto.get("titulo_elegido")



            or desc_portada != proyecto.get("descripcion_portada")



            or hashtags_list != (proyecto.get("hashtags") or [])



        ):



            proyecto["titulo_elegido"] = titulo_editado.strip()



            proyecto["descripcion_portada"] = desc_portada.strip()



            proyecto["hashtags"] = hashtags_list



            marcar_paso_completo(proyecto, "titulo_portada")



            guardar_sesion_proyecto(proyecto)



    with col_der:



        st.markdown("### Vista previa TikTok 9:16")



        titulo_preview = html.escape(



            (st.session_state.get("titulo_editado") or proyecto.get("titulo_elegido") or "Tu título aquí")[:80]



        )



        hashtags_preview = [



            html.escape(h.strip()) for h in hashtags_txt.split("\n") if h.strip()



        ][:5]



        estilo_icono = _ESTILO_ICONOS.get(str(proyecto.get("estilo_id") or ""), "🎨")



        st.markdown(



            f"""



            <div style="width:200px; height:355px; background:#000; border-radius:12px; margin:0 auto; position:relative; overflow:hidden; display:flex; flex-direction:column; justify-content:flex-end; padding:12px; box-shadow:0 4px 20px rgba(0,0,0,0.5);">



                <div style="font-size:48px;text-align:center;position:absolute;top:40%;left:50%;transform:translate(-50%,-50%)">{estilo_icono}</div>



                <div style="color:#fff;font-size:12px;opacity:0.7;margin-bottom:4px">@usuario</div>



                <div style="color:#fff;font-weight:700;font-size:13px;margin-bottom:6px;line-height:1.3">{titulo_preview}</div>



                <div style="color:#fff;font-size:11px;opacity:0.85">{" ".join(hashtags_preview)}</div>



                <div style="display:flex;justify-content:space-around;margin-top:8px;color:#fff;font-size:11px">



                    <span>????? 0</span><span>?????? 0</span><span>??? 0</span>



                </div>



            </div>



            """,



            unsafe_allow_html=True,



        )



    st.divider()



    st.button(



        "Guardar y continuar ???????",



        type="primary",



        key=f"p7_btn_continuar_{sid}",



        on_click=_guardar_y_continuar_p7,



        args=(proyecto,),



        use_container_width=True,



    )



# --- NUEVO PASO 8 ---



# Paso 8 → Publicación y Exportación de Kit Completo



# ---------------------------------------------------------------------------



def generar_guion_md(proyecto: dict[str, Any]) -> str:



    """Genera el archivo `guion.md` completo con escenas, acciones y diálogos."""



    titulo = proyecto.get("titulo_elegido") or "Guion"



    duracion_default = (proyecto.get("breakdown") or {}).get("total_seconds", 72)



    lineas = [



        f"# {titulo}\n",



        f"**Estilo:** {proyecto.get('estilo_id', '')}  ",



        f"**Duración:** {proyecto.get('duracion_s', duracion_default)}s  ",



        f"**Idioma:** {proyecto.get('idioma', 'es-419')}\n",



        "---\n",



        f"**Tesis:** {(proyecto.get('version_elegida') or {}).get('tesis_central', '')}\n",



    ]



    for escena in (proyecto.get("breakdown") or {}).get("scenes", []):



        lineas.append(



            f"\n## ESCENA {escena['id']} · {escena.get('titulo', '')} ({escena.get('duration_sec', 0)}s)"



        )



        lineas.append(f"*{escena.get('action', '')}*\n")



        for d in escena.get("dialogues", []):



            lineas.append(f"**{d['character_id']}:** {d['text']}\n")



    return "\n".join(lineas)



def generar_zip_kit(proyecto: dict[str, Any]) -> io.BytesIO:



    """Empaqueta los 5 archivos del kit de producción en un ZIP en memoria."""



    buf = io.BytesIO()



    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:



        zf.writestr("guion.md", generar_guion_md(proyecto))



        zf.writestr(



            "personajes.json",



            json.dumps(proyecto.get("personajes_completos", []), ensure_ascii=False, indent=2),



        )



        zf.writestr(



            "escenarios.json",



            json.dumps(proyecto.get("escenarios", []), ensure_ascii=False, indent=2),



        )



        zf.writestr(



            "planos.json",



            json.dumps(proyecto.get("planos_con_prompts", []), ensure_ascii=False, indent=2),



        )



        zf.writestr(



            "metadata.json",



            json.dumps(



                {



                    "titulo": proyecto.get("titulo_elegido", ""),



                    "descripcion_portada": proyecto.get("descripcion_portada", ""),



                    "hashtags": proyecto.get("hashtags", []),



                    "estilo": proyecto.get("estilo_id", ""),



                    "duracion_s": proyecto.get("duracion_s", 72),



                    "idioma": proyecto.get("idioma", "es-419"),



                    "session_id": proyecto.get("session_id", ""),



                },



                ensure_ascii=False,



                indent=2,



            ),



        )



    buf.seek(0)



    return buf



def _render_paso_8_publicacion(proyecto: dict[str, Any]) -> None:



    sid = proyecto.get("session_id") or "kit"



    if "publicacion" not in (proyecto.get("pasos_completos") or []):



        marcar_paso_completo(proyecto, "publicacion")



        guardar_sesion_proyecto(proyecto)



    st.header("Paso 8 → Publicación y Exportación")



    st.caption("Tu kit de producción completo está listo para copiar o descargar en ZIP.")



    # Sección 1 → Resumen en 4 métricas



    c1, c2, c3, c4 = st.columns(4)



    c1.metric("Estilo", str(proyecto.get("estilo_id") or "???????"))



    c2.metric("Duración", f"{proyecto.get('duracion_s', 72)}s")



    c3.metric("Escenas", str(len((proyecto.get("breakdown") or {}).get("scenes", []))))



    c4.metric("Personajes", str(len(proyecto.get("personajes_completos") or [])))



    st.divider()



    # Sección 2 ??????? Kit completo en tabs



    guion_txt = generar_guion_md(proyecto)



    personajes_txt = json.dumps(



        proyecto.get("personajes_completos", []), ensure_ascii=False, indent=2



    )



    escenarios_txt = json.dumps(



        proyecto.get("escenarios", []), ensure_ascii=False, indent=2



    )



    planos_txt = json.dumps(



        proyecto.get("planos_con_prompts", []), ensure_ascii=False, indent=2



    )



    metadata_txt = json.dumps(



        {



            "titulo": proyecto.get("titulo_elegido", ""),



            "descripcion_portada": proyecto.get("descripcion_portada", ""),



            "hashtags": proyecto.get("hashtags", []),



            "estilo": proyecto.get("estilo_id", ""),



            "duracion_s": proyecto.get("duracion_s", 72),



            "idioma": proyecto.get("idioma", "es-419"),



        },



        ensure_ascii=False,



        indent=2,



    )



    tab_specs = [



        ("??????? Guion", "guion", guion_txt, "markdown"),



        ("?????? Personajes", "personajes", personajes_txt, "json"),



        ("?????????? Escenarios", "escenarios", escenarios_txt, "json"),



        ("???? Planos", "planos", planos_txt, "json"),



        ("???????? Metadata", "metadata", metadata_txt, "json"),



    ]



    tabs = st.tabs([t[0] for t in tab_specs])



    for tab, (_, clave_tab, contenido, lenguaje) in zip(tabs, tab_specs):



        with tab:



            if st.button("???????? Copiar", key=f"p8_copy_{sid}_{clave_tab}"):



                copiar_al_portapapeles(contenido)



                st.success("Contenido copiado al portapapeles.")



            st.code(contenido, language=lenguaje)



    st.divider()



    zip_buf = generar_zip_kit(proyecto)



    st.download_button(



        "?????? Exportar kit completo (.zip)",



        data=zip_buf,



        file_name=f"kit_{sid}.zip",



        mime="application/zip",



        type="primary",



        use_container_width=True,



    )



    if st.button("???? Nuevo proyecto", key=f"p8_nuevo_proyecto_{sid}", use_container_width=True):



        nuevo = crear_proyecto_nuevo()



        st.session_state["proyecto"] = nuevo



        _limpiar_claves_ui_sesion()



        guardar_sesion_proyecto(nuevo)



        st.rerun()



# ---------------------------------------------------------------------------



# Vista de respaldo (en caso de paso desconocido)



# ---------------------------------------------------------------------------



def _render_paso_pendiente(proyecto: dict[str, Any]) -> None:



    paso_id = proyecto.get("paso_actual") or "inicio"



    st.header(f"Paso desconocido ??????? {paso_id}")



    if st.button("???? Volver a Inicio", key="btn_volver_inicio"):



        proyecto["paso_actual"] = "inicio"



        guardar_sesion_proyecto(proyecto)



        st.rerun()



# ---------------------------------------------------------------------------



# Punto de entrada principal



# ---------------------------------------------------------------------------



def main() -> None:



    """Punto de entrada de la interfaz Streamlit V2."""



    st.set_page_config(page_title="TikTok AI Kit V2", layout="wide")



    st.title("TikTok AI Kit ? Estudio V2")



    if "proyecto" not in st.session_state or not isinstance(st.session_state["proyecto"], dict):



        proyecto = crear_proyecto_nuevo()



        st.session_state["proyecto"] = proyecto



        guardar_sesion_proyecto(proyecto)



    else:



        proyecto = st.session_state["proyecto"]



        _sincronizar_pasos_completos(proyecto)



    _render_sidebar(proyecto)



    _render_barra_progreso(proyecto)



    paso_actual = proyecto.get("paso_actual") or "inicio"



    if paso_actual == "inicio":



        _render_paso_0_inicio(proyecto)



    elif paso_actual == "estilo":



        _render_paso_1_estilo(proyecto)



    elif paso_actual == "historia":



        _render_paso_2_historia(proyecto)



    elif paso_actual == "desglose":



        _render_paso_3_desglose(proyecto)



    elif paso_actual == "personajes":



        _render_paso_4_personajes(proyecto)



    elif paso_actual == "escenarios":



        _render_paso_5_escenarios(proyecto)



    elif paso_actual == "animacion":



        _render_paso_6_animacion(proyecto)



    elif paso_actual == "titulo_portada":



        _render_paso_7_titulo_portada(proyecto)



    elif paso_actual == "publicacion":



        _render_paso_8_publicacion(proyecto)



    else:



        _render_paso_pendiente(proyecto)



if __name__ == "__main__":



    main()



