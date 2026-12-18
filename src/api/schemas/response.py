"""
Schemas de response (Pydantic models).
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime

class VideoJobResponse(BaseModel):
    """Response de un trabajo de video."""
    
    job_id: str = Field(..., description="ID único del trabajo")
    status: Literal["pending", "processing", "completed", "failed"]
    created_at: str
    updated_at: str
    completed_at: Optional[str] = None
    
    # Datos del request original
    mode: str
    language: str
    
    # Resultado
    result_path: Optional[str] = Field(None, description="Path al video generado")
    error: Optional[str] = Field(None, description="Mensaje de error si failed")
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "job_id": "550e8400-e29b-41d4-a716-446655440000",
                    "status": "completed",
                    "created_at": "2024-12-18T01:00:00Z",
                    "updated_at": "2024-12-18T01:02:30Z",
                    "completed_at": "2024-12-18T01:02:30Z",
                    "mode": "nueva_historia",
                    "language": "es",
                    "result_path": "/app/data/videos/output_123.mp4",
                    "error": None
                }
            ]
        }
    }

class ErrorResponse(BaseModel):
    """Response de error estándar."""
    
    error: str
    message: str
    status: int
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "error": "Bad Request",
                    "message": "El campo 'prompt' es requerido para modo 'nueva_historia'",
                    "status": 400
                }
            ]
        }
    }
