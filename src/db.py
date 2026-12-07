"""
src/db.py
Gestión de sesiones, SQLite y catálogo de estilos.
Extraído de app_v2.py para separar lógica de UI.

Uso:
    from db import crear_proyecto_nuevo, guardar_sesion_proyecto, cargar_sesion_proyecto
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

# Rutas base (mismas que app_v2.py, resueltas desde este archivo)
_THIS_DIR = Path(__file__).resolve().parent
ROOT_DIR = _THIS_DIR.parent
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

def cargar_catalogo_estilos(catalogo_path: Path = ESTILOS_CATALOGO_PATH) -> list[dict[str, Any]]:

    """Lee `data/estilos_catalogo.json` en UTF-8."""

    if not catalogo_path.is_file():

        return []

    raw = json.loads(catalogo_path.read_text(encoding="utf-8"))

    return raw if isinstance(raw, list) else []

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
