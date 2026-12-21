# TikTok AI Kit

[![API Tests](https://github.com/KronorCR/tiktok-ai-kit/actions/workflows/api-tests.yml/badge.svg)](https://github.com/KronorCR/tiktok-ai-kit/actions)
[![Railway Status](https://img.shields.io/badge/railway-deployed-success)](https://tiktok-ai-kit-production.up.railway.app)

Genera guiones virales para TikTok con IA. Flujo completo de 8 pasos: idea → guion → desglose → personajes → escenarios → animación → título → publicación.

**Orquestador LLM multi-provider** con fallback automático (Gemini → Groq → OpenRouter → Cohere), rate limiting, validación y revisor independiente.

**🔔 Cambios recientes (v1.2.0)**:
- ✅ Autenticación activada en API REST (requiere API key)
- ✅ Sistema de imports centralizado (`shared_imports.py`)
- ⚠️ Métricas: Keys en español deprecated (usar formato inglés)
  - Ver [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) para migración

## ✨ Features

- 🎬 Generación completa de videos TikTok (historia → imágenes → audio → compilación)
- 🤖 Orquestador LLM con 3 providers gratuitos (Gemini, DeepSeek, Cohere)
- 📊 Dashboard interactivo con métricas en tiempo real
- 🔥 API REST con rate limiting (50-300 req/h) y cache en memoria
- 🔒 Autenticación con API keys + validación de input
- 📈 Monitoreo admin (health dashboard, logs estructurados)
- 🛡️ Security headers (CSP, X-Frame-Options, XSS protection)
- 🧪 Tests automáticos con GitHub Actions + coverage
- ☁️ Desplegado en Railway (Streamlit + Flask + Gunicorn)

📖 **Documentación**
- [🌐 API Docs interactiva (Swagger)](http://localhost:5000/api/docs) - Con tu API local corriendo
- [📦 Postman Collection](docs/postman_collection.json) - Importa y prueba todos los endpoints
- [📘 OpenAPI Spec](src/api/openapi.yaml) - Especificación completa en YAML
- [API Reference completa](docs/API_REFERENCE.md) - Todos los endpoints con ejemplos
- [Arquitectura del orquestador](docs/ORCHESTRATOR.md)
- [Guía completa del sistema](docs/ARCHITECTURE.md)
- [Configuración de providers](docs/PROVIDERS.md)

🌐 **Apps en producción**
- **Dashboard:** [tiktok-ai-kit-production.up.railway.app](https://tiktok-ai-kit-production.up.railway.app)
- **API REST:** [comfortable-nurturing-production-0bcee443.up.railway.app](https://comfortable-nurturing-production-0bcee443.up.railway.app)

---

## Requisitos

- Python 3.12
- [Ollama](https://ollama.com) con el modelo `qwen3:4b` instalado localmente
- FFmpeg en el PATH
- Cuentas en Gemini y Groq (gratuitas)
- *(Opcional)* Cuenta en [Turso](https://turso.tech) y [Cloudflare R2](https://cloudflare.com) para guardar todo en la nube

---

## Instalación

```bash
git clone <repo>
cd ProyectoTikTok
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

---

## Variables de entorno

Crea un archivo `.env` en la raíz del proyecto:

```env
# --- LLM (al menos 1 obligatoria, recomendado las 3) ---
GEMINI_API_KEY=AIza...           # ✅ Gratuita: https://aistudio.google.com/apikey
DEEPSEEK_API_KEY=sk-...          # ✅ Gratuita: https://platform.deepseek.com
COHERE_API_KEY=...               # ✅ Gratuita: https://dashboard.cohere.com/api-keys

# Orquestador con fallback optimizado por paso:
# - Historia: Gemini → Cohere → DeepSeek (creatividad → coherencia)
# - Desglose: DeepSeek → Gemini → Cohere (precisión, 500K TPM)
# - Personajes: Cohere → DeepSeek → Gemini (narrativa consistente)
# - Escenarios: Gemini → Cohere → DeepSeek (visual)
# - Títulos: Gemini → DeepSeek → Cohere (viral)
# 100% gratuito, 2.5M TPM combinados, 99.9% uptime

# --- Ollama (opcional, por defecto localhost) ---
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=qwen3:4b

# --- Turso: BD en la nube (opcional) ---
# Sin estas variables la app usa SQLite local (data/db/viral.db)
TURSO_DATABASE_URL=libsql://tu-bd.turso.io
TURSO_AUTH_TOKEN=eyJhbGci...

# --- Cloudflare R2: archivos en la nube (opcional) ---
# Sin estas variables los archivos se guardan en data/ local
R2_ENDPOINT=https://TU_ACCOUNT_ID.r2.cloudflarestorage.com
R2_ACCESS_KEY=...
R2_SECRET_KEY=...
R2_BUCKET=tiktok-files

# --- Monitoreo (Fase 10.2, opcional) ---
# Sentry para error tracking (5k errores/mes gratis)
SENTRY_DSN=https://[key]@[org].ingest.us.sentry.io/[project]
SENTRY_ENVIRONMENT=production
SENTRY_RELEASE=tiktok-ai-kit@1.1.0

# Alertas por email (Gmail, SendGrid, AWS SES)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=tu-email@gmail.com
SMTP_PASSWORD=tu-app-password
SMTP_FROM=alertas@tiktok-ai.dev
ALERT_RECIPIENTS=admin@example.com,ops@example.com
```

**Sin las variables de Turso y R2** la app funciona 100% en modo local.  
**Con ellas** los proyectos, sesiones e imágenes se guardan en la nube y puedes abrirlos desde cualquier PC.

---

## Arrancar la app

```bash
.venv\Scripts\streamlit run src\app_v2.py --server.port 8502
```

Abre `http://localhost:8502` en el navegador.

### Páginas Adicionales

La app incluye páginas múltiples en el menú lateral:

- **🏠 Generador de Videos** (página principal)
- **📊 Métricas** - Dashboard de métricas del orquestador LLM:
  - Overview: KPIs, actividad diaria, distribución por provider
  - Providers: Latencia, errores, métricas por proveedor
  - Pasos: Análisis por paso LLM
  - Tests A/B: Comparar configuraciones de cadenas
  - Sugerencias: Motor híbrido (5 reglas + análisis LLM)

Ver [docs/METRICS.md](docs/METRICS.md) para detalles del sistema de métricas.

### API REST

API REST para integración externa (bots, apps móviles, automatizaciones):

```bash
# Ejecutar API
python run_api.py
# API en http://localhost:5000
```

**Endpoints disponibles**:
- `GET /api/health` - Health check
- `POST /api/videos/generate` - Generar video
- `GET /api/metrics/overview` - KPIs generales

Ver [docs/API.md](docs/API.md) para documentación completa.

---

## Configurar Turso (BD en la nube)

1. Crea cuenta en [turso.tech](https://turso.tech)
2. **Databases → Create database** → nombre: `tiktok-viral`
3. Abre la BD → pestaña **Connect** → copia la URL (`libsql://...`)
4. **Generate token** → copia el token
5. Pega ambos en `.env` como `TURSO_DATABASE_URL` y `TURSO_AUTH_TOKEN`

---

## Configurar Cloudflare R2 (archivos en la nube)

1. Crea cuenta en [cloudflare.com](https://cloudflare.com)
2. **R2 Object Storage → Create bucket** → nombre: `tiktok-files`
3. **Manage R2 API Tokens → Create API token**
   - Permissions: **Object Read & Write**
   - Bucket: `tiktok-files`
4. Copia **Access Key ID**, **Secret Access Key** y el endpoint (`https://<account_id>.r2.cloudflarestorage.com`)
5. Pega los cuatro valores en `.env`

---

## Migrar archivos locales a R2

Si ya tienes sesiones e imágenes guardadas localmente y quieres subirlas a R2:

```bash
# Ver qué subiría (sin subir nada)
python scripts\migrar_a_r2.py --dry-run

# Migrar todo
python scripts\migrar_a_r2.py

# Migrar solo una carpeta
python scripts\migrar_a_r2.py --solo sessions
python scripts\migrar_a_r2.py --solo preprocessed
python scripts\migrar_a_r2.py --solo input_videos
```

El script salta los archivos que ya están en R2, así que es seguro correrlo varias veces.

---

## Despliegue en Streamlit Community Cloud

Puedes subir la app a [share.streamlit.io](https://share.streamlit.io) para abrirla desde cualquier navegador sin instalar nada. **Ollama no estará disponible** en la nube, pero Gemini y Groq cubren todos los pasos del pipeline.

### Pasos

1. Sube el código a un repositorio de GitHub (el `.env` y `secrets.toml` quedan fuera por `.gitignore`).

2. Ve a [share.streamlit.io](https://share.streamlit.io) → **New app** → elige tu repo.
   - **Main file path:** `src/app_v2.py`
   - **Python version:** 3.12
   - Streamlit usará `requirements_cloud.txt` si lo renombras a `requirements.txt`, o puedes indicarlo en la configuración avanzada.

3. En **Advanced settings → Secrets**, pega el contenido de `.streamlit/secrets.toml.example` con tus valores reales:

```toml
GROQ_API_KEY   = "gsk_..."
GEMINI_API_KEY = "AIza..."

TURSO_DATABASE_URL = "https://<tu-bd>.turso.io"
TURSO_AUTH_TOKEN   = "eyJhbGci..."

R2_ENDPOINT   = "https://<account_id>.r2.cloudflarestorage.com"
R2_ACCESS_KEY = "..."
R2_SECRET_KEY = "..."
R2_BUCKET     = "tiktok-files"
```

4. Clic en **Deploy**. Streamlit instala las dependencias de `requirements.txt` y el sistema `ffmpeg` (declarado en `packages.txt`).

### Qué funciona en la nube

| Componente | Cloud | Local |
|---|---|---|
| Gemini (guion, imágenes) | ✅ | ✅ |
| Groq (títulos, desglose) | ✅ | ✅ |
| Ollama (enriquecimiento) | ❌ se omite | ✅ |
| Turso (BD) | ✅ | ✅ |
| Cloudflare R2 (archivos) | ✅ | ✅ |
| Subir video por URL (yt-dlp) | ⚠️ descomenta en requirements_cloud.txt | ✅ |

---

## Tests

```bash
pytest tests/ -q
```

Los tests corren en modo local (SQLite + disco). No necesitan credenciales de Turso ni R2.

---

## Estructura del proyecto

```
src/
  app_v2.py          # Router principal (Streamlit)
  ui/                # Pasos de la UI (uno por paso)
  db.py              # Acceso a SQLite local
  db_cloud.py        # Capa Turso (HTTP) con fallback a SQLite
  storage.py         # Capa R2 (boto3) con fallback a disco local
  session_store.py   # Guardar/cargar proyectos
  pipeline_utils.py  # Orquestador del pipeline LLM
  historia.py        # Generación de guiones
  pasos_llm.py       # Pasos individuales del LLM
  constants.py       # Rutas y constantes compartidas
scripts/
  migrar_a_r2.py     # Migración de archivos locales a R2
data/
  sessions/          # Proyectos guardados (local)
  preprocessed/      # Frames e imágenes procesadas (local)
  input_videos/      # Videos de referencia (local)
  db/viral.db        # Base de datos SQLite (local)
```

---

## Modos de operación

| Variable | Ausente | Presente |
|---|---|---|
| `TURSO_*` | SQLite local (`data/db/viral.db`) | Turso en la nube |
| `R2_*` | Archivos en `data/` local | Cloudflare R2 |

Puedes combinar: por ejemplo Turso en la nube con archivos locales, o viceversa.
