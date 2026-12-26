"""
Session store service para FastAPI
Migrado de src/session_store.py
Por ahora usa filesystem local, se puede añadir Turso/R2 después
"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Any

# Importar constants desde src/ (mantenemos la lógica actual)
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))
from constants import get_sessions_dir
from pipeline_utils import sugerir_partes_paso_0


def crear_proyecto_nuevo(
    session_id: Optional[str] = None,
    modo: Optional[str] = None,
    idioma: str = "es",
    duracion_s: int = 72
) -> dict[str, Any]:
    """
    Inicializa el diccionario global `proyecto`.
    
    Args:
        session_id: ID único de sesión (genera uno si no se provee)
        modo: Tipo de historia (nueva_historia, remake, segunda_parte)
        idioma: Código de idioma (es, en, fr, pt)
        duracion_s: Duración objetivo en segundos (40-120)
    
    Returns:
        dict: Proyecto inicializado
    """
    ahora = datetime.now().isoformat(timespec="seconds")
    
    # Calcular número de partes sugeridas
    num_partes = sugerir_partes_paso_0(duracion_s)
    
    return {
        "session_id": session_id or uuid.uuid4().hex[:12],
        "modo": modo,
        "idea_inicial": "",
        "video_referencia": None,
        "idioma": idioma,
        "duracion_modo": "corto" if duracion_s <= 50 else "largo",
        "duracion_s": duracion_s,
        "num_partes": num_partes,
        "estilo_id": None,
        "estilo_custom_imagen": None,
        "estilo_custom_notas": "",
        "estilo_data": None,
        "run_id": None,
        "motor": "gemini",  # Default a Gemini (API)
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


def guardar_sesion_proyecto(proyecto: dict[str, Any]) -> None:
    """
    Guarda proyecto en filesystem (data/sessions/{session_id}.json).
    
    Args:
        proyecto: Diccionario de proyecto completo
    """
    sessions_dir = get_sessions_dir()
    sessions_path = Path(sessions_dir)
    sessions_path.mkdir(parents=True, exist_ok=True)
    
    session_id = proyecto["session_id"]
    session_file = sessions_path / f"{session_id}.json"
    
    # Actualizar timestamp
    proyecto["updated_at"] = datetime.now().isoformat(timespec="seconds")
    
    # Guardar como JSON
    with open(session_file, "w", encoding="utf-8") as f:
        json.dump(proyecto, f, ensure_ascii=False, indent=2)


def cargar_sesion_proyecto(session_id: str) -> Optional[dict[str, Any]]:
    """
    Carga proyecto desde filesystem.
    
    Args:
        session_id: ID de sesión a cargar
    
    Returns:
        dict: Proyecto cargado o None si no existe
    """
    sessions_dir = get_sessions_dir()
    session_file = Path(sessions_dir) / f"{session_id}.json"
    
    if not session_file.exists():
        return None
    
    try:
        with open(session_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return None


def listar_sesiones() -> list[dict[str, Any]]:
    """
    Lista todas las sesiones disponibles.
    
    Returns:
        list: Lista de metadatos de sesiones (session_id, modo, updated_at, etc.)
    """
    sessions_dir = get_sessions_dir()
    sessions_path = Path(sessions_dir)
    
    if not sessions_path.exists():
        return []
    
    sesiones = []
    for session_file in sessions_path.glob("*.json"):
        try:
            with open(session_file, "r", encoding="utf-8") as f:
                proyecto = json.load(f)
                sesiones.append({
                    "session_id": proyecto["session_id"],
                    "modo": proyecto.get("modo"),
                    "paso_actual": proyecto.get("paso_actual"),
                    "created_at": proyecto.get("created_at"),
                    "updated_at": proyecto.get("updated_at"),
                })
        except (json.JSONDecodeError, IOError, KeyError):
            continue
    
    # Ordenar por updated_at descendente (más recientes primero)
    sesiones.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
    
    return sesiones


def eliminar_sesion(session_id: str) -> bool:
    """
    Elimina una sesión del filesystem.
    
    Args:
        session_id: ID de sesión a eliminar
    
    Returns:
        bool: True si se eliminó, False si no existía
    """
    sessions_dir = get_sessions_dir()
    session_file = Path(sessions_dir) / f"{session_id}.json"
    
    if session_file.exists():
        session_file.unlink()
        return True
    
    return False
