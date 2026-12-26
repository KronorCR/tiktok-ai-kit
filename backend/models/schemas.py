"""
Schemas Pydantic - ELIMINADOS temporalmente
Los endpoints usan Request directamente
"""
from pydantic import BaseModel
from typing import Any, Optional

# Solo mantener response (no se usa para validación de input)
class SessionResponse(BaseModel):
    session_id: str
    proyecto: dict[str, Any]
    created_at: Optional[str] = None
    updated_at: Optional[str] = None