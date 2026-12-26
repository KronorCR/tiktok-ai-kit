"""
src/pipeline_utils.py
Funciones de pipeline, checkpoint, video y validación de pasos.
Extraído de app_v2.py para separar lógica de UI.

Uso:
    from pipeline_utils import leer_checkpoint, obtener_resultado_bd, validar_paso_completo
"""
from __future__ import annotations

import html
import json
import os
import re
import sqlite3
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

# Importa constantes de rutas desde db (única fuente de verdad)
from constants import (
    ROOT_DIR, DATA_DIR, SESSIONS_DIR, DB_PATH,
    INPUT_VIDEOS_DIR, PREPROCESSED_DIR,
    ESTILOS_CATALOGO_PATH, ESTILOS_PREVIEW_DIRS, CUSTOM_STYLES_DIR,
    get_db_path,
)

# Constantes adicionales de pipeline
# CHECKPOINTS_DIR se resuelve con get_checkpoints_dir() en tiempo de llamada
MAIN_SCRIPT = ROOT_DIR / "src" / "main.py"

# Constantes de dominio compartidas
from constants import (  # noqa: E402
    MODOS_INFO, ROLES_VALIDOS, HOOK_CATEGORIAS_VALIDAS,
    OLLAMA_TIMEOUT_S, OLLAMA_MODEL_MAIN, FFMPEG_BIN, FFPROBE_BIN,
    MAX_FRAMES_GEMINI, VIDEO_EXTENSIONS, IMAGE_EXTENSIONS,
    PASOS_IDS, PASOS_FLUJO, DURACION_DEFAULT_S,
)
from constants import (  # noqa: E402
    get_checkpoints_dir,
    get_preprocessed_dir,
)

from pydantic import ValidationError  # noqa: E402

from schemas_v2 import (  # noqa: E402
    FichaMaestraGemini,
    VersionHistoria,
    _RE_RUN_ID,
    _RE_STEP,
    _RE_SUBSTAGE,
    _STEP_PROGRESS,
    _SUBSTAGE_INFO,
)


# ========================================================================
# FASE 3: Normalización de especies
# ========================================================================


def _normalizar_especie(especie_raw: str) -> str:
    """Normaliza nombres de especies a forma canónica para prevenir divergencias.
    
    Args:
        especie_raw: especie tal como viene del LLM (ej: "Delfín", "cetaceo")
    
    Returns:
        Especie normalizada (ej: "delfín")
    
    Ejemplos:
        "Delfín" → "delfín"
        "cetaceo" → "delfín"
        "TIBURON" → "tiburón"
        "Escualo" → "tiburón"
        "Pulpo gigante" → "pulpo"
    """
    if not especie_raw:
        return ""
    
    # Normalizar a minúsculas y quitar espacios extra
    normalizado = especie_raw.strip().lower()
    
    # Mapa de sinónimos → forma canónica
    normalizaciones = {
        # Cetáceos
        "cetaceo": "delfín",
        "cetáceo": "delfín",
        "ballena": "ballena",
        "orca": "orca",
        
        # Tiburones
        "tiburon": "tiburón",
        "escualo": "tiburón",
        "jaqueton": "tiburón",
        "tiburón blanco": "tiburón",
        "tiburón tigre": "tiburón",
        
        # Pulpos
        "octopus": "pulpo",
        "cefalopodo": "pulpo",
        "cefalópodo": "pulpo",
        "pulpo gigante": "pulpo",
        
        # Peces genéricos
        "pescado": "pez",
        "pececito": "pez",
        
        # Tortugas
        "tortuga marina": "tortuga",
        "quelonio": "tortuga",
        
        # Medusas
        "aguamala": "medusa",
        "aguamala": "medusa",
        
        # Rayas
        "manta": "raya",
        "manta raya": "raya",
        
        # Cangrejos
        "cangrejo ermitaño": "cangrejo",
        "jaiba": "cangrejo",
        
        # Caballitos
        "caballito de mar": "caballito de mar",
        "hipocampo": "caballito de mar",
    }
    
    # Buscar match exacto
    if normalizado in normalizaciones:
        return normalizaciones[normalizado]
    
    # Buscar match parcial (ej: "pulpo rojo" → "pulpo")
    for sinonimo, canonica in normalizaciones.items():
        if sinonimo in normalizado:
            return canonica
    
    # Si no hay match, devolver normalizado simple (minúsculas, sin espacios extra)
    return normalizado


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

        return isinstance(elegida, dict) and bool(elegida.get("sinopsis")) and bool(elegida.get("titulo"))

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


