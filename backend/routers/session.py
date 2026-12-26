"""
Router para manejo de sesiones
"""
from fastapi import APIRouter, HTTPException, status
from backend.models.schemas import (
    SessionCreateRequest,
    SessionUpdateRequest,
    SessionResponse
)
from backend.services.session_store import (
    crear_proyecto_nuevo,
    guardar_sesion_proyecto,
    cargar_sesion_proyecto,
    listar_sesiones,
    eliminar_sesion
)

router = APIRouter()


@router.post("/session/create", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(request: SessionCreateRequest):
    """
    Crear nueva sesión de proyecto.
    
    - **modo**: nueva_historia, remake o segunda_parte
    - **idioma**: código de idioma (es, en, fr, pt)
    - **duracion_s**: duración objetivo en segundos (40-120)
    
    Returns:
        SessionResponse con session_id y proyecto completo
    """
    try:
        # Crear proyecto nuevo
        proyecto = crear_proyecto_nuevo(
            modo=request.modo,
            idioma=request.idioma,
            duracion_s=request.duracion_s
        )
        
        # Guardar en disco
        guardar_sesion_proyecto(proyecto)
        
        return SessionResponse(
            session_id=proyecto["session_id"],
            proyecto=proyecto,
            created_at=proyecto.get("created_at"),
            updated_at=proyecto.get("updated_at")
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al crear sesión: {str(e)}"
        )


@router.get("/session/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """
    Obtener sesión existente por ID.
    
    - **session_id**: ID único de la sesión
    
    Returns:
        SessionResponse con proyecto completo
    
    Raises:
        404: Si la sesión no existe
    """
    proyecto = cargar_sesion_proyecto(session_id)
    
    if not proyecto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sesión '{session_id}' no encontrada"
        )
    
    return SessionResponse(
        session_id=proyecto["session_id"],
        proyecto=proyecto,
        created_at=proyecto.get("created_at"),
        updated_at=proyecto.get("updated_at")
    )


@router.put("/session/update", status_code=status.HTTP_200_OK)
async def update_session(request: SessionUpdateRequest):
    """
    Actualizar sesión existente.
    
    - **session_id**: ID de la sesión a actualizar
    - **proyecto**: Diccionario de proyecto completo
    
    Returns:
        dict con status y session_id
    """
    try:
        # Verificar que la sesión existe
        proyecto_actual = cargar_sesion_proyecto(request.session_id)
        
        if not proyecto_actual:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Sesión '{request.session_id}' no encontrada"
            )
        
        # Guardar proyecto actualizado
        guardar_sesion_proyecto(request.proyecto)
        
        return {
            "status": "ok",
            "session_id": request.session_id,
            "updated_at": request.proyecto.get("updated_at")
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al actualizar sesión: {str(e)}"
        )


@router.get("/sessions/list")
async def list_sessions():
    """
    Listar todas las sesiones disponibles.
    
    Returns:
        dict con lista de sesiones (metadatos)
    """
    try:
        sesiones = listar_sesiones()
        
        return {
            "total": len(sesiones),
            "sesiones": sesiones
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al listar sesiones: {str(e)}"
        )


@router.delete("/session/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(session_id: str):
    """
    Eliminar sesión por ID.
    
    - **session_id**: ID de la sesión a eliminar
    
    Returns:
        204 No Content si se eliminó correctamente
    
    Raises:
        404: Si la sesión no existe
    """
    eliminado = eliminar_sesion(session_id)
    
    if not eliminado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sesión '{session_id}' no encontrada"
        )
    
    return None
