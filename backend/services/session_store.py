"""
Session store service para FastAPI - USA TURSO + R2
Migrado de src/session_store_turso.py
"""
import sys
from pathlib import Path
from typing import Optional, Any

# Importar desde src/ usando Turso
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

# USAR SESSION_STORE_TURSO en lugar de filesystem local
from session_store_turso import (
    crear_proyecto_nuevo as crear_sesion_turso,
    guardar_sesion_proyecto as guardar_sesion_turso,
    cargar_sesion_proyecto as cargar_sesion_turso,
    listar_sesiones_guardadas as listar_sesiones_turso,
)
from pipeline_utils import sugerir_partes_paso_0


def crear_proyecto_nuevo(
    session_id: Optional[str] = None,
    modo: Optional[str] = None,
    idioma: str = "es-419",
    duracion_s: int = 72
) -> dict[str, Any]:
    """
    Inicializa el diccionario global `proyecto` usando Turso.
    
    Args:
        session_id: ID único de sesión (genera uno si no se provee)
        modo: Tipo de historia (nueva_historia, remake, segunda_parte)
        idioma: Código de idioma (es-419, en-US, fr-FR, de-DE)
        duracion_s: Duración objetivo en segundos (40-120)
    
    Returns:
        dict: Proyecto inicializado y guardado en Turso
    """
    # Calcular número de partes sugeridas
    num_partes = sugerir_partes_paso_0(duracion_s)
    
    # Crear proyecto usando función de Turso (solo acepta session_id)
    proyecto = crear_sesion_turso(session_id=session_id)
    
    # Sobrescribir con parámetros de FastAPI
    if modo:
        proyecto["modo"] = modo
    proyecto["idioma"] = idioma
    proyecto["duracion_s"] = duracion_s
    proyecto["duracion_modo"] = "corto" if duracion_s <= 50 else "largo"
    proyecto["num_partes"] = num_partes
    
    # Guardar en Turso
    guardar_sesion_turso(proyecto)
    
    return proyecto


def guardar_sesion_proyecto(proyecto: dict[str, Any]) -> None:
    """
    Guarda proyecto en Turso + R2 (híbrido).
    
    Args:
        proyecto: Diccionario de proyecto completo
    """
    guardar_sesion_turso(proyecto)


def cargar_sesion_proyecto(session_id: str) -> Optional[dict[str, Any]]:
    """
    Carga proyecto desde Turso.
    
    Args:
        session_id: ID de sesión a cargar
    
    Returns:
        dict: Proyecto cargado o None si no existe
    """
    return cargar_sesion_turso(session_id)


def listar_sesiones() -> list[dict[str, Any]]:
    """
    Lista todas las sesiones disponibles desde Turso.
    
    Returns:
        list: Lista de metadatos de sesiones (session_id, modo, updated_at, etc.)
    """
    return listar_sesiones_turso()


def eliminar_sesion(session_id: str) -> bool:
    """
    Elimina una sesión de Turso.
    
    NOTA: Función stub temporal - eliminar_sesion_proyecto no existe en session_store_turso.py
    TODO: Implementar eliminación real en src/session_store_turso.py
    
    Args:
        session_id: ID de sesión a eliminar
    
    Returns:
        bool: True si se eliminó, False si no existía
    """
    # Por ahora, simplemente retornar False (no implementado)
    # En el futuro, cuando exista la función en session_store_turso.py:
    # from session_store_turso import eliminar_sesion_proyecto
    # return eliminar_sesion_proyecto(session_id)
    return False

