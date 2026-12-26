"""
Pydantic models para request/response de API
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal, Any
from datetime import datetime


# ============================================================================
# Session - Modelos para manejo de sesiones
# ============================================================================

class SessionCreateRequest(BaseModel):
    """Request para crear nueva sesión"""
    modo: Optional[Literal["nueva_historia", "remake", "segunda_parte"]] = None
    idioma: str = Field(default="es-419", min_length=2, max_length=10)
    duracion_s: int = Field(default=72, ge=40, le=120, description="Duración en segundos (40-120)")
    duracion_modo: Optional[str] = Field(default="largo", pattern="^(corto|largo)$")
    num_partes: Optional[int] = Field(default=1, ge=1, le=2)


class SessionUpdateRequest(BaseModel):
    """Request para actualizar sesión"""
    session_id: str = Field(..., min_length=1)
    updates: dict[str, Any]  # Campos a actualizar (parcial)


class SessionResponse(BaseModel):
    """Response con datos de sesión"""
    session_id: str
    proyecto: dict[str, Any]
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# ============================================================================
# Historia - Modelos para generación (FASE 3)
# ============================================================================

class HistoriaGenerarRequest(BaseModel):
    """Request para generar historia (Paso 2)"""
    session_id: str
    idea_inicial: str = Field(..., min_length=10)
    estilo: str
    idioma: str = "es"
    duracion_s: int = Field(ge=40, le=120)


class HistoriaGenerarResponse(BaseModel):
    """Response con 3 versiones de historia"""
    versiones: list[dict[str, Any]]
    metadata: dict[str, Any]


# ============================================================================
# Estilo - Modelos para selección de estilo (FASE 3)
# ============================================================================

class EstiloRequest(BaseModel):
    """Request para obtener estilos disponibles"""
    categoria: Optional[str] = None


class EstiloResponse(BaseModel):
    """Response con lista de estilos"""
    estilos: list[dict[str, Any]]
    total: int


# ============================================================================
# Health Check
# ============================================================================

class HealthResponse(BaseModel):
    """Response de health check"""
    status: Literal["ok", "error"]
    version: str
    timestamp: Optional[str] = None
