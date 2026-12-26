# 📋 Plan de Migración: Streamlit → FastAPI + HTML/CSS/JS

## 🎯 Objetivo

Migrar la aplicación de generación de historias TikTok de **Streamlit** a **FastAPI (backend) + HTML/CSS/JS vanilla (frontend)** para lograr:

- ✅ **Slider 100% fluido** (sin paradas, navegable segundo a segundo)
- ✅ **Control total sobre UX** (animaciones, transiciones, interacciones)
- ✅ **Mejor performance** (separación frontend/backend)
- ✅ **Escalabilidad** (arquitectura REST API estándar)
- ✅ **Mantener toda la lógica Python** (LLM, ffmpeg, Whisper, SQLite)
- ✅ **MANTENER LA UI/UX ACTUAL** - El diseño visual debe verse igual que Streamlit

**IMPORTANTE**: La migración es **técnica**, no visual. El usuario final debe ver la **misma interfaz** que ya conoce, solo más fluida y rápida.

---

## 🌳 Estrategia Git: Desarrollo en Rama Paralela

### **Principio fundamental**:
> **NUNCA tocar `main` hasta que la nueva versión funcione 100%**

### **Flujo de ramas**:
```
main (producción Streamlit)
  │
  ├─── feature/fastapi-v2 (desarrollo FastAPI)
  │     │
  │     ├─── backend/         (FastAPI)
  │     ├─── frontend/        (HTML/CSS/JS)
  │     └─── tests/           (nuevos tests)
  │
  └─── Merge solo cuando esté probado y funcionando
```

### **Comandos Git clave**:
```bash
# Crear rama nueva
git checkout -b feature/fastapi-v2

# Trabajar en feature/fastapi-v2
git add .
git commit -m "feat: descripción del cambio"
git push origin feature/fastapi-v2

# Volver a main (versión Streamlit actual)
git checkout main

# Ver diferencias entre ramas
git diff main feature/fastapi-v2

# Cuando esté listo, merge a main
git checkout main
git merge feature/fastapi-v2
git push origin main
```

---

## 🗂️ Arquitectura del Proyecto Migrado

### **Estructura de carpetas**:
```
proyecto-tiktok/ (rama feature/fastapi-v2)
│
├── src/                           # ← MANTENER (código Streamlit original como referencia)
│   ├── app_v2.py                 # Referencia de flujo UI
│   ├── pasos_llm.py              # Lógica LLM (migrar a backend/services/)
│   ├── pipeline_utils.py         # Utils (migrar a backend/services/)
│   ├── produccion.py             # Producción video (migrar a backend/services/)
│   ├── historia.py               # Lógica historia (migrar a backend/services/)
│   ├── schemas_v2.py             # Schemas (migrar a backend/models/)
│   └── constants.py              # Constantes (migrar a backend/config.py)
│
├── backend/                       # ← NUEVO (FastAPI REST API)
│   ├── main.py                   # App FastAPI principal
│   │                             # - Monta frontend estático
│   │                             # - Define CORS
│   │                             # - Incluye routers
│   │
│   ├── config.py                 # Variables de entorno y configuración
│   │                             # - DATABASE_URL
│   │                             # - API_KEYS (Gemini, Groq, OpenAI)
│   │                             # - CORS_ORIGINS
│   │
│   ├── routers/                  # Endpoints REST agrupados por dominio
│   │   ├── __init__.py
│   │   ├── historia.py           # POST /api/generar-historia
│   │   │                         # POST /api/generar-versiones
│   │   │                         # POST /api/guardar-historia
│   │   ├── estilo.py             # POST /api/generar-estilo
│   │   │                         # GET /api/estilos-disponibles
│   │   ├── desglose.py           # POST /api/generar-desglose
│   │   │                         # PUT /api/actualizar-escena
│   │   ├── dialogos.py           # POST /api/generar-dialogos
│   │   │                         # PUT /api/actualizar-dialogo
│   │   ├── video.py              # POST /api/analizar-video (Whisper)
│   │   │                         # POST /api/subir-video
│   │   ├── produccion.py         # POST /api/generar-video-final
│   │   │                         # GET /api/status-produccion/{job_id}
│   │   └── session.py            # GET /api/session/{session_id}
│   │                             # POST /api/session/create
│   │
│   ├── services/                 # Lógica de negocio (migrado de src/)
│   │   ├── __init__.py
│   │   ├── pasos_llm.py          # Orquestación de llamadas LLM
│   │   ├── pipeline_utils.py     # Utils (sugerir_partes_paso_0, etc.)
│   │   ├── historia.py           # Validación y normalización de historias
│   │   ├── produccion.py         # ffmpeg, generación de videos
│   │   └── session_store.py      # Manejo de sesiones y BD
│   │
│   ├── models/                   # Pydantic models (request/response)
│   │   ├── __init__.py
│   │   ├── schemas.py            # HistoriaRequest, EstiloResponse, etc.
│   │   └── database.py           # SQLAlchemy models (si usas ORM)
│   │
│   ├── middleware/               # Middlewares custom
│   │   ├── __init__.py
│   │   ├── auth.py               # Auth opcional (JWT, API keys)
│   │   └── logging.py            # Logging de requests
│   │
│   └── utils/                    # Helpers generales
│       ├── __init__.py
│       ├── validators.py         # Validaciones custom
│       └── exceptions.py         # Excepciones custom
│
├── frontend/                      # ← NUEVO (HTML/CSS/JS vanilla)
│   ├── index.html                # Página principal (SPA)
│   │
│   ├── css/
│   │   ├── reset.css             # Reset CSS base
│   │   ├── variables.css         # Variables CSS (colores, fuentes, espaciado)
│   │   ├── styles.css            # Estilos globales
│   │   ├── components.css        # Componentes reutilizables
│   │   │                         # - .slider-duracion
│   │   │                         # - .card-modo
│   │   │                         # - .paso-container
│   │   └── pasos.css             # Estilos específicos de cada paso
│   │
│   ├── js/
│   │   ├── config.js             # Configuración (API_URL)
│   │   ├── app.js                # Lógica principal (inicialización, navegación)
│   │   ├── api.js                # Cliente API (fetch wrapper)
│   │   │                         # - generarHistoria()
│   │   │                         # - generarEstilo()
│   │   │                         # - generarDesglose()
│   │   ├── state.js              # Estado global (sessionStorage + memoria)
│   │   ├── pasos/
│   │   │   ├── paso0-inicio.js   # Lógica Paso 0 (modo, idioma, duración)
│   │   │   ├── paso1-estilo.js   # Lógica Paso 1 (selección estilo)
│   │   │   ├── paso2-versiones.js# Lógica Paso 2 (3 versiones historia)
│   │   │   ├── paso3-desglose.js # Lógica Paso 3 (escenas)
│   │   │   ├── paso4-dialogos.js # Lógica Paso 4 (diálogos)
│   │   │   └── paso5-produccion.js# Lógica Paso 5 (generación video)
│   │   ├── components/
│   │   │   ├── slider-duracion.js# Slider fluido (tira de película)
│   │   │   ├── card-modo.js      # Tarjetas modo (Nueva/Remake/Segunda)
│   │   │   ├── progress-bar.js   # Barra de progreso
│   │   │   └── toast.js          # Notificaciones toast
│   │   └── utils/
│   │       ├── format.js         # formatTime(), formatDuration()
│   │       ├── validation.js     # Validaciones frontend
│   │       └── dom.js            # Helpers DOM
│   │
│   ├── assets/
│   │   ├── icons/                # Iconos SVG
│   │   ├── images/               # Imágenes estáticas
│   │   └── fonts/                # Fuentes custom (opcional)
│   │
│   └── pages/                    # Páginas adicionales (opcional)
│       ├── login.html            # Login (si añades auth)
│       └── error.html            # Página de error
│
├── data/                          # ← MANTENER (igual que ahora)
│   ├── sessions/                 # Sesiones guardadas
│   ├── checkpoints/              # Checkpoints intermedios
│   ├── preprocessed/             # Videos preprocesados
│   └── tiktok_historias.db       # Base de datos SQLite
│
├── tests/                         # ← EXPANDIR (añadir tests FastAPI)
│   ├── test_app_v2.py            # Tests Streamlit (mantener como referencia)
│   ├── test_api/                 # Tests FastAPI (nuevos)
│   │   ├── test_historia.py      # Tests endpoint historia
│   │   ├── test_estilo.py        # Tests endpoint estilo
│   │   └── test_video.py         # Tests endpoint video
│   └── test_services/            # Tests lógica de negocio
│       ├── test_pasos_llm.py
│       └── test_pipeline_utils.py
│
├── docs/                          # ← NUEVO (documentación técnica)
│   ├── API.md                    # Documentación de endpoints
│   ├── ARQUITECTURA.md           # Diagrama de arquitectura
│   └── MIGRACION.md              # Notas de migración
│
├── .env                           # Variables de entorno (NO commitear)
├── .env.example                  # Ejemplo de variables (SÍ commitear)
├── .gitignore                    # Ignorar data/, .env, __pycache__/
├── requirements.txt              # Dependencias Python
├── Procfile                      # Railway config
├── railway.toml                  # Railway config avanzada (opcional)
├── README.md                     # Instrucciones del proyecto
└── PLAN_MIGRACION_FASTAPI.md     # Este archivo
```

