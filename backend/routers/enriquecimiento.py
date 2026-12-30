"""
Router para enriquecimiento visual de ficha_maestra con Gemini Vision

Endpoints:
- POST /api/enriquecimiento/enriquecer-ficha: Enriquece ficha_maestra analizando frames del video
- POST /api/enriquecimiento/enriquecer-ficha/stream: Enriquece con SSE
- GET /api/enriquecimiento/status/{session_id}: Obtiene estado del enriquecimiento
"""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
import sys
import logging
import json
import asyncio
import concurrent.futures
from pathlib import Path
from copy import deepcopy

# Importar módulos de src/
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/enriquecer-ficha")
async def enriquecer_ficha(request: Request):
    """
    Enriquecer ficha_maestra con análisis visual de frames usando Gemini Vision.
    
    Body:
        session_id: str - ID de la sesión
        ficha_maestra: dict - Ficha a enriquecer
        video_id: str - ID del video (para localizar frames)
    
    Returns:
        {
            "ficha_enriquecida": {...},
            "stats": {
                "personajes_enriquecidos": int,
                "escenarios_enriquecidos": int,
                "campos_agregados": int,
                "tiempo_total_s": float,
                "frames_analizados": int,
                "llamadas_llm": int
            }
        }
    """
    try:
        payload = await request.json()
        
        session_id = payload.get("session_id")
        ficha_maestra = payload.get("ficha_maestra")
        video_id = payload.get("video_id")
        
        # Validaciones
        if not session_id:
            raise HTTPException(status_code=400, detail="session_id requerido")
        
        if not ficha_maestra:
            raise HTTPException(status_code=400, detail="ficha_maestra requerida")
        
        if not video_id:
            raise HTTPException(status_code=400, detail="video_id requerido")
        
        # Limpiar video_id: quitar extensiones (.mp4, .mov, etc)
        from pathlib import Path
        video_id_clean = Path(video_id).stem
        
        logger.info(f"[ENRICH] video_id original: {video_id}")
        logger.info(f"[ENRICH] video_id limpio: {video_id_clean}")
        
        # Verificar que el directorio de frames existe
        from src.constants import get_preprocessed_dir
        frames_path = get_preprocessed_dir() / video_id_clean
        logger.info(f"[ENRICH] Ruta frames: {frames_path}")
        logger.info(f"[ENRICH] Existe directorio: {frames_path.exists()}")
        
        if not frames_path.exists():
            logger.error(f"[ENRICH] ❌ Directorio no existe: {frames_path}")
            raise HTTPException(status_code=404, detail=f"Directorio de frames no encontrado: {video_id_clean}")
        
        # Importar función de enriquecimiento
        from src.llm.enriquecimiento import enriquecer_ficha_con_frames
        
        logger.info(f"[ENRICH] ✅ Iniciando enriquecimiento para session_id={session_id}")
        
        # Ejecutar enriquecimiento (síncrono, puede tardar ~60-90s)
        # Lo ejecutamos en thread pool para no bloquear el event loop de FastAPI
        loop = asyncio.get_event_loop()
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        
        logger.info(f"[ENRICH] Llamando enriquecer_ficha_con_frames...")
        
        try:
            resultado = await loop.run_in_executor(
                executor,
                enriquecer_ficha_con_frames,
                ficha_maestra,
                video_id_clean,  # Usar video_id sin extensión
                None,  # frames_dir (usa default)
                None,  # progress_callback (no usado en modo síncrono)
                None   # chat_fn (None = usa orchestrator real)
            )
            
            logger.info(f"[ENRICH] Resultado tipo: {type(resultado)}")
            logger.info(f"[ENRICH] Resultado: {resultado}")
            
            if resultado is None:
                logger.error(f"[ENRICH] ❌ enriquecer_ficha_con_frames retornó None!")
                raise ValueError("enriquecer_ficha_con_frames retornó None en lugar de (ficha, stats)")
            
            if not isinstance(resultado, tuple) or len(resultado) != 2:
                logger.error(f"[ENRICH] ❌ Resultado no es tupla de 2 elementos: {type(resultado)}, len={len(resultado) if isinstance(resultado, (tuple, list)) else 'N/A'}")
                raise ValueError(f"enriquecer_ficha_con_frames retornó {type(resultado)} en lugar de tuple[dict, dict]")
            
            ficha_enriquecida, stats = resultado
            logger.info(f"[ENRICH] ✅ Desempaquetado exitoso")
        except Exception as e:
            logger.error(f"[ENRICH] ❌ Error en ejecución: {e}", exc_info=True)
            raise
        
        # Guardar resultados en sesión
        from backend.services.session_store import cargar_sesion_proyecto, guardar_sesion_proyecto
        
        proyecto = cargar_sesion_proyecto(session_id)
        if proyecto:
            # Guardar copia original si no existe
            if "ficha_maestra_original" not in proyecto:
                proyecto["ficha_maestra_original"] = deepcopy(ficha_maestra)
            
            # Actualizar ficha y stats
            proyecto["ficha_maestra"] = ficha_enriquecida
            proyecto["enriquecimiento_stats"] = stats
            
            guardar_sesion_proyecto(proyecto)
            logger.info(f"Sesión actualizada con {stats.get('personajes_enriquecidos', 0)} personajes y {stats.get('escenarios_enriquecidos', 0)} escenarios enriquecidos")
        
        return {
            "ficha_enriquecida": ficha_enriquecida,
            "stats": stats
        }
        
    except HTTPException:
        raise
    except FileNotFoundError as exc:
        logger.error(f"Frames no encontrados: {exc}")
        raise HTTPException(status_code=404, detail=f"Frames no encontrados: {exc}")
    except ValueError as exc:
        logger.error(f"Ficha inválida: {exc}")
        raise HTTPException(status_code=400, detail=f"Ficha inválida: {exc}")
    except Exception as exc:
        logger.error(f"Error en enriquecimiento: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error al enriquecer ficha: {exc}")


