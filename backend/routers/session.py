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
    Actualizar campos específicos de sesión existente.
    
    - **session_id**: ID de la sesión a actualizar
    - **updates**: Diccionario con campos a actualizar (parcial)
    
    Returns:
        SessionResponse con proyecto actualizado
    """
    try:
        # Verificar que la sesión existe
        proyecto_actual = cargar_sesion_proyecto(request.session_id)
        
        if not proyecto_actual:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Sesión '{request.session_id}' no encontrada"
            )
        
        # Merge updates con proyecto actual
        proyecto_actualizado = {**proyecto_actual, **request.updates}
        
        # Mantener session_id original
        proyecto_actualizado["session_id"] = request.session_id
        
        # Guardar proyecto actualizado
        guardar_sesion_proyecto(proyecto_actualizado)
        
        return SessionResponse(
            session_id=proyecto_actualizado["session_id"],
            proyecto=proyecto_actualizado,
            created_at=proyecto_actualizado.get("created_at"),
            updated_at=proyecto_actualizado.get("updated_at")
        )
    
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