---

## 🔧 Stack Tecnológico

### **Backend: FastAPI + Python 3.11**

**Dependencias principales**:
```txt
# Web framework
fastapi==0.109.0
uvicorn[standard]==0.27.0
python-multipart==0.0.6

# Validación
pydantic==2.5.3
pydantic-settings==2.1.0

# LLM APIs (mantener actuales)
google-generativeai==0.3.2
groq==0.4.1
openai==1.12.0

# Video/Audio processing (mantener actuales)
ffmpeg-python==0.2.0
openai-whisper==20231117

# Base de datos
sqlalchemy==2.0.25
aiosqlite==0.19.0  # Async SQLite

# Utils
python-dotenv==1.0.0
httpx==0.26.0  # Cliente HTTP async

# CORS
python-multipart==0.0.6
```

**Instalación**:
```bash
pip install -r requirements.txt
```

---

### **Frontend: HTML5 + CSS3 + JavaScript ES6+**

**Sin frameworks** (vanilla JS):
- ✅ Más rápido (sin bundle)
- ✅ Más simple (sin build step)
- ✅ Más control (sin abstracciones)

**Librerías opcionales** (vía CDN):
```html
<!-- Opcional: Axios para HTTP (alternativa a fetch) -->
<script src="https://cdn.jsdelivr.net/npm/axios/dist/axios.min.js"></script>

<!-- Opcional: Day.js para fechas -->
<script src="https://cdn.jsdelivr.net/npm/dayjs@1/dayjs.min.js"></script>
```

---

## 📐 Arquitectura Lógica

### **Flujo de datos**:

```
┌─────────────────────────────────────────────────────────────┐
│                       FRONTEND                               │
│  (HTML/CSS/JS - http://localhost:8000/)                     │
│                                                              │
│  Paso 0: Usuario elige modo, idioma, duración              │
│    ↓                                                         │
│  slider.js actualiza UI localmente (fluido)                 │
│    ↓                                                         │
│  Al soltar: api.js POST /api/session/update                │
└─────────────────────────────────────────────────────────────┘
                            │
                            │ HTTP POST
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                       BACKEND                                │
│  (FastAPI - http://localhost:8000/api/)                     │
│                                                              │
│  routers/session.py recibe request                          │
│    ↓                                                         │
│  services/session_store.py guarda en BD                     │
│    ↓                                                         │
│  Retorna JSON: {"status": "ok", "proyecto": {...}}         │
└─────────────────────────────────────────────────────────────┘
                            │
                            │ JSON response
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                       FRONTEND                               │
│                                                              │
│  api.js recibe response                                     │
│    ↓                                                         │
│  state.js actualiza estado global                           │
│    ↓                                                         │
│  UI se actualiza (siguiente paso habilitado)                │
└─────────────────────────────────────────────────────────────┘
```

---

### **Separación de responsabilidades**:

| Capa | Responsabilidad | Tecnología |
|------|----------------|------------|
| **Presentación** | UI/UX, interacciones, validaciones visuales | HTML/CSS/JS |
| **API** | Endpoints REST, validación requests, auth | FastAPI |
| **Lógica de Negocio** | Orquestación LLM, cálculos, reglas | Python (services/) |
| **Integración** | Llamadas a APIs externas (Gemini, Groq) | Python (llm/) |
| **Procesamiento** | ffmpeg, Whisper, manipulación video/audio | Python (produccion.py) |
| **Persistencia** | SQLite, sesiones, checkpoints | Python (session_store.py) |

---

## 🚀 Fases de Migración

### **FASE 0: Setup y Preparación** (1 día)

#### **Objetivos**:
- ✅ Crear rama `feature/fastapi-v2`
- ✅ Instalar dependencias FastAPI
- ✅ Crear estructura de carpetas
- ✅ Configurar FastAPI básico (hello world)
- ✅ Configurar CORS
- ✅ Probar localmente

#### **Tareas**:

**1. Crear rama nueva**:
```bash
# Asegurarse de estar en main actualizado
git checkout main
git pull origin main

# Crear y cambiar a rama nueva
git checkout -b feature/fastapi-v2

# Verificar
git branch
# * feature/fastapi-v2
#   main
```

**2. Crear estructura de carpetas**:
```bash
mkdir -p backend/{routers,services,models,middleware,utils}
mkdir -p frontend/{css,js/{pasos,components,utils},assets/{icons,images}}
mkdir -p tests/{test_api,test_services}
mkdir -p docs

# Crear __init__.py en paquetes Python
touch backend/__init__.py
touch backend/routers/__init__.py
touch backend/services/__init__.py
touch backend/models/__init__.py
touch backend/middleware/__init__.py
touch backend/utils/__init__.py
```

**3. Crear FastAPI básico** (`backend/main.py`):
```python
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

# Incluir routers (añadir después)
# from backend.routers import historia, estilo, desglose
# app.include_router(historia.router, prefix="/api", tags=["Historia"])
# app.include_router(estilo.router, prefix="/api", tags=["Estilo"])

# Servir frontend estático (último, catch-all)
app.mount("/assets", StaticFiles(directory="frontend/assets"), name="assets")
app.mount("/css", StaticFiles(directory="frontend/css"), name="css")
app.mount("/js", StaticFiles(directory="frontend/js"), name="js")

@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):
    """Servir index.html para cualquier ruta (SPA)"""
    return FileResponse("frontend/index.html")
```

**4. Actualizar requirements.txt**:
```bash
# Añadir al final de requirements.txt
echo "fastapi==0.109.0" >> requirements.txt
echo "uvicorn[standard]==0.27.0" >> requirements.txt
echo "python-multipart==0.0.6" >> requirements.txt
echo "aiosqlite==0.19.0" >> requirements.txt
```

