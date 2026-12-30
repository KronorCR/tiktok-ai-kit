"""
FastAPI main app - TikTok Historia Generator V2
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app = FastAPI(
    title="TikTok Historia Generator API",
    description="REST API para generacion de historias TikTok con LLMs",
    version="2.0.2",
    docs_url="/api/docs",
    redoc_url=None,  # ReDoc deshabilitado (bloqueado por Tracking Prevention)
    openapi_url="/api/openapi.json"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health():
    return {"status": "ok", "version": "2.0.2"}

# Importar routers
from backend.routers.session import router as session_router
from backend.routers.historia import router as historia_router
from backend.routers.enriquecimiento import router as enriquecimiento_router

app.include_router(session_router, prefix="/api", tags=["Session"])
app.include_router(historia_router, prefix="/api/historia", tags=["Historia"])
app.include_router(enriquecimiento_router, prefix="/api/enriquecimiento", tags=["Enriquecimiento"])

# Frontend estatico
app.mount("/css", StaticFiles(directory="frontend/css"), name="css")
app.mount("/js", StaticFiles(directory="frontend/js"), name="js")

# Frames extraidos de videos (Paso 2 Remake)
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from constants import get_preprocessed_dir
from pipeline_utils import asegurar_imagen_local
import storage

@app.get("/frames/{video_stem}/{filename}")
async def serve_frame(video_stem: str, filename: str):
    """Servir frame extraído de video"""
    # Buscar en preprocessed/{video_stem}/frames_gemini/
    frames_dir = get_preprocessed_dir() / video_stem / "frames_gemini"
    frame_path = frames_dir / filename
    
    if not frame_path.exists():
        # Intentar en preprocessed/{video_stem}/frames/ también
        frames_dir_alt = get_preprocessed_dir() / video_stem / "frames"
        frame_path_alt = frames_dir_alt / filename
        if frame_path_alt.exists():
            return FileResponse(frame_path_alt)
        
        return {"error": "Frame not found", "searched": [str(frames_dir), str(frames_dir_alt)]}
    
    return FileResponse(frame_path)


@app.get("/r2/imagenes/{session_id}/{filename}")
async def serve_imagen_r2(session_id: str, filename: str):
    """
    Servir imagen desde R2 con cache local
    
    Path params:
        session_id: ID de sesión
        filename: Nombre del archivo (ej: personaje_frutimelón_paste.png)
    
    Returns:
        FileResponse: Imagen desde cache local (descarga de R2 si no existe)
    """
    try:
        # Construir key de R2
        key_r2 = f"imagenes/{session_id}/{filename}"
        
        # Asegurar que imagen esté disponible localmente
        # (descarga de R2 si no existe en cache)
        ruta_local = asegurar_imagen_local(session_id, key_r2)
        
        if not ruta_local or not ruta_local.exists():
            return {"error": "Imagen no encontrada en R2", "key": key_r2}
        
        # Determinar media type
        suffix = ruta_local.suffix.lower()
        media_type_map = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp",
        }
        media_type = media_type_map.get(suffix, "image/png")
        
        return FileResponse(ruta_local, media_type=media_type)
        
    except Exception as e:
        return {"error": f"Error sirviendo imagen: {str(e)}", "key": key_r2}


@app.get("/r2/videos/{session_id}/{filename}")
async def serve_video_r2(session_id: str, filename: str):
    """
    Servir video desde R2 con cache local
    
    Path params:
        session_id: ID de sesión
        filename: Nombre del archivo (ej: video.mp4)
    
    Returns:
        FileResponse: Video desde cache local (descarga de R2 si no existe)
    """
    try:
        # Construir key de R2
        key_r2 = f"videos/{session_id}/{filename}"
        
        # Verificar si existe en R2
        exists = storage.objeto_existe(key_r2)
        if not exists:
            return {"error": "Video no encontrado en R2", "key": key_r2}
        
        # Descargar a cache local si no existe
        from constants import get_input_videos_dir
        cache_dir = get_input_videos_dir() / session_id
        cache_dir.mkdir(parents=True, exist_ok=True)
        
        ruta_local = cache_dir / filename
        
        if not ruta_local.exists():
            # Descargar desde R2
            data = storage.leer_objeto(key_r2)
            if data:
                ruta_local.write_bytes(data)
        
        if not ruta_local.exists():
            return {"error": "No se pudo descargar video de R2", "key": key_r2}
        
        return FileResponse(ruta_local, media_type="video/mp4")
        
    except Exception as e:
        return {"error": f"Error sirviendo video: {str(e)}", "key": key_r2}

# Catch-all para frontend (debe ir al FINAL, después de todos los routers)
@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    # No capturar rutas de API (sin barra inicial porque full_path no la incluye)
    if full_path.startswith("api") or full_path == "health":
        return {"error": "Not found"}
    return FileResponse("frontend/index.html")