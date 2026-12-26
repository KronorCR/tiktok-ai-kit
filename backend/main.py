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

app.include_router(session_router, prefix="/api", tags=["Session"])
app.include_router(historia_router, prefix="/api/historia", tags=["Historia"])

# Frontend estatico
app.mount("/css", StaticFiles(directory="frontend/css"), name="css")
app.mount("/js", StaticFiles(directory="frontend/js"), name="js")

# Catch-all para frontend (debe ir al FINAL, después de todos los routers)
@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    # No capturar rutas de API (sin barra inicial porque full_path no la incluye)
    if full_path.startswith("api") or full_path == "health":
        return {"error": "Not found"}
    return FileResponse("frontend/index.html")