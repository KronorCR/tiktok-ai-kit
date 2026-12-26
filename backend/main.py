"""
FastAPI main app - TikTok Historia Generator V2
REESCRITO 2026-12-25 21:37 - Sin cache
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app = FastAPI(
    title="TikTok Historia Generator API",
    description="REST API para generación de historias TikTok con LLMs",
    version="2.0.1"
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
    return {"status": "ok", "version": "2.0.1"}

# Importar y registrar router DESPUÉS de crear app
from backend.routers.session import router as session_router
app.include_router(session_router, prefix="/api", tags=["Session"])

# Frontend estático
app.mount("/css", StaticFiles(directory="frontend/css"), name="css")
app.mount("/js", StaticFiles(directory="frontend/js"), name="js")

@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    return FileResponse("frontend/index.html")