@router.post("/enriquecer-ficha/stream")
async def enriquecer_ficha_stream(request: Request):
    """
    Enriquecer ficha con progreso en tiempo real via Server-Sent Events (SSE).
    
    Body: (mismo que /enriquecer-ficha)
        session_id: str
        ficha_maestra: dict
        video_id: str
    
    Returns:
        Server-Sent Events stream con:
        - event: progress, data: {"progreso": 0.5, "detalle": "Analizando P1..."}
        - event: complete, data: {"ficha_enriquecida": {...}, "stats": {...}}
        - event: error, data: {"error": "mensaje"}
    """
    try:
        payload = await request.json()
        
        session_id = payload.get("session_id")
        ficha_maestra = payload.get("ficha_maestra")
        video_id = payload.get("video_id")
        
        # Validaciones
        if not session_id or not ficha_maestra or not video_id:
            raise HTTPException(status_code=400, detail="Faltan parámetros requeridos")
        
        # Limpiar video_id: quitar extensiones (.mp4, .mov, etc)
        from pathlib import Path
        video_id_clean = Path(video_id).stem
        
        logger.info(f"Iniciando enriquecimiento SSE para session_id={session_id}, video_id={video_id_clean}")
        
        async def event_generator():
            """Generador de eventos SSE con progreso en tiempo real"""
            try:
                # Importar función de enriquecimiento
                from src.llm.enriquecimiento import enriquecer_ficha_con_frames
                
                # Queue para comunicación con callback
                progress_queue = asyncio.Queue()
                loop = asyncio.get_event_loop()
                
                def progress_callback(prog: dict):
                    """Callback que pushea progreso a la queue"""
                    # Poner en queue de forma thread-safe
                    asyncio.run_coroutine_threadsafe(
                        progress_queue.put(prog),
                        loop
                    )
                
                # Ejecutar enriquecimiento en thread separado
                executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
                
                future = executor.submit(
                    enriquecer_ficha_con_frames,
                    ficha_maestra,
                    video_id_clean,  # Usar video_id sin extensión
                    None,  # frames_dir (default)
                    progress_callback,
                    None   # chat_fn (None = usa orchestrator real)
                )
                
                # Consumir eventos de progreso mientras se ejecuta
                while not future.done():
                    try:
                        # Esperar evento con timeout
                        prog = await asyncio.wait_for(progress_queue.get(), timeout=0.5)
                        
                        # Enviar evento SSE
                        yield f"event: progress\n"
                        yield f"data: {json.dumps(prog, ensure_ascii=False)}\n\n"
                        
                    except asyncio.TimeoutError:
                        # No hay eventos, continuar esperando
                        continue
                
                # Consumir eventos restantes en la queue
                while not progress_queue.empty():
                    prog = await progress_queue.get()
                    yield f"event: progress\n"
                    yield f"data: {json.dumps(prog, ensure_ascii=False)}\n\n"
                
                # Obtener resultado final
                ficha_enriquecida, stats = future.result()
                
                # Guardar en sesión
                from backend.services.session_store import cargar_sesion_proyecto, guardar_sesion_proyecto
                
                proyecto = cargar_sesion_proyecto(session_id)
                if proyecto:
                    if "ficha_maestra_original" not in proyecto:
                        proyecto["ficha_maestra_original"] = deepcopy(ficha_maestra)
                    
                    proyecto["ficha_maestra"] = ficha_enriquecida
                    proyecto["enriquecimiento_stats"] = stats
                    
                    guardar_sesion_proyecto(proyecto)
                    logger.info(f"Sesión SSE actualizada: {stats.get('personajes_enriquecidos', 0)} personajes, {stats.get('escenarios_enriquecidos', 0)} escenarios")
                
                # Enviar evento de completado
                yield f"event: complete\n"
                yield f"data: {json.dumps({'ficha_enriquecida': ficha_enriquecida, 'stats': stats}, ensure_ascii=False)}\n\n"
                
            except Exception as exc:
                logger.error(f"Error en stream: {exc}", exc_info=True)
                yield f"event: error\n"
                yield f"data: {json.dumps({'error': str(exc)}, ensure_ascii=False)}\n\n"
        
        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"  # Desactivar buffering en Nginx
            }
        )
        
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Error iniciando stream: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/status/{session_id}")
async def get_enriquecimiento_status(session_id: str):
    """
    Obtener estado del enriquecimiento para una sesión.
    
    Returns:
        {
            "enriquecido": bool,
            "stats": {...} | null,
            "fecha_enriquecimiento": str | null
        }
    """
    try:
        from backend.services.session_store import cargar_sesion_proyecto
        
        proyecto = cargar_sesion_proyecto(session_id)
        if not proyecto:
            raise HTTPException(status_code=404, detail=f"Sesión '{session_id}' no encontrada")
        
        enriquecimiento_stats = proyecto.get("enriquecimiento_stats")
        
        return {
            "enriquecido": enriquecimiento_stats is not None,
            "stats": enriquecimiento_stats,
            "fecha_enriquecimiento": proyecto.get("fecha_enriquecimiento")
        }
        
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Error obteniendo status: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))