# Claves del proyecto que dependen de cada paso.
# Al invalidar desde un paso, se borran todas las claves de ese paso en adelante.
_CLAVES_POR_PASO: dict[str, list[str]] = {
    "inicio":         ["video_referencia", "ficha_maestra", "ficha_expandida", "duracion_s", "total_planos", "run_id", "l7a_titulos"],
    "estilo":         ["estilo_id", "estilo_data", "estilo_custom_imagen", "estilo_custom_notas"],
    "historia":       ["versiones", "versiones_generadas", "version_elegida", "excluded_angles", "tesis_editada"],
    "desglose":       ["breakdown", "breakdown_editado"],
    "personajes":     ["personajes_borrador", "personajes_completos", "personajes_editados", "personajes_enriquecidos", "nota_coherencia_grupal", "imagenes_personajes"],
    "escenarios":     ["escenarios_borrador", "escenarios", "escenarios_enriquecidos", "imagenes_escenarios"],
    "animacion":      ["planos_con_prompts", "animacion_data", "clips_veo"],
    "titulo_portada": ["titulo_elegido", "descripcion_portada", "hashtags", "titulos_generados", "portada_data"],
    "publicacion":    [],
}


def invalidar_desde(proyecto: dict[str, Any], desde_paso: str) -> list[str]:
    """Elimina del proyecto todas las claves downstream del paso indicado.

    Incluye el propio paso y todos los que siguen en PASOS_IDS.
    Devuelve la lista de claves eliminadas (útil para logging/tests).

    Uso típico: al cambiar el video o el modo, llamar
        invalidar_desde(proyecto, "inicio")
    para que el pipeline empiece limpio desde ese punto.
    """
    if desde_paso not in PASOS_IDS:
        return []

    idx = PASOS_IDS.index(desde_paso)
    pasos_afectados = PASOS_IDS[idx:]

    # Desmarcar pasos downstream
    completos = set(proyecto.get("pasos_completos") or [])
    for pid in pasos_afectados:
        completos.discard(pid)
    proyecto["pasos_completos"] = [pid for pid in PASOS_IDS if pid in completos]

    # Eliminar claves de datos
    eliminadas: list[str] = []
    for pid in pasos_afectados:
        for clave in _CLAVES_POR_PASO.get(pid, []):
            if clave in proyecto:
                del proyecto[clave]
                eliminadas.append(clave)

    return eliminadas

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

        resultado["message"] = "✓ Kit generado"

        return resultado

    if texto.startswith("✗") or texto.startswith("ERR_"):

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

            or "Sin descripción"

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

    checkpoints_dir: Optional[Path] = None,

) -> dict[str, Any]:

    """Lee `<checkpoints_dir>/<run_id>.json` y extrae esqueleto, personajes y títulos."""
    checkpoints_dir = checkpoints_dir or get_checkpoints_dir()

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

    db_path: Optional[Path] = None,

) -> dict[str, Any]:

    """Consulta guion y estado de un `run_id` desde SQLite (`viral.db`)."""

    if db_path is None:
        db_path = get_db_path()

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

    db_path: Optional[Path] = None,

    limit: int = 10,

) -> list[dict[str, Any]]:

    """Devuelve los últimos `limit` runs completados de `proyectos`."""

    if db_path is None:
        db_path = get_db_path()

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

    preprocessed_dir: Optional[Path] = None,

) -> list[dict[str, Any]]:

    """

    Devuelve micro-fotogramas del video (cada 1-2s, máx 60 frames).

    Reutiliza los frames ya generados por el preprocesador o los extrae con ffmpeg.

    """
    preprocessed_dir = preprocessed_dir or get_preprocessed_dir()

    if not video_path.is_file():

        return []

    carpeta_base = preprocessed_dir / video_path.stem

    carpeta_pre = carpeta_base / "frames"

    carpeta_gemini = carpeta_base / "frames_gemini"

    duracion_s = obtener_duracion_video_s(video_path)

    # 1) Reutilizar frames si ya existen de una corrida previa

    existentes = sorted(carpeta_pre.glob("frame_*.jpg")) if carpeta_pre.is_dir() else []

    # Si no están en disco, intentar descargar desde R2
    if not existentes:
        try:
            import storage as _st
            if _st.is_cloud_mode():
                prefix = "preprocessed/" + video_path.stem + "/frames/"
                keys = _st.list_files(prefix)
                if keys:
                    carpeta_pre.mkdir(parents=True, exist_ok=True)
                    for key in sorted(keys):
                        if not key.endswith(".jpg"):
                            continue
                        dst = carpeta_pre / Path(key).name
                        if not dst.is_file():
                            data = _st.read_file(key)
                            if data:
                                dst.write_bytes(data)
                    existentes = sorted(carpeta_pre.glob("frame_*.jpg"))
        except Exception:
            pass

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

        # Subir frames_gemini a R2 (best-effort)
        try:
            import storage as _st
            if _st.is_cloud_mode():
                try:
                    data_root = get_preprocessed_dir().parent
                    for f in extraidos:
                        p = f["path"]
                        if isinstance(p, Path) and p.is_file():
                            rel = p.resolve().relative_to(data_root.resolve())
                            key = str(rel).replace("\\", "/")
                            _st.write_file(key, p.read_bytes(), "image/jpeg")
                    # subir también el meta JSON
                    rel_meta = meta_path.resolve().relative_to(data_root.resolve())
                    _st.write_text(str(rel_meta).replace("\\", "/"),
                                   meta_path.read_text(encoding="utf-8"))
                except Exception:
                    pass
        except Exception:
            pass

    return extraidos