**5. Crear Procfile para Railway**:
```bash
echo "web: uvicorn backend.main:app --host 0.0.0.0 --port=\$PORT" > Procfile
```

**6. Crear frontend básico** (`frontend/index.html`):
```html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TikTok Historia Generator</title>
    <link rel="stylesheet" href="/css/styles.css">
</head>
<body>
    <div id="app">
        <h1>🎬 TikTok Historia Generator V2</h1>
        <p>FastAPI + HTML/CSS/JS - Versión en desarrollo</p>
        
        <button id="testApi">Test API Connection</button>
        <pre id="apiResponse"></pre>
    </div>
    
    <script src="/js/app.js"></script>
</body>
</html>
```

**7. Crear JavaScript básico** (`frontend/js/app.js`):
```javascript
// app.js - Inicialización
console.log('TikTok Historia Generator V2 - Loaded');

document.getElementById('testApi')?.addEventListener('click', async () => {
    try {
        const response = await fetch('/health');
        const data = await response.json();
        document.getElementById('apiResponse').textContent = JSON.stringify(data, null, 2);
    } catch (error) {
        console.error('Error:', error);
        document.getElementById('apiResponse').textContent = 'Error: ' + error.message;
    }
});
```

**8. Crear CSS básico** (`frontend/css/styles.css`):
```css
/* styles.css */
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #f5f5f5;
    color: #262730;
    padding: 20px;
}

#app {
    max-width: 1200px;
    margin: 0 auto;
    background: white;
    padding: 40px;
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}

h1 {
    color: #0068C9;
    margin-bottom: 20px;
}

button {
    background: #0068C9;
    color: white;
    border: none;
    padding: 12px 24px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 16px;
    font-weight: 500;
}

button:hover {
    background: #0056a3;
}

pre {
    background: #f0f2f6;
    padding: 16px;
    border-radius: 6px;
    margin-top: 16px;
    overflow-x: auto;
}
```

**9. Probar localmente**:
```bash
# En rama feature/fastapi-v2

# Instalar dependencias nuevas
pip install fastapi uvicorn python-multipart aiosqlite

# Correr FastAPI
uvicorn backend.main:app --reload --port 8000

# Abrir navegador
# http://localhost:8000  → Frontend
# http://localhost:8000/health  → API health check
# http://localhost:8000/api/docs  → Swagger UI
```

**10. Commit inicial**:
```bash
git add backend/ frontend/ Procfile requirements.txt
git commit -m "feat(setup): estructura inicial FastAPI + frontend básico"
git push origin feature/fastapi-v2
```

#### **Criterios de éxito FASE 0**:
- [x] `uvicorn backend.main:app --reload` corre sin errores
- [ ] `http://localhost:8000` muestra frontend básico (PENDIENTE testing manual)
- [ ] `http://localhost:8000/health` retorna `{"status": "ok"}` (PENDIENTE testing manual)
- [ ] `http://localhost:8000/api/docs` muestra Swagger UI (PENDIENTE testing manual)
- [ ] Botón "Test API Connection" funciona (PENDIENTE testing manual)
- [x] Commit en rama `feature/fastapi-v2` subido a GitHub

**Estado**: ✅ **FASE 0 COMPLETADA Y VALIDADA**  
**Validación**: Usuario confirmó que FastAPI + frontend básico funcionan correctamente  
**Fecha completada**: 2024-12-25  
**Próxima fase**: FASE 1 (Backend - Endpoints de Sesión)

---

---

### **FASE 1: Backend - Endpoints Básicos** (3-4 días)

#### **Objetivos**:
- ✅ Migrar `schemas_v2.py` a Pydantic models
- ✅ Crear endpoint `/api/session/create`
- ✅ Crear endpoint `/api/session/{session_id}`
- ✅ Crear endpoint `/api/session/update`
- ✅ Migrar `session_store.py` a FastAPI
- ✅ Probar con Postman/curl

#### **Tareas**:

**1. Migrar schemas** (`backend/models/schemas.py`):
```python
"""
Pydantic models para request/response
Migrado de src/schemas_v2.py
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime

class SessionCreateRequest(BaseModel):
    """Request para crear nueva sesión"""
    modo: Literal["nueva_historia", "remake", "segunda_parte"]
    idioma: str = "es"
    duracion_s: int = Field(ge=40, le=120)

class SessionUpdateRequest(BaseModel):
    """Request para actualizar sesión"""
    session_id: str
    proyecto: dict  # Proyecto completo

class SessionResponse(BaseModel):
    """Response con datos de sesión"""
    session_id: str
    proyecto: dict
    created_at: datetime
    updated_at: datetime

class HistoriaGenerarRequest(BaseModel):
    """Request para generar historia (Paso 2)"""
    session_id: str
    idea_inicial: str
    estilo: str
    idioma: str = "es"
    duracion_s: int

class HistoriaGenerarResponse(BaseModel):
    """Response con 3 versiones de historia"""
    versiones: list[dict]
    metadata: dict
```

**2. Crear router de sesiones** (`backend/routers/session.py`):
```python
"""
Router para manejo de sesiones
"""
from fastapi import APIRouter, HTTPException
from backend.models.schemas import SessionCreateRequest, SessionResponse
from backend.services.session_store import (
    crear_sesion_proyecto,
    cargar_sesion_proyecto,
    guardar_sesion_proyecto
)

router = APIRouter()

@router.post("/session/create", response_model=SessionResponse)
async def create_session(request: SessionCreateRequest):
    """
    Crear nueva sesión de proyecto
    """
    try:
        proyecto = crear_sesion_proyecto(
            modo=request.modo,
            idioma=request.idioma,
            duracion_s=request.duracion_s
        )
        return SessionResponse(
            session_id=proyecto["session_id"],
            proyecto=proyecto,
            created_at=proyecto["created_at"],
            updated_at=proyecto["updated_at"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/session/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """
    Cargar sesión existente
    """
    proyecto = cargar_sesion_proyecto(session_id)
    if not proyecto:
        raise HTTPException(status_code=404, detail="Sesión no encontrada")
    return SessionResponse(
        session_id=session_id,
        proyecto=proyecto,
        created_at=proyecto.get("created_at"),
        updated_at=proyecto.get("updated_at")
    )

@router.put("/session/update")
async def update_session(request: SessionUpdateRequest):
    """
    Actualizar sesión (guardar cambios)
    """
    try:
        guardar_sesion_proyecto(request.proyecto)
        return {"status": "ok", "session_id": request.session_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

**3. Adaptar `session_store.py`** (`backend/services/session_store.py`):
```python
"""
Manejo de sesiones y persistencia
Migrado de src/session_store.py
"""
import os
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

# Importar constants (mantener lógica actual)
from src.constants import get_sessions_dir

def crear_sesion_proyecto(modo: str, idioma: str = "es", duracion_s: int = 72) -> dict:
    """
    Crear nuevo proyecto con session_id único
    """
    session_id = f"sess_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    proyecto = {
        "session_id": session_id,
        "modo": modo,
        "idioma": idioma,
        "duracion_s": duracion_s,
        "duracion_modo": "corto" if duracion_s <= 50 else "largo",
        "num_partes": 1,  # Calcular con sugerir_partes_paso_0
        "paso_actual": "inicio",
        "pasos_completados": [],
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat()
    }
    
    # Guardar en disco
    guardar_sesion_proyecto(proyecto)
    
    return proyecto

