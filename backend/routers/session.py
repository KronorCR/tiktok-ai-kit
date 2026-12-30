"""
Router para manejo de sesiones - REESCRITO 2026-12-25 21:35
"""
from fastapi import APIRouter, HTTPException, status, Body, Request, UploadFile, File
from typing import Any
from backend.services.session_store import (
    crear_proyecto_nuevo,
    guardar_sesion_proyecto,
    cargar_sesion_proyecto,
    listar_sesiones,
    eliminar_sesion
)
import sys
from pathlib import Path
import shutil

# Importar desde src/
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

router = APIRouter()


@router.get("/catalogo-estilos")
async def catalogo_estilos():
    """
    Cargar catálogo completo de estilos
    Lee directamente data/estilos_catalogo.json
    
    Returns:
        { "categorias": [...] }
    """
    try:
        import json
        from pathlib import Path
        
        # Leer directamente el JSON sin imports problemáticos
        catalogo_path = Path(__file__).parent.parent.parent / "data" / "estilos_catalogo.json"
        
        if not catalogo_path.is_file():
            raise HTTPException(status_code=404, detail="Catálogo no encontrado")
        
        with open(catalogo_path, 'r', encoding='utf-8') as f:
            catalogo = json.load(f)
        
        if not isinstance(catalogo, list):
            raise HTTPException(status_code=500, detail="Formato de catálogo inválido")
        
        return {"categorias": catalogo}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error cargando catálogo: {e}")


@router.post("/session/create", status_code=201)
async def create_session(request: Request):
    """
    Crear nueva sesión - SIN validación Pydantic.
    Acepta cualquier JSON.
    """
    try:
        payload = await request.json()
        
        modo = payload.get("modo")
        idioma = payload.get("idioma", "es-419")
        duracion_s = int(payload.get("duracion_s", 72))
        duracion_modo = payload.get("duracion_modo", "largo")
        num_partes = int(payload.get("num_partes", 1))
        
        proyecto = crear_proyecto_nuevo(modo=modo, idioma=idioma, duracion_s=duracion_s)
        proyecto["duracion_modo"] = duracion_modo
        proyecto["num_partes"] = num_partes
        
        guardar_sesion_proyecto(proyecto)
        
        return {
            "session_id": proyecto["session_id"],
            "proyecto": proyecto,
            "created_at": proyecto.get("created_at"),
            "updated_at": proyecto.get("updated_at")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@router.get("/session/{session_id}")
async def get_session(session_id: str):
    """Obtener sesión por ID"""
    proyecto = cargar_sesion_proyecto(session_id)
    if not proyecto:
        raise HTTPException(status_code=404, detail=f"Sesión '{session_id}' no encontrada")
    
    return {
        "session_id": proyecto["session_id"],
        "proyecto": proyecto,
        "created_at": proyecto.get("created_at"),
        "updated_at": proyecto.get("updated_at")
    }


@router.put("/session/update")
async def update_session(request: Request):
    """
    Actualizar sesión usando PUT /session/update
    Ruta específica debe ir ANTES de /session/{session_id} para evitar conflictos
    """
    try:
        payload = await request.json()
        session_id = payload.get("session_id")
        updates = payload.get("updates", {})
        
        proyecto_actual = cargar_sesion_proyecto(session_id)
        if not proyecto_actual:
            raise HTTPException(status_code=404, detail=f"Sesión '{session_id}' no encontrada")
        
        proyecto_actualizado = {**proyecto_actual, **updates}
        proyecto_actualizado["session_id"] = session_id
        
        guardar_sesion_proyecto(proyecto_actualizado)
        
        return {
            "session_id": proyecto_actualizado["session_id"],
            "proyecto": proyecto_actualizado,
            "created_at": proyecto_actualizado.get("created_at"),
            "updated_at": proyecto_actualizado.get("updated_at")
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@router.put("/session/{session_id}")
async def update_session_by_id(session_id: str, request: Request):
    """
    Actualizar sesión por ID usando PUT /session/{session_id}
    Compatible con enriquecimiento visual
    Ruta genérica debe ir DESPUÉS de /session/update
    """
    try:
        payload = await request.json()
        proyecto_updates = payload.get("proyecto", payload)
        
        proyecto_actual = cargar_sesion_proyecto(session_id)
        if not proyecto_actual:
            raise HTTPException(status_code=404, detail=f"Sesión '{session_id}' no encontrada")
        
        # Merge updates manteniendo session_id
        proyecto_actualizado = {**proyecto_actual, **proyecto_updates}
        proyecto_actualizado["session_id"] = session_id
        
        guardar_sesion_proyecto(proyecto_actualizado)
        
        return {
            "session_id": proyecto_actualizado["session_id"],
            "proyecto": proyecto_actualizado,
            "created_at": proyecto_actualizado.get("created_at"),
            "updated_at": proyecto_actualizado.get("updated_at")
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error actualizando sesión: {str(e)}")


@router.get("/sessions/list")
async def list_sessions():
    """Listar todas las sesiones"""
    try:
        sesiones = listar_sesiones()
        return {"total": len(sesiones), "sesiones": sesiones}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@router.delete("/session/{session_id}", status_code=204)
async def delete_session(session_id: str):
    """Eliminar sesión por ID"""
    eliminado = eliminar_sesion(session_id)
    if not eliminado:
        raise HTTPException(status_code=404, detail=f"Sesión '{session_id}' no encontrada")
    return None




@router.post("/session/upload-video")
async def upload_video(file: UploadFile = File(...)):
    """
    Subir video de referencia para Remake/Segunda Parte
    
    Body:
        file: UploadFile - Video a subir
    
    Returns:
        { "filename": "...", "size_mb": float }
    """
    try:
        from constants import get_input_videos_dir
        
        # Validar formato
        allowed_types = ['video/mp4', 'video/quicktime', 'video/webm', 'video/x-msvideo']
        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=400, 
                detail=f"Formato no permitido: {file.content_type}. Usa MP4, MOV, WEBM o AVI"
            )
        
        # Validar tamaño (máx 500MB)
        max_size = 500 * 1024 * 1024
        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)
        
        if size > max_size:
            raise HTTPException(
                status_code=400,
                detail=f"Video demasiado grande: {size / (1024 * 1024):.1f}MB. Máximo: 500MB"
            )
        
        # Guardar en data/input_videos/
        input_dir = get_input_videos_dir()
        input_dir.mkdir(parents=True, exist_ok=True)
        
        video_path = input_dir / file.filename
        
        with open(video_path, 'wb') as f:
            shutil.copyfileobj(file.file, f)
        
        return {
            "filename": file.filename,
            "size_mb": round(size / (1024 * 1024), 2)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error subiendo video: {str(e)}")

@router.get("/videos-disponibles")
async def videos_disponibles():
    """
    Listar videos disponibles en data/input_videos/
    Replica session_store.py::listar_videos_disponibles()
    
    Returns:
        { "videos": [{"name": "...", "path": "..."}, ...] }
    """
    try:
        from session_store import listar_videos_disponibles
        
        videos = listar_videos_disponibles()
        videos_data = [{"name": p.name, "path": str(p)} for p in videos]
        
        return {"videos": videos_data}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listando videos: {e}")