def asociar_encuadre_a_frame(timestamp_s: float, planos: list[dict[str, Any]]) -> str:

    """Busca qué plano cubre `timestamp_s` para etiquetar el tipo de plano en la grilla."""

    for p in planos:

        ini = _parsear_mmss(str(p.get("inicio") or ""))

        fin = _parsear_mmss(str(p.get("fin") or ""))

        if ini >= 0 and fin >= ini and ini <= timestamp_s <= fin:

            return str(p.get("encuadre") or "Plano")

    return "Por analizar"

def boton_copiar(texto: str, etiqueta: str = "📋 Copiar prompt", key: str = "") -> None:
    """Botón de copia dentro del iframe -- el clic es gesto válido para el navegador.

    navigator.clipboard.writeText funciona en Safari, Firefox y Chrome sin rerun.
    Muestra el resultado real: '✓ Copiado' o '[ ] No se pudo'.
    """
    import json
    import streamlit.components.v1 as components

    payload = json.dumps(texto).replace("</", "<\\/")
    btn_id = f"b_{abs(hash(key or texto[:40]))}"
    components.html(f"""
    <button id="{btn_id}" style="width:100%;padding:8px 12px;border-radius:8px;
      border:1px solid #6366F1;background:transparent;color:#E2E8F0;
      cursor:pointer;font-size:13px">{etiqueta}</button>
    <script>
    (function() {{
      const t = {payload};
      const b = document.getElementById('{btn_id}');
      const lbl = b.textContent;
      const show = m => {{ b.textContent = m; setTimeout(() => b.textContent = lbl, 2200); }};
      b.onclick = async () => {{
        try {{ await navigator.clipboard.writeText(t); return show('\u2713 Copiado'); }} catch (e) {{}}
        const ta = document.createElement('textarea');
        ta.value = t; ta.style.position='fixed'; ta.style.opacity='0';
        document.body.appendChild(ta); ta.focus(); ta.select();
        let done = false;
        try {{ done = document.execCommand('copy'); }} catch (e) {{}}
        document.body.removeChild(ta);
        show(done ? '\u2713 Copiado' : '[ ] No se pudo \u2014 usa el \u00edcono del bloque de c\u00f3digo');
      }};
    }})();
    </script>""", height=44)