def cargar_sesion_proyecto(session_id: str) -> Optional[dict]:
    """
    Cargar proyecto desde disco
    """
    sessions_dir = get_sessions_dir()
    session_path = Path(sessions_dir) / f"{session_id}.json"
    
    if not session_path.exists():
        return None
    
    with open(session_path, "r", encoding="utf-8") as f:
        return json.load(f)

def guardar_sesion_proyecto(proyecto: dict):
    """
    Guardar proyecto en disco
    """
    sessions_dir = get_sessions_dir()
    session_id = proyecto["session_id"]
    session_path = Path(sessions_dir) / f"{session_id}.json"
    
    # Actualizar timestamp
    proyecto["updated_at"] = datetime.now().isoformat()
    
    with open(session_path, "w", encoding="utf-8") as f:
        json.dump(proyecto, f, ensure_ascii=False, indent=2)
```

**4. Incluir router en main** (`backend/main.py`):
```python
# Añadir después de crear app
from backend.routers import session

app.include_router(session.router, prefix="/api", tags=["Session"])
```

**5. Probar con curl**:
```bash
# Crear sesión
curl -X POST http://localhost:8000/api/session/create \
  -H "Content-Type: application/json" \
  -d '{"modo": "nueva_historia", "idioma": "es", "duracion_s": 72}'

# Respuesta esperada:
# {
#   "session_id": "sess_20241225_193000",
#   "proyecto": {...},
#   "created_at": "2024-12-25T19:30:00",
#   "updated_at": "2024-12-25T19:30:00"
# }

# Cargar sesión
curl http://localhost:8000/api/session/sess_20241225_193000
```

**6. Commit**:
```bash
git add backend/
git commit -m "feat(backend): endpoints de sesión (create, get, update)"
git push origin feature/fastapi-v2
```

#### **Criterios de éxito FASE 1**:
- [x] `POST /api/session/create` retorna session_id válido
- [x] `GET /api/session/{session_id}` retorna proyecto completo
- [x] `PUT /api/session/update` guarda cambios en disco
- [x] Archivo JSON se crea en `data/sessions/`
- [x] Swagger UI muestra los 5 endpoints
- [x] Tests con PowerShell/Swagger UI pasan
- [x] Código commiteado en rama `feature/fastapi-v2`

**Estado**: ✅ **FASE 1 COMPLETADA Y VALIDADA**  
**Validación**: Usuario confirmó que todos los endpoints funcionan correctamente  
**Session creada**: `e0c8632b054b`  
**Fecha completada**: 2024-12-25  
**Próxima fase**: FASE 2 (Frontend Paso 0 con slider fluido)

---

---

### **FASE 2: Frontend - Paso 0 (Inicio) Completo** (3-4 días)

#### **Objetivos**:
- ✅ **REPLICAR UI de Streamlit existente** (mantener diseño actual)
- ✅ Implementar slider de duración 100% fluido (tira de película)
- ✅ Implementar tarjetas de modo (Nueva/Remake/Segunda) - **mismo diseño que Streamlit**
- ✅ Implementar selector de idioma - **mismo diseño que Streamlit**
- ✅ Integrar con API `/api/session/create`
- ✅ Validación proactiva (Remake/Segunda requiere video)
- ✅ Sugerencia de partes en tiempo real
- ✅ Navegación al Paso 1

**NOTA IMPORTANTE**: La UI debe verse **idéntica** a la versión Streamlit actual. Solo cambia la tecnología subyacente (FastAPI en lugar de Streamlit), pero el usuario no debe notar diferencia visual.

#### **Tareas**:

**1. Crear componente slider fluido** (`frontend/js/components/slider-duracion.js`):
```javascript
/**
 * Slider de duración fluido con tira de película
 * - Step 1s durante drag (40, 41, 42... 120)
 * - Redondea a múltiplo de 6 al soltar
 * - Actualiza UI localmente (sin llamadas API)
 */

export class SliderDuracion {
    constructor(containerId, initialValue = 72, onChange) {
        this.container = document.getElementById(containerId);
        this.value = initialValue;
        this.onChange = onChange;
        this.isDragging = false;
        
        this.render();
        this.attachListeners();
    }
    
    render() {
        const html = `
            <div class="slider-duracion">
                <div class="time-display" id="timeDisplay">
                    ${this.formatTime(this.value)}
                </div>
                
                <div class="film-strip">
                    <div class="film-progress" id="filmProgress" 
                         style="width: ${this.getPercentage(this.value)}%">
                    </div>
                </div>
                
                <input type="range" 
                       id="durationSlider" 
                       class="duration-slider"
                       min="40" 
                       max="120" 
                       step="1" 
                       value="${this.value}">
                
                <div class="slider-labels">
                    <span>Mínimo 0:40</span>
                    <span id="currentLabel">Arrastra para ajustar</span>
                    <span>Máximo 2:00</span>
                </div>
                
                <div class="context-box">
                    <span class="icon">🎯</span>
                    <span id="contextText">${this.getContext(this.value)}</span>
                </div>
                
                <div class="suggestion-box">
                    <span id="suggestionText">${this.getSuggestion(this.value)}</span>
                </div>
            </div>
        `;
        
        this.container.innerHTML = html;
    }
    
    attachListeners() {
        const slider = document.getElementById('durationSlider');
        
        slider.addEventListener('mousedown', () => {
            this.isDragging = true;
        });
        
        slider.addEventListener('input', (e) => {
            const value = parseInt(e.target.value);
            this.updateUI(value);
        });
        
        slider.addEventListener('mouseup', (e) => {
            if (this.isDragging) {
                this.isDragging = false;
                let finalValue = parseInt(e.target.value);
                
                // Redondear a múltiplo de 6
                finalValue = Math.round(finalValue / 6) * 6;
                
                slider.value = finalValue;
                this.value = finalValue;
                this.updateUI(finalValue);
                
                // Notificar cambio (llamar API)
                if (this.onChange) {
                    this.onChange(finalValue);
                }
            }
        });
        
        slider.addEventListener('touchend', () => {
            if (this.isDragging) {
                this.isDragging = false;
                let finalValue = parseInt(slider.value);
                finalValue = Math.round(finalValue / 6) * 6;
                slider.value = finalValue;
                this.value = finalValue;
                this.updateUI(finalValue);
                
                if (this.onChange) {
                    this.onChange(finalValue);
                }
            }
        });
    }
    
    updateUI(value) {
        document.getElementById('timeDisplay').textContent = this.formatTime(value);
        document.getElementById('filmProgress').style.width = this.getPercentage(value) + '%';
        document.getElementById('currentLabel').textContent = this.formatTime(value);
        document.getElementById('contextText').textContent = this.getContext(value);
        document.getElementById('suggestionText').textContent = this.getSuggestion(value);
    }
    
    formatTime(seconds) {
        const mins = Math.floor(seconds / 60);
        const secs = seconds % 60;
        return `${mins}:${secs.toString().padStart(2, '0')}`;
    }
    
    getPercentage(value) {
        return ((value - 40) / 80) * 100;
    }
    
    getContext(seconds) {
        if (seconds <= 50) {
            return 'Video corto, ideal para un único gancho directo';
        } else if (seconds <= 90) {
            return 'Duración clásica de TikTok, versátil y efectiva';
        } else {
            return 'Video largo, ideal para historias complejas';
        }
    }
    
    getSuggestion(seconds) {
        const umbral = 72 * 1.15; // 83s
        const parts = seconds <= umbral ? 1 : 2;
        
        if (parts === 1) {
            return '💡 Sugerencia: 1 parte (video completo en un solo TikTok)';
        } else {
            return `💡 Sugerencia: ${parts} partes (dividir en mini-series)`;
        }
    }
    
