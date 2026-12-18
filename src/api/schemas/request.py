"""
Schemas de request (Pydantic models).
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal

class VideoGenerateRequest(BaseModel):
    """Request para generar un video."""
    
    mode: Literal["nueva_historia", "remake", "segunda_parte"] = Field(
        ...,
        description="Modo de generación"
    )
    
    prompt: Optional[str] = Field(
        None,
        description="Prompt para nueva_historia",
        min_length=10,
        max_length=500
    )
    
    video_path: Optional[str] = Field(
        None,
        description="Path del video para remake o segunda_parte"
    )
    
    language: str = Field(
        "es",
        description="Idioma del video (es|en|pt)"
    )
    
    # Configuración opcional
    max_duration: Optional[int] = Field(
        60,
        description="Duración máxima del video en segundos",
        ge=15,
        le=180
    )
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "mode": "nueva_historia",
                    "prompt": "Una historia sobre un robot que aprende a cocinar",
                    "language": "es",
                    "max_duration": 60
                },
                {
                    "mode": "remake",
                    "video_path": "/path/to/video.mp4",
                    "language": "es"
                }
            ]
        }
    }