def asegurar_imagen_local(sid: str, ruta: str) -> "Optional[Path]":
    """Devuelve un Path real en disco. Si no está, lo descarga de R2 (1 GET).

    Usar para existencia y galería: cuesta microsegundos si ya está en disco,
    1 GET la primera vez tras un reinicio de Railway.
    
    Args:
        sid: Session ID
        ruta: Puede ser:
            - Key de R2: "imagenes/44653a440f04/personaje_frutimelón_paste.png"
            - Ruta absoluta: "/app/data/imagenes/44653a440f04/personaje_frutimelón_paste.png"
            - Ruta relativa: "data/sessions/44653a440f04/personaje.jpg"
    
    Returns:
        Path local válido o None si no se pudo obtener
    """
    from pathlib import Path as _Path
    from llm import config as _cfg  # type: ignore
    
    # 1. Si ruta es key de R2 (empieza con "imagenes/sid/"), convertir a Path local
    if ruta.startswith("imagenes/"):
        # Extraer nombre de archivo de la key de R2
        # "imagenes/44653a440f04/personaje_frutimelón_paste.png" → "personaje_frutimelón_paste.png"
        partes = ruta.split("/")
        if len(partes) >= 3:
            nombre_archivo = partes[-1]  # Último elemento
            # Construir ruta local: IMAGENES_DIR/sid/nombre_archivo
            p = _cfg.IMAGENES_DIR / sid / nombre_archivo
        else:
            return None
    else:
        # 2. Ruta tradicional (absoluta o relativa)
        p = _Path(ruta)
    
    # 3. Si ya existe localmente, retornar
    if p.is_file():
        return p
    
    # 4. Si no existe, intentar descargar de R2
    try:
        from llm.imagen import _descargar_imagen_r2  # type: ignore
        if _descargar_imagen_r2(sid, p.name, p):
            return p
    except Exception:
        pass
    
    return None


import streamlit as _st_cache  # noqa: E402  (import diferido para evitar circular en tests)

@_st_cache.cache_data(show_spinner=False, max_entries=64)
def imagen_uri(sid: str, ruta: str, mtime: int = 0) -> "Optional[str]":
    """Devuelve data-URI JPEG para el botón de copiar. Cacheado por (sid, ruta, mtime).

    La imagen se reduce a máx. 1280 px y se recodifica a JPEG liviano (~0.6 MB worst case).
    mtime diferencia versiones del mismo nombre (*_paste.png); pasar 0 si no importa.
    Llama a asegurar_imagen_local internamente: si está en R2 la descarga primero.
    """
    try:
        import io as _io
        from PIL import Image as _Image  # type: ignore

        p = asegurar_imagen_local(sid, ruta)
        if p is None:
            return None
        data = p.read_bytes()

        img = _Image.open(_io.BytesIO(data)).convert("RGB")
        max_px = 1280
        w, h = img.size
        if max(w, h) > max_px:
            scale = max_px / max(w, h)
            img = img.resize((int(w * scale), int(h * scale)), _Image.LANCZOS)

        buf = _io.BytesIO()
        img.save(buf, format="JPEG", quality=82, optimize=True)
        import base64 as _b64
        return "data:image/jpeg;base64," + _b64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