    getValue() {
        return this.value;
    }
}
```

**2. Crear CSS del slider** (`frontend/css/components.css`):
```css
/* Slider de duración con tira de película */
.slider-duracion {
    margin: 20px 0;
}

.time-display {
    text-align: center;
    font-size: 48px;
    font-weight: bold;
    color: #0068C9;
    font-family: monospace;
    margin-bottom: 20px;
}

.film-strip {
    position: relative;
    height: 60px;
    background: linear-gradient(to right, #1f1f1f 0%, #1f1f1f 100%);
    border-radius: 8px;
    overflow: hidden;
    box-shadow: inset 0 2px 8px rgba(0,0,0,0.3);
    margin-bottom: 20px;
}

.film-strip::before,
.film-strip::after {
    content: '';
    position: absolute;
    left: 0;
    width: 100%;
    height: 8px;
    background: repeating-linear-gradient(
        to right,
        #333 0px,
        #333 10px,
        transparent 10px,
        transparent 20px
    );
}

.film-strip::before {
    top: 0;
}

.film-strip::after {
    bottom: 0;
}

.film-progress {
    position: absolute;
    top: 0;
    left: 0;
    height: 100%;
    background: linear-gradient(135deg, #0068C9 0%, #00A4E4 100%);
    transition: width 0.05s linear;
    box-shadow: 2px 0 8px rgba(0, 104, 201, 0.5);
}

.duration-slider {
    width: 100%;
    height: 8px;
    -webkit-appearance: none;
    appearance: none;
    background: #e0e0e0;
    border-radius: 4px;
    outline: none;
    cursor: pointer;
}

.duration-slider::-webkit-slider-thumb {
    -webkit-appearance: none;
    appearance: none;
    width: 24px;
    height: 24px;
    background: #0068C9;
    border: 3px solid white;
    border-radius: 50%;
    cursor: grab;
    box-shadow: 0 2px 8px rgba(0,0,0,0.2);
    transition: transform 0.1s ease;
}

.duration-slider:active::-webkit-slider-thumb {
    cursor: grabbing;
    transform: scale(1.2);
}

.duration-slider::-moz-range-thumb {
    width: 24px;
    height: 24px;
    background: #0068C9;
    border: 3px solid white;
    border-radius: 50%;
    cursor: grab;
    box-shadow: 0 2px 8px rgba(0,0,0,0.2);
}

.slider-labels {
    display: flex;
    justify-content: space-between;
    font-size: 14px;
    color: #666;
    margin-top: 8px;
}

.context-box {
    background: #f0f2f6;
    border-radius: 8px;
    padding: 12px 16px;
    margin-top: 16px;
    display: flex;
    align-items: center;
    gap: 8px;
}

.context-box .icon {
    font-size: 18px;
}

.suggestion-box {
    background: #E3F2FD;
    border-left: 4px solid #0068C9;
    padding: 12px 16px;
    margin-top: 12px;
    border-radius: 4px;
    color: #0068C9;
    font-weight: 500;
}
```

**3. Crear Paso 0** (`frontend/js/pasos/paso0-inicio.js`):
```javascript
/**
 * Paso 0: Inicio
 * - Modo (Nueva/Remake/Segunda)
 * - Idioma
 * - Duración
 */

import { SliderDuracion } from '../components/slider-duracion.js';
import { createSession, updateSession } from '../api.js';
import { getState, setState } from '../state.js';

export class Paso0Inicio {
    constructor() {
        this.slider = null;
        this.modoSeleccionado = null;
        this.idiomaSeleccionado = 'es';
    }
    
    async render(containerId) {
        const container = document.getElementById(containerId);
        
        const html = `
            <div class="paso paso-0">
                <h2>🎬 Paso 0: Inicio</h2>
                
                <!-- Modo -->
                <div class="seccion">
                    <h3>1️⃣ ¿Qué tipo de historia?</h3>
                    <div class="tarjetas-modo">
                        <div class="tarjeta-modo" data-modo="nueva_historia">
                            <div class="icono">🆕</div>
                            <h4>Nueva Historia</h4>
                            <p>Crear desde cero con tu idea</p>
                        </div>
                        
                        <div class="tarjeta-modo" data-modo="remake">
                            <div class="icono">🔄</div>
                            <h4>Remake</h4>
                            <p>Mejorar una historia existente</p>
                            <div class="requisito">⚠️ Requiere video cargado</div>
                        </div>
                        
                        <div class="tarjeta-modo" data-modo="segunda_parte">
                            <div class="icono">➕</div>
                            <h4>Segunda Parte</h4>
                            <p>Continuar una historia previa</p>
                            <div class="requisito">⚠️ Requiere video cargado</div>
                        </div>
                    </div>
                </div>
                
                <!-- Idioma -->
                <div class="seccion">
                    <h3>2️⃣ ¿En qué idioma?</h3>
                    <select id="selectIdioma" class="select-idioma">
                        <option value="es">Español</option>
                        <option value="en">Inglés</option>
                        <option value="fr">Francés</option>
                        <option value="pt">Portugués</option>
                    </select>
                </div>
                
                <!-- Duración -->
                <div class="seccion">
                    <h3>3️⃣ ¿Qué duración objetivo para tu video?</h3>
                    <div id="sliderContainer"></div>
                </div>
                
                <!-- Botón continuar -->
                <button id="btnContinuar" class="btn-primary" disabled>
                    Continuar al Paso 1 →
                </button>
            </div>
        `;
        
        container.innerHTML = html;
        
        // Inicializar slider
        this.slider = new SliderDuracion('sliderContainer', 72, (value) => {
            this.onDuracionChange(value);
        });
        
        // Listeners
        this.attachListeners();
    }
    
    attachListeners() {
        // Tarjetas de modo
        document.querySelectorAll('.tarjeta-modo').forEach(tarjeta => {
            tarjeta.addEventListener('click', (e) => {
                const modo = e.currentTarget.dataset.modo;
                this.onModoSelect(modo);
            });
        });
        
        // Selector de idioma
        document.getElementById('selectIdioma').addEventListener('change', (e) => {
            this.idiomaSeleccionado = e.target.value;
            this.checkCanContinue();
        });
        
        // Botón continuar
        document.getElementById('btnContinuar').addEventListener('click', () => {
            this.onContinuar();
        });
    }
    
    onModoSelect(modo) {
        // Validar si requiere video
        if ((modo === 'remake' || modo === 'segunda_parte') && !this.tieneVideo()) {
            alert('⚠️ Este modo requiere que cargues un video primero en la pestaña Gemini');
            return;
        }
        
        this.modoSeleccionado = modo;
        
        // Highlight visual
        document.querySelectorAll('.tarjeta-modo').forEach(t => {
            t.classList.remove('selected');
        });
        document.querySelector(`[data-modo="${modo}"]`).classList.add('selected');
        
        this.checkCanContinue();
    }
    
    onDuracionChange(value) {
        console.log('Duración cambiada:', value);
        this.checkCanContinue();
    }
    
    checkCanContinue() {
        const canContinue = this.modoSeleccionado && this.idiomaSeleccionado && this.slider.getValue();
        document.getElementById('btnContinuar').disabled = !canContinue;
    }
    
    async onContinuar() {
        try {
            // Crear sesión en backend
            const response = await createSession({
                modo: this.modoSeleccionado,
                idioma: this.idiomaSeleccionado,
                duracion_s: this.slider.getValue()
            });
            
            // Guardar en estado global
            setState('session_id', response.session_id);
            setState('proyecto', response.proyecto);
            
            // Navegar a Paso 1
            window.app.navigateToPaso(1);
            
        } catch (error) {
            console.error('Error al crear sesión:', error);
            alert('Error al crear sesión. Intenta de nuevo.');
        }
    }
    
    tieneVideo() {
        const proyecto = getState('proyecto');
        return proyecto && proyecto.video_path;
    }
}
```

**4. Actualizar `app.js` principal**:
```javascript
/**
 * app.js - Aplicación principal
 */

import { Paso0Inicio } from './pasos/paso0-inicio.js';

class App {
    constructor() {
        this.pasoActual = 0;
        this.pasos = {
            0: new Paso0Inicio(),
            // 1: new Paso1Estilo(), // Añadir después
            // ...
        };
    }
    
    async init() {
        console.log('TikTok Historia Generator V2 - Inicializado');
        
        // Renderizar paso inicial
        await this.navigateToPaso(0);
    }
    
    async navigateToPaso(pasoNum) {
        this.pasoActual = pasoNum;
        const paso = this.pasos[pasoNum];
        
        if (!paso) {
            console.error('Paso no existe:', pasoNum);
            return;
        }
        
        await paso.render('app');
    }
}

// Inicializar app
window.app = new App();
document.addEventListener('DOMContentLoaded', () => {
    window.app.init();
});
```

**5. Crear cliente API** (`frontend/js/api.js`):
```javascript
/**
 * api.js - Cliente para llamadas al backend
 */

const API_URL = window.location.origin + '/api';

async function request(endpoint, options = {}) {
    const url = `${API_URL}${endpoint}`;
    
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json',
        },
    };
    
    const response = await fetch(url, { ...defaultOptions, ...options });
    
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Error en la petición');
    }
    
    return response.json();
}

