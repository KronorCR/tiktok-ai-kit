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


@router.get("/extraer-frames")
async def extraer_frames(video_path: str):
    """
    Extraer micro-frames del video (1 cada 1-2 segundos)
    
    Query params:
        video_path: str - Ruta al video (puede incluir prefijo 'uploaded_')
    
    Returns:
        { "frames": [{"index": 0, "timestamp_s": 0.0, "timestamp_fmt": "00:00", "url": "/frames/..."}] }
    """
    try:
        from constants import get_input_videos_dir
        from ui.pasos_inicio import obtener_o_extraer_frames
        
        # Limpiar prefijo 'uploaded_' si existe
        video_name = Path(video_path).name
        if video_name.startswith('uploaded_'):
            video_name = video_name.replace('uploaded_', '', 1)
        
        # Buscar en input_videos
        video_full_path = get_input_videos_dir() / video_name
        
        if not video_full_path.exists():
            # Intentar como path absoluto
            video_full_path = Path(video_path)
            if not video_full_path.exists():
                raise HTTPException(
                    status_code=404, 
                    detail=f"Video no encontrado: {video_name} (buscado en {get_input_videos_dir()})"
                )
        
        logger.info(f"Extrayendo frames de: {video_full_path}")
        
        # Extraer frames con ffmpeg
        frames = obtener_o_extraer_frames(video_full_path)
        
        if not frames:
            raise HTTPException(status_code=500, detail="No se pudieron extraer frames del video")
        
        # Obtener video_stem para construir URL correcta
        video_stem = video_full_path.stem
        
        # Convertir rutas a URLs servibles
        frames_response = []
        for fr in frames:
            frames_response.append({
                "index": fr["index"],
                "timestamp_s": fr["timestamp_s"],
                "timestamp_fmt": fr["timestamp_fmt"],
                "url": f"/frames/{video_stem}/{fr['path'].name}"  # Incluir video_stem en URL
            })
        
        logger.info(f"Extraídos {len(frames_response)} frames exitosamente")
        
        return {"frames": frames_response}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error extrayendo frames: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/prompt-extraccion-gemini")
async def prompt_extraccion_gemini():
    """
    Obtener el prompt de extracción para copiar y usar en Gemini
    
    Returns:
        { "prompt": "..." }
    """
    try:
        from ui.pasos_inicio import GEMINI_EXTRACTION_PROMPT
        
        return {"prompt": GEMINI_EXTRACTION_PROMPT}
        
    except Exception as e:
        logger.error(f"Error obteniendo prompt: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generar-versiones-remake")
async def generar_versiones_remake(request: Request):
    """
    Generar 3 versiones de Remake/Segunda Parte desde ficha de Gemini
    
    Body:
        session_id: str
        ficha_maestra: dict (JSON de Gemini)
        estilo_data: dict
        excluded_angles: list (opcional)
        modo: str ("remake" o "segunda_parte")
    
    Returns:
        { "versiones": [{...}, {...}, {...}] }
    """
    try:
        payload = await request.json()
        session_id = payload.get("session_id")
        ficha_maestra = payload.get("ficha_maestra")
        estilo_data = payload.get("estilo_data")
        excluded_angles = payload.get("excluded_angles", [])
        modo = payload.get("modo", "remake")
        
        if not ficha_maestra:
            raise HTTPException(status_code=400, detail="ficha_maestra requerida")
        
        # Importar funciones de src/
        from historia import generar_3_versiones_ollama
        
        versiones = generar_3_versiones_ollama(
            ficha_maestra=ficha_maestra,
            estilo_data=estilo_data,
            excluded_angles=excluded_angles,
            motor="gemini",
            modo=modo,
            chat_fn=None,
            version=None
        )
        
        return {"versiones": versiones}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generando versiones remake: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generar-desglose")
async def generar_desglose(request: Request):
    """
    Generar desglose escena por escena (Paso 3)
    
    Body:
        proyecto: dict (con version_elegida, estilo_data, duracion_s, etc.)
    
    Returns:
        { "breakdown": {
            "characters": [...],
            "hooks": [...],
            "selected_hook_id": "...",
            "scenes": [...],
            "duracion_sugerida_s": int | null,  # Validada, puede ser null si rechazada
            "duracion_motivo": str
        } }
    """
    try:
        payload = await request.json()
        proyecto = payload.get("proyecto", {})
        
        if not proyecto:
            raise HTTPException(status_code=400, detail="proyecto requerido")
        
        # Importar funciones de src/
        from pasos_llm import generar_desglose_ollama
        from pipeline_utils import calcular_sugerencia_duracion
        
        logger.info(f"Generando desglose para proyecto: {proyecto.get('session_id')}")
        
        breakdown_dict = generar_desglose_ollama(proyecto)
        
        logger.info(f"Desglose generado con {len(breakdown_dict.get('scenes', []))} escenas")
        
        # Validar duracion_sugerida_s antes de retornar (misma lógica que Streamlit)
        objetivo_s = int(proyecto.get("duracion_s") or 60)
        sugerida_raw = breakdown_dict.get("duracion_sugerida_s")
        
        # Aplicar validación (rango [-10s, +15s], diferencia mínima 4s)
        sugerida_validada = calcular_sugerencia_duracion(objetivo_s, sugerida_raw)
        
        if sugerida_raw and not sugerida_validada:
            # LLM sugirió algo fuera de rango → rechazar y loguear
            logger.warning(
                f"Sugerencia LLM rechazada: {sugerida_raw}s fuera de rango "
                f"[{max(20, objetivo_s - 10)}s, {objetivo_s + 15}s] para objetivo {objetivo_s}s"
            )
        
        # Sobrescribir con valor validado (puede ser None si rechazada)
        breakdown_dict["duracion_sugerida_s"] = sugerida_validada
        
        return {"breakdown": breakdown_dict}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generando desglose: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