def boton_copiar_imagen(uri: str, etiqueta: str = "📋 Copiar imagen", key: str = "") -> None:
    """Botón que copia una imagen (data-URI JPEG) al portapapeles del navegador.

    El clic ocurre dentro del iframe -- gesto válido para clipboard.write().
    Chrome y Edge: OK. Safari 17.4+: OK. Firefox 127+: OK.
    Muestra '✓ Imagen copiada' o '[ ] No se pudo: <error>' según resultado real.
    Necesita HTTPS (Railway lo da) o localhost.
    """
    import json
    import streamlit.components.v1 as components

    uri_js = json.dumps(uri)
    btn_id = f"bi_{abs(hash(key or uri[:40]))}"
    components.html(f"""
    <button id="{btn_id}" style="width:100%;padding:8px 12px;border-radius:8px;
      border:1px solid #6366F1;background:transparent;color:#E2E8F0;
      cursor:pointer;font-size:13px">{etiqueta}</button>
    <script>
    (function() {{
      const uri = {uri_js};
      const b = document.getElementById('{btn_id}');
      const lbl = b.textContent;
      const show = m => {{ b.textContent = m; setTimeout(() => b.textContent = lbl, 2500); }};
      b.onclick = async () => {{
        try {{
          const res = await fetch(uri);
          const blob = await res.blob();
          const pngBlob = await new Promise((ok, fail) => {{
            const cv = document.createElement('canvas');
            const im = new Image();
            im.onload = () => {{
              cv.width = im.naturalWidth; cv.height = im.naturalHeight;
              cv.getContext('2d').drawImage(im, 0, 0);
              cv.toBlob(b => b ? ok(b) : fail('canvas'), 'image/png');
            }};
            im.onerror = fail;
            im.src = uri;
          }});
          await navigator.clipboard.write([new ClipboardItem({{'image/png': pngBlob}})]);
          show('\u2713 Imagen copiada');
        }} catch (e) {{
          show('[ ] No se pudo: ' + (e && e.message ? e.message : String(e)));
        }}
      }};
    }})();
    </script>""", height=44)