export async function createSession(data) {
    return request('/session/create', {
        method: 'POST',
        body: JSON.stringify(data),
    });
}

export async function getSession(sessionId) {
    return request(`/session/${sessionId}`);
}

export async function updateSession(sessionId, proyecto) {
    return request('/session/update', {
        method: 'PUT',
        body: JSON.stringify({ session_id: sessionId, proyecto }),
    });
}
```

**6. Crear state manager** (`frontend/js/state.js`):
```javascript
/**
 * state.js - Estado global de la aplicación
 * Usa sessionStorage para persistencia
 */

const state = {
    session_id: null,
    proyecto: null,
};

export function getState(key) {
    if (state[key]) {
        return state[key];
    }
    
    // Intentar cargar de sessionStorage
    const stored = sessionStorage.getItem(key);
    if (stored) {
        try {
            state[key] = JSON.parse(stored);
            return state[key];
        } catch {
            return stored;
        }
    }
    
    return null;
}

export function setState(key, value) {
    state[key] = value;
    
    // Persistir en sessionStorage
    if (typeof value === 'object') {
        sessionStorage.setItem(key, JSON.stringify(value));
    } else {
        sessionStorage.setItem(key, value);
    }
}

export function clearState() {
    Object.keys(state).forEach(key => {
        state[key] = null;
    });
    sessionStorage.clear();
}
```

**7. Actualizar `index.html`**:
```html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TikTok Historia Generator</title>
    <link rel="stylesheet" href="/css/styles.css">
    <link rel="stylesheet" href="/css/components.css">
</head>
<body>
    <div id="app">
        <!-- Paso 0 se renderiza aquí -->
    </div>
    
    <script type="module" src="/js/app.js"></script>
</body>
</html>
```

**8. Probar localmente**:
```bash
# Correr FastAPI
uvicorn backend.main:app --reload --port 8000

# Abrir navegador
http://localhost:8000

