"""
Router para generacion de historias con LLM
"""
from fastapi import APIRouter, HTTPException, Request
from typing import Any, Optional
import sys
import logging
from pathlib import Path

# Importar modulos de src/
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/generar-ideas")
async def generar_ideas(request: Request):
    """
    Generar 3 ideas de premisas para Nueva Historia
    
    Body:
        estilo_nombre: str (opcional, "animales marinos" por defecto)
    
    Returns:
        { "ideas": ["idea1", "idea2", "idea3"] }
    """
    try:
        payload = await request.json()
        estilo_nombre = payload.get("estilo_nombre", "animales marinos")
        
        # Importar funcion real de src/historia.py
        from historia import _generar_3_ideas
        
        ideas = _generar_3_ideas(estilo_nombre)
        
        return {"ideas": ideas}
        
    except Exception as e:
        logger.error(f"Error generando ideas: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/expandir-idea")
async def expandir_idea(request: Request):
    """
    Expandir idea simple a ficha completa con personajes, hook, beats
    
    Body:
        idea: str
        estilo_data: dict (opcional)
        duracion_s: int (opcional, 60 por defecto)
    
    Returns:
        { "ficha": {...} }
    """
    try:
        payload = await request.json()
        idea = payload.get("idea")
        estilo_data = payload.get("estilo_data")
        duracion_s = payload.get("duracion_s", 60)
        
        if not idea:
            raise HTTPException(status_code=400, detail="idea requerida")
        
        # Importar funcion real de src/historia.py
        from historia import generar_ficha_desde_idea
        
        ficha = generar_ficha_desde_idea(
            idea=idea,
            estilo_data=estilo_data,
            duracion_s=duracion_s
        )
        
        return {"ficha": ficha}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error expandiendo idea: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generar-versiones")
async def generar_versiones(request: Request):
    """
    Generar 3 versiones de historia (Paso 2)
    
    Body:
        ficha: dict
        estilo_data: dict (opcional)
        modo: str (opcional, "nueva_historia" por defecto)
    
    Returns:
        { "versiones": [{...}, {...}, {...}] }
    """
    try:
        payload = await request.json()
        ficha = payload.get("ficha", {})
        estilo_data = payload.get("estilo_data")
        modo = payload.get("modo", "nueva_historia")
        
        if not ficha:
            raise HTTPException(status_code=400, detail="ficha requerida")
        
        # Importar funcion real de src/historia.py
        from historia import generar_3_versiones_ollama
        
        versiones = generar_3_versiones_ollama(
            ficha_maestra=ficha,
            estilo_data=estilo_data,
            excluded_angles=None,
            motor="ollama",
            modo=modo,
            chat_fn=None,
            version=None
        )
        
        return {"versiones": versiones}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generando versiones: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generar-personajes")
async def generar_personajes(request: Request):
    """
    Generar fichas completas de personajes (Paso 4)
    
    Body:
        desglose: dict (con breakdown.characters)
        version_elegida: dict
        estilo_data: dict
    
    Returns:
        { "personajes": [{...}, {...}, ...] }
    """
    try:
        payload = await request.json()
        desglose = payload.get("desglose", {})
        version_elegida = payload.get("version_elegida", {})
        estilo_data = payload.get("estilo_data", {})
        
        if not desglose:
            raise HTTPException(status_code=400, detail="desglose requerido")
        
        # Importar funcion real de src/pasos_llm.py
        from pasos_llm import generar_personajes_ollama, _normalizar_personajes_resultado
        from historia import ensamblar_prompt_escenario
        
        # Extraer personajes del desglose
        characters_raw = desglose.get("characters", [])
        if not characters_raw:
            return {"personajes": []}
        
        # Generar fichas completas con LLM
        personajes_completos = generar_personajes_ollama(
            breakdown=desglose,
            version_elegida=version_elegida,
            estilo_data=estilo_data,
            chat_fn=None
        )
        
        # Normalizar resultado
        personajes_normalizados = _normalizar_personajes_resultado(personajes_completos)
        
        return {"personajes": personajes_normalizados}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generando personajes: {e}")
        raise HTTPException(status_code=500, detail=str(e))
