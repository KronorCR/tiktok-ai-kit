"""
FastAPI main app - TikTok Historia Generator V2
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

app = FastAPI(
    title="TikTok Historia Generator API",
    description="REST API para generación de historias TikTok con LLMs",
    version="2.0.0",
    docs_url="/api/docs",  # Swagger UI
    redoc_url="/api/redoc"  # ReDoc
)

# CORS (permitir frontend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción: ["https://tu-dominio.com"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check
@app.get("/health")
async def health():
    return {"status": "ok", "version": "2.0.0"}

# Incluir routers (añadir después en FASE 1)
# from backend.routers import session
# app.include_router(session.router, prefix="/api", tags=["Session"])

# Servir frontend estático (último, catch-all)
app.mount("/assets", StaticFiles(directory="frontend/assets"), name="assets")
app.mount("/css", StaticFiles(directory="frontend/css"), name="css")
app.mount("/js", StaticFiles(directory="frontend/js"), name="js")

@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    """Servir index.html para cualquier ruta (SPA)"""
    return FileResponse("frontend/index.html")