# Verificar:
# 1. Tarjetas de modo clickeables
# 2. Slider fluido (40-120 sin paradas)
# 3. Sugerencia de partes cambia en 83-84s
# 4. Botón "Continuar" habilitado solo cuando todo completo
# 5. Al hacer clic en "Continuar", crea sesión en backend
```

**9. Commit**:
```bash
git add frontend/
git commit -m "feat(frontend): Paso 0 completo con slider fluido + integración API"
git push origin feature/fastapi-v2
```

#### **Criterios de éxito FASE 2**:
- [ ] Slider se mueve fluidamente de 40 a 120 (sin paradas)
- [ ] Tiempo muestra formato M:SS (ej: 1:12)
- [ ] Tira de película se llena progresivamente
- [ ] Sugerencia cambia en ~84s (1→2 partes)
- [ ] Tarjetas Remake/Segunda muestran requisito si no hay video
- [ ] Botón "Continuar" deshabilitado hasta completar todo
- [ ] Al continuar, crea sesión en backend (`POST /api/session/create`)
- [ ] Session ID guardado en sessionStorage
- [ ] Consola sin errores

---

### **FASE 3: Backend - Endpoints Historia/Estilo** (3-4 días)

#### **Objetivos**:
- [x] Crear endpoint `/api/historia/generar-ideas` (generar 3 premisas)
- [x] Crear endpoint `/api/historia/expandir-idea` (idea → ficha completa)
- [x] Crear endpoint `/api/historia/generar-versiones` (3 versiones historia)
- [x] Integrar funciones reales de `src/historia.py`:
  - [x] `_generar_3_ideas()` línea 915
  - [x] `generar_ficha_desde_idea()` línea 1294
  - [x] `generar_3_versiones_ollama()` línea 282
- [x] Usar orchestrator LLM unificado (Groq→Gemini→Ollama)
- [x] Documentar responses reales con ejemplos JSON
- [x] Probar con APIs reales (Groq) - ✅ Validado por usuario

**Estado**: ✅ FASE 3 COMPLETADA - Endpoints funcionando con LLM real
**Testing**: Endpoint `/generar-ideas` probado exitosamente, genera 3 ideas coherentes
**Commits**: `0e2c8cf`, `a6fd24b`, `df06acf`, `0330315`, `d245c5a`, `44bb5f8`
**Docs**: Ver `FASE_3_INSTRUCCIONES_FINALES.md` para testing completo

(Continúa con endpoints de cada paso...)

---

### **FASE 4: Frontend - Pasos 1-4** (5-6 días)

**Estado:** ✅ **FASE 4 COMPLETADA** | ⏳ **PENDIENTE: Testing completo**  
**Sub-fases:** 4.1 ✅ Estilo, 4.2 ✅ Versiones, 4.3 ✅ Desglose, 4.4 ✅ Personajes

#### **Completado:**
- [x] **Paso 1: Elegir Estilo** - 10 estilos predefinidos + modal estilo propio (commit `747590b`)
- [x] **Paso 2: Elegir Versión** - Flujo completo LLM (generar ideas → expandir → 3 versiones) con loading states (commit `9d1251e`)
- [x] **Paso 3: Desglose Escenas** - Tabla editable con ContentEditable, agregar/eliminar escenas/diálogos (commit `b0b685c`)
- [x] **Paso 4: Personajes** - Fichas completas editables con LLM (commit `c759e2d`)
- [x] Integrado con endpoints FASE 3 (`/generar-ideas`, `/expandir-idea`, `/generar-versiones`, `/generar-personajes`)
- [x] Loading states con progress bar fake logarítmica (rápido inicio, lento al 90%)
- [x] Responsive design (desktop + mobile)

#### **Componentes Creados:**
```
✅ frontend/js/pasos/paso1-estilo.js           (Lógica selección estilo)
✅ frontend/js/pasos/paso2-versiones.js        (Flujo 3 pasos LLM)
✅ frontend/js/pasos/paso3-desglose.js         (Tabla editable + guardar)
✅ frontend/js/pasos/paso4-personajes.js       (Fichas personajes con LLM)
✅ frontend/js/components/tarjeta-estilo.js    (Card estilo con imagen)
✅ frontend/js/components/tarjeta-idea.js      (Card idea con botón elegir)
✅ frontend/js/components/tarjeta-version.js   (Card versión detallada)
✅ frontend/js/components/loading-spinner.js   (Spinner + progress bar fake)
✅ frontend/js/components/tabla-escenas.js     (Tabla editable inline)
✅ frontend/js/components/ficha-personaje.js   (Ficha personaje completa editable)
✅ frontend/js/components/modal-estilo-propio.js (Formulario crear estilo)
✅ frontend/css/paso1-estilo.css               (Grid estilos, modal)
✅ frontend/css/paso2-versiones.css            (Tarjetas, loading)
✅ frontend/css/paso3-desglose.css             (Tabla responsive)
✅ frontend/css/paso4-personajes.css           (Fichas personajes)
✅ frontend/assets/estilos.json                (10 estilos predefinidos)
✅ backend/routers/historia.py                 (Endpoint /generar-personajes)
```

#### **Pendiente:**
- [ ] Testing manual Paso 1-4 en navegador (flujo completo)
- [ ] Validar latencias LLM en Paso 4 (20-30s esperados)

**Ver:** `FASE_4_PLAN_DETALLADO.md` para plan completo

**Commits FASE 4:**
- `d02ab36` - docs: FASE 4 plan detallado
- `a38b9c5` - docs: actualizar plan maestro FASE 4 iniciada
- `747590b` - feat(fase4.1): Paso 1 Elegir Estilo completo
- `9d1251e` - feat(fase4.2): Paso 2 Elegir Version completo con LLM
- `b0b685c` - feat(fase4.3): Paso 3 Desglose Escenas completo
- `c759e2d` - feat(fase4.4): Paso 4 Personajes completo con LLM

---

### **FASE 5: Backend - Endpoints Producción/Video** (3-4 días)

(ffmpeg, Whisper, generación video final)

---

### **FASE 6: Frontend - Pasos 5-8 y Tabs** (4-5 días)

(Paso 5: Producción, Tabs Gemini/Ollama/Groq)

---

### **FASE 7: Testing Completo** (3-4 días)

#### **Objetivos**:
- ✅ Tests unitarios backend (pytest)
- ✅ Tests integración API
- ✅ Tests E2E frontend (Playwright opcional)
- ✅ Validación manual completa

---

### **FASE 8: Deploy y Merge** (2-3 días)

#### **Objetivos**:
- ✅ Deploy rama `feature/fastapi-v2` en Railway (servicio separado)
- ✅ Testing en producción (URL de staging)
- ✅ Merge a `main` si todo funciona
- ✅ Reemplazar servicio Streamlit por FastAPI
- ✅ Monitoreo post-deploy

---

## 📊 Resumen de Tiempos

| Fase | Duración | Días Acumulados |
|------|----------|-----------------|
| FASE 0: Setup | 1 día | 1 |
| FASE 1: Backend sesiones | 3-4 días | 4-5 |
| FASE 2: Frontend Paso 0 | 3-4 días | 7-9 |
| FASE 3: Backend historia/estilo | 3-4 días | 10-13 |
| FASE 4: Frontend Pasos 1-4 | 5-6 días | 15-19 |
| FASE 5: Backend producción | 3-4 días | 18-23 |
| FASE 6: Frontend Pasos 5-8 | 4-5 días | 22-28 |
| FASE 7: Testing | 3-4 días | 25-32 |
| FASE 8: Deploy | 2-3 días | 27-35 |

**Total: 27-35 días (~5-7 semanas a tiempo completo)**

---

## 🚨 Reglas Críticas de Desarrollo

### **GIT - Reglas de oro**:

1. **NUNCA hacer cambios directos en `main`**
   ```bash
   # ❌ PROHIBIDO
   git checkout main
   # ... hacer cambios ...
   git commit -m "cambio en main"
   
   # ✅ CORRECTO
   git checkout feature/fastapi-v2
   # ... hacer cambios ...
   git commit -m "feat: descripción"
   ```

2. **Commits atómicos y descriptivos**
   ```bash
   # ❌ MAL
   git commit -m "cambios"
   git commit -m "fix"
   
   # ✅ BIEN
   git commit -m "feat(backend): endpoint POST /api/generar-historia"
   git commit -m "fix(frontend): slider no redondeaba correctamente"
   git commit -m "refactor(services): extraer lógica LLM a función separada"
   ```

3. **Push frecuente a rama remota**
   ```bash
   # Después de cada commit o conjunto de commits
   git push origin feature/fastapi-v2
   ```

4. **Merge solo cuando esté 100% probado**
   ```bash
   # Checklist antes de merge:
   # [ ] Todos los tests pasan
   # [ ] Probado localmente
   # [ ] Probado en Railway staging
   # [ ] Sin errores en consola
   # [ ] Documentación actualizada
   
   git checkout main
   git merge feature/fastapi-v2
   git push origin main
   ```

---

### **CÓDIGO - Reglas de estilo**:

1. **Separación estricta frontend/backend**
   ```python
   # ❌ PROHIBIDO en backend
   import streamlit as st
   
   # ✅ CORRECTO
   from fastapi import FastAPI
   ```

2. **Sin lógica de negocio en frontend**
   ```javascript
   // ❌ MAL - cálculo complejo en frontend
   function calcularPartes(duracion) {
       // ... lógica compleja ...
   }
   
   // ✅ BIEN - llamar a backend
   async function calcularPartes(duracion) {
       const response = await fetch('/api/calcular-partes', {
           method: 'POST',
           body: JSON.stringify({ duracion })
       });
       return response.json();
   }
   ```

3. **Validación en ambos lados**
   ```python
   # Backend SIEMPRE valida
   @app.post("/api/generar-historia")
   async def generar_historia(request: HistoriaRequest):
       if not request.idea_inicial:
           raise HTTPException(400, "idea_inicial requerida")
       # ...
   ```
   
   ```javascript
   // Frontend también valida (UX)
   if (!ideaInicial.trim()) {
       alert('La idea es requerida');
       return;
   }
   ```

4. **Manejo de errores siempre**
   ```javascript
   // ❌ MAL
   const data = await fetch('/api/endpoint');
   
   // ✅ BIEN
   try {
       const data = await fetch('/api/endpoint');
       // ...
   } catch (error) {
       console.error('Error:', error);
       alert('Ocurrió un error. Intenta de nuevo.');
   }
   ```

---

### **API - Reglas de diseño**:

1. **RESTful estándar**
   ```
   ✅ GET    /api/session/{id}        - Obtener recurso
   ✅ POST   /api/session/create      - Crear recurso
   ✅ PUT    /api/session/{id}        - Actualizar completo
   ✅ PATCH  /api/session/{id}        - Actualizar parcial
   ✅ DELETE /api/session/{id}        - Eliminar recurso
   
   ❌ POST   /api/get-session         - Usar GET
   ❌ GET    /api/session/delete/{id} - Usar DELETE
   ```

2. **Respuestas consistentes**
   ```python
   # ✅ CORRECTO
   return {
       "status": "ok",
       "data": {...},
       "metadata": {...}
   }
   
   # En caso de error
   raise HTTPException(
       status_code=400,
       detail="Descripción clara del error"
   )
   ```

3. **Versionado de API** (futuro)
   ```
   /api/v1/session/create
   /api/v2/session/create
   ```

---

### **TESTING - Reglas mínimas**:❌ Error de conexión
No se pudo conectar con el backend. Asegúrate de que FastAPI esté corriendo:

.\.venv\Scripts\uvicorn backend.main:app --reload --port 8000
Error: Cannot set properties of null (setting 'innerHTML')

1. **Test cada endpoint backend**
   ```python
   # tests/test_api/test_session.py
   def test_create_session_success():
       response = client.post("/api/session/create", json={
           "modo": "nueva_historia",
           "idioma": "es",
           "duracion_s": 72
       })
       assert response.status_code == 200
       assert "session_id" in response.json()
   ```

2. **Test funciones críticas**
   ```python
   # tests/test_services/test_pipeline_utils.py
   def test_sugerir_partes_paso_0():
       assert sugerir_partes_paso_0(40) == 1
       assert sugerir_partes_paso_0(72) == 1
       assert sugerir_partes_paso_0(84) == 2
       assert sugerir_partes_paso_0(120) == 2
   ```

3. **Probar localmente ANTES de push**
   ```bash
   # Backend
   pytest tests/

   # Frontend (manual)
   # 1. Abrir http://localhost:8000
   # 2. Recorrer todos los pasos
   # 3. Verificar consola sin errores
   ```

---

### **SEGURIDAD - Reglas obligatorias**:

1. **NO commitear secrets**
   ```bash
   # .gitignore DEBE incluir:
   .env
   *.key
   *.pem
   secrets.json
   ```

2. **Variables de entorno en Railway**
   ```bash
   # NO hardcodear en código
   # ❌ MAL
   GEMINI_KEY = "AIzaSy..."
   
   # ✅ BIEN
   GEMINI_KEY = os.getenv("GEMINI_API_KEY")
   ```

3. **CORS restringido en producción**
   ```python
   # Desarrollo
   allow_origins=["*"]
   
   # Producción
   allow_origins=["https://tu-dominio.com"]
   ```

---

### **DEPLOY - Reglas Railway**:

1. **Siempre probar en staging primero**
   ```bash
   # 1. Deploy rama feature/fastapi-v2 en servicio separado
   railway up --branch feature/fastapi-v2
   
   # 2. Probar en URL staging
   https://proyecto-tiktok-v2.up.railway.app
   
   # 3. Si funciona, merge a main
   git checkout main
   git merge feature/fastapi-v2
   git push origin main
   ```

2. **Healthcheck obligatorio**
   ```python
   @app.get("/health")
   async def health():
       return {"status": "ok", "version": "2.0.0"}
   ```

3. **Logs para debug**
   ```python
   import logging
   
   logging.info(f"Generando historia para session {session_id}")
   logging.error(f"Error en LLM: {error}")
   ```

---

## 📝 Checklist de Validación (antes de merge a main)

### **Funcionalidad**:
- [ ] Todos los pasos (0-8) funcionan completos
- [ ] Slider de duración 100% fluido (40-120 sin paradas)
- [ ] Sugerencia de partes correcta (1 o 2 según duración)
- [ ] Validación proactiva (Remake/Segunda requiere video)
- [ ] Generación de historia funciona (3 versiones)
- [ ] Generación de desglose funciona
- [ ] Generación de diálogos funciona
- [ ] Producción de video funciona (ffmpeg)
- [ ] Tabs Gemini/Groq funcionan
- [ ] Sesiones se guardan y cargan correctamente

### **Performance**:
- [ ] Slider responde <16ms (60fps)
- [ ] API responde <500ms (endpoints simples)
- [ ] Generación LLM <30s (depende de provider)
- [ ] Sin memory leaks (probar 10+ sesiones consecutivas)

### **UX**:
- [ ] Interfaz responsive (desktop + mobile)
- [ ] Loading states visibles (spinners, progress bars)
- [ ] Mensajes de error claros y útiles
- [ ] Navegación intuitiva entre pasos
- [ ] Sin flickering ni saltos visuales

### **Testing**:
- [ ] Tests backend pasan (`pytest`)
- [ ] Tests frontend manuales completos
- [ ] Probado en Chrome, Firefox, Safari
- [ ] Probado en mobile (responsive)

### **Código**:
- [ ] Sin `console.log` de debug
- [ ] Sin comentarios `TODO` pendientes críticos
- [ ] Código comentado en partes complejas
- [ ] Sin código duplicado (DRY)

### **Deploy**:
- [ ] Variables de entorno configuradas en Railway
- [ ] `.env.example` actualizado
- [ ] README.md actualizado con nuevas instrucciones
- [ ] Healthcheck retorna 200 OK
- [ ] Logs sin errores en Railway

---

## 🎯 Criterio de Éxito Global

**La migración es exitosa si**:

1. ✅ **Slider 100% fluido**: Puedes arrastrar de 40 a 120 sin paradas ni saltos
2. ✅ **Funcionalidad completa**: Todos los pasos (0-8) funcionan igual o mejor que Streamlit
3. ✅ **Performance superior**: App responde más rápido que versión Streamlit
4. ✅ **Deploy sin downtime**: Cambio de Streamlit → FastAPI sin interrupción de servicio
5. ✅ **Código mantenible**: Arquitectura clara, separación frontend/backend, bien documentado

---

## 📚 Documentación Adicional

### **Archivos a crear durante migración**:

1. `docs/API.md` - Documentación completa de endpoints
2. `docs/ARQUITECTURA.md` - Diagramas y explicación de arquitectura
3. `docs/FRONTEND.md` - Guía de componentes y estado
4. `docs/DEPLOY.md` - Instrucciones de deploy Railway
5. `README.md` - Actualizado con instrucciones FastAPI

---

## 🤝 Colaboración (si trabaja equipo)

### **Flujo de trabajo con múltiples desarrolladores**:

1. **Ramas por feature**:
   ```bash
   feature/fastapi-v2         (rama principal migración)
   ├── feature/backend-api    (desarrollador 1)
   ├── feature/frontend-ui    (desarrollador 2)
   └── feature/tests          (desarrollador 3)
   ```

2. **Pull Requests**:
   ```
   feature/backend-api → feature/fastapi-v2 (PR + review)
   feature/frontend-ui → feature/fastapi-v2 (PR + review)
   ```

3. **Merge solo con aprobación**:
   - Al menos 1 reviewer
   - Tests pasan
   - Sin conflictos

---

## 🔄 Rollback Plan (si algo falla)

### **Si la migración tiene problemas críticos**:

1. **Rollback inmediato a Streamlit**:
   ```bash
   git checkout main
   railway up --branch main
   ```

2. **Fix en rama separada**:
   ```bash
   git checkout feature/fastapi-v2
   # Arreglar problema
   git commit -m "fix: problema crítico X"
   git push origin feature/fastapi-v2
   ```

3. **Re-deploy cuando esté arreglado**:
   ```bash
   railway up --branch feature/fastapi-v2
   # Probar en staging
   # Si funciona → merge a main
   ```

---

## 📞 Soporte

**Durante la migración, mantener**:
- Versión Streamlit (main) funcionando en producción
- Versión FastAPI (feature/fastapi-v2) en staging
- Comunicación clara con usuarios sobre nueva versión

---

**Fecha de creación**: 2024-12-25  
**Versión del plan**: 1.0  
**Responsable**: [Tu nombre]  
**Tiempo estimado total**: 5-7 semanas  
**Prioridad**: Alta

---

**Próximo paso inmediato**: Ejecutar FASE 0 (Setup) siguiendo las instrucciones detalladas arriba.

¿Procedemos con FASE 0?