def _adaptar_ficha_enriquecida(data: dict) -> None:
    """Traduce el formato de extraccion enriquecido (v2) al contrato interno.

    - personajes: compone `descripcion_visual` y `vestuario` desde los campos
      detallados (tipo_de_cuerpo, piel_o_superficie, looks...) si faltan.
    - audio_timeline: `inicio` -> `timestamp`.
    - planos: resuelve `escenario_id` (E1...) al nombre del escenario.
    """

    # Numeros del formato v2 pueden venir con decimales: coercion a int
    for campo in ("duracion_s", "total_planos"):
        try:
            data[campo] = int(round(float(data.get(campo) or 0)))
        except (TypeError, ValueError):
            pass
    for pl in data.get("planos") or []:
        if isinstance(pl, dict):
            try:
                pl["id"] = int(pl.get("id"))
            except (TypeError, ValueError):
                pass

    # Escenarios: id -> nombre
    escenarios = data.get("escenarios") or []
    esc_por_id = {
        str(e.get("id")): str(e.get("nombre") or e.get("ubicacion") or "").strip()
        for e in escenarios
        if isinstance(e, dict)
    }

    # Personajes
    for p in data.get("personajes") or []:
        if not isinstance(p, dict):
            continue
        if not str(p.get("descripcion_visual") or "").strip():
            partes = [
                str(p.get("tipo_de_cuerpo") or ""),
                str(p.get("especie_o_tipo") or ""),
                str(p.get("altura_y_complexion") or ""),
                str(p.get("cabeza") or ""),
                str(p.get("piel_o_superficie") or ""),
                str(p.get("ojos_y_cejas") or ""),
                str(p.get("expresion_base") or ""),
                str(p.get("rasgo_memorable") or ""),
            ]
            p["descripcion_visual"] = ", ".join(x for x in partes if x.strip())
        if not str(p.get("vestuario") or "").strip():
            looks = p.get("looks") or []
            if looks and isinstance(looks[0], dict):
                lk = looks[0]
                p["vestuario"] = ", ".join(
                    x
                    for x in (
                        str(lk.get("prenda_superior") or ""),
                        str(lk.get("prenda_inferior") or ""),
                        str(lk.get("calzado") or ""),
                        str(lk.get("accesorios") or ""),
                        str(lk.get("colores_y_materiales") or ""),
                    )
                    if x.strip()
                )

    # Audio timeline: inicio -> timestamp
    for a in data.get("audio_timeline") or []:
        if isinstance(a, dict) and not str(a.get("timestamp") or "").strip():
            a["timestamp"] = str(a.get("inicio") or "00:00.0")

    # Planos: escenario_id -> escenario (nombre)
    for pl in data.get("planos") or []:
        if not isinstance(pl, dict):
            continue
        if not str(pl.get("escenario") or "").strip():
            eid = str(pl.get("escenario_id") or "").strip()
            if eid in esc_por_id:
                pl["escenario"] = esc_por_id[eid]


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

            primera = rol.split()[0] if rol.split() else ""

            if primera in ROLES_VALIDOS:

                p["rol"] = primera

            elif rol in ROLES_VALIDOS:

                p["rol"] = rol

            else:

                p["rol"] = "secundario"

    _adaptar_ficha_enriquecida(data)

    try:

        return FichaMaestraGemini.model_validate(data)

    except ValidationError as exc:

        errores = "; ".join(

            f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}"

            for err in exc.errors()[:5]

        )

        raise ValueError(f"La ficha JSON no cumple el esquema del SPEC: {errores}") from exc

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

def calcular_sugerencia_duracion(objetivo_s: int, sugerida_s: Any) -> Optional[int]:
    """Valida una duración sugerida por la IA dentro del margen [-10s, +15s].

    Solo devuelve el entero sugerido si difiere en al menos 4s del objetivo.
    """
    try:
        sug = int(sugerida_s)
    except (TypeError, ValueError):
        return None
    if sug <= 0:
        return None
    min_ok = max(20, int(objetivo_s) - 10)
    max_ok = int(objetivo_s) + 15
    if not (min_ok <= sug <= max_ok):
        return None
    if abs(sug - int(objetivo_s)) < 4:
        return None
    return sug


def sugerir_partes_paso_0(
    duracion_s: int,
    material_estimado_s: Optional[int] = None,
) -> int:
    """Sugiere número de partes según duración objetivo del usuario (Paso 0).
    
    Esta función es una sugerencia TEMPRANA antes del desglose.
    El cálculo definitivo lo hace _calcular_partes en Paso 3 (pasos_llm.py).
    
    Args:
        duracion_s: Duración objetivo elegida en Paso 0 (40, 72, 90, etc.)
        material_estimado_s: Duración real del video original (opcional, solo remake/segunda_parte)
    
    Returns:
        1 o 2 (máximo 2 partes en Paso 0 para no abrumar al usuario)
    
    Examples:
        >>> sugerir_partes_paso_0(40)   # corto <10K
        1
        >>> sugerir_partes_paso_0(72)   # largo 1+ min
        1
        >>> sugerir_partes_paso_0(83)   # justo en umbral
        1
        >>> sugerir_partes_paso_0(84)   # supera umbral 72*(1+0.15)=83s
        2
        >>> sugerir_partes_paso_0(90)   # excede umbral
        2
        >>> sugerir_partes_paso_0(138)
        2
        >>> sugerir_partes_paso_0(180)  # ceil(180/72)=3 → cap a 2
        2
        >>> sugerir_partes_paso_0(72, material_estimado_s=138)  # video largo
        2
    """
    material = material_estimado_s if material_estimado_s else duracion_s
    
    # Rango óptimo por parte: 60-72s (tolerancia 15% = hasta 83s)
    OBJETIVO_POR_PARTE = 72
    TOLERANCIA = 0.15
    
    umbral = OBJETIVO_POR_PARTE * (1.0 + TOLERANCIA)  # ~83s
    
    if material <= umbral:
        return 1
    
    # ceil(material / objetivo), máximo 2 en Paso 0 (evitar abrumar)
    partes = int(-(-material // OBJETIVO_POR_PARTE))
    return min(2, partes)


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
            # Respaldo: LLM devolvió string en vez de objeto
            nombre_str = str(p).strip() if p else f"Personaje {p_idx}"
            p = {
                "id": f"P{p_idx}",
                "nombre": nombre_str,
                "rol": "protagonista" if p_idx == 1 else "secundario",
                "rasgo_visual": "rasgo distintivo del estilo elegido",
                "descripcion_completa": nombre_str,
            }

        rol = str(p.get("rol") or "secundario").strip().lower()

        if rol not in ROLES_VALIDOS:

            rol = "protagonista" if p_idx == 1 else "secundario"

        nombre = str(p.get("nombre") or f"Personaje {p_idx}").strip()

        rasgo = str(p.get("rasgo_visual") or "rasgo distintivo del estilo elegido").strip()

        desc = str(p.get("descripcion_completa") or f"{nombre}, {rasgo}").strip()

        especie = str(p.get("especie") or p.get("especie_o_tipo") or "").strip()
        
        # FASE 3: Normalizar especies comunes a forma canónica
        especie_normalizada = _normalizar_especie(especie) if especie else ""

        personajes_norm.append(

            {

                "id": str(p.get("id") or f"P{p_idx}").strip(),

                "nombre": nombre,

                "rol": rol,

                "rasgo_visual": rasgo,

                "descripcion_completa": desc,

                "especie": especie_normalizada,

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

                "especie": "",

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

        "gancho_final": str(raw.get("gancho_final") or "¿Qué sucederá después?").strip(),

        "tesis_central": tesis_base.strip() or str(raw.get("tesis_central") or "").strip(),

        "hook_categoria": hook_cat,

        "hook_apertura": str(raw.get("hook_apertura") or raw.get("hook_texto") or "").strip(),

        "ambientacion": str(raw.get("ambientacion") or "").strip(),

        "que_cambia": str(raw.get("que_cambia") or "").strip(),

        "como_sirve_a_la_tesis": str(raw.get("como_sirve_a_la_tesis") or "").strip(),

        "tono": str(raw.get("tono") or "").strip(),

        "duracion_sugerida_s": (
            int(raw["duracion_sugerida_s"])
            if str(raw.get("duracion_sugerida_s") or "").strip().isdigit()
            and int(raw["duracion_sugerida_s"]) > 0
            else None
        ),

        "duracion_motivo": str(raw.get("duracion_motivo") or "").strip(),

    }
    
    # FASE 3: Calcular duracion_sugerida_s si el LLM no la devolvió
    if not candidato.get("duracion_sugerida_s"):
        # Estimar basado en sinopsis (regla: 1 palabra = 0.5s lectura + 2s visual = 2.5s total)
        sinopsis = candidato.get("sinopsis") or ""
        num_palabras = len(sinopsis.split())
        # Fórmula conservadora: 60s base + (palabras * 2.5) hasta max 90s
        duracion_estimada = min(60 + int(num_palabras * 2.5), 90)
        candidato["duracion_sugerida_s"] = duracion_estimada
        candidato["duracion_motivo"] = f"Estimado automáticamente ({num_palabras} palabras en sinopsis)"

    validado = VersionHistoria.model_validate(candidato)

    return validado.model_dump()

