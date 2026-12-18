# API REST - TikTok AI Kit

API REST para generar videos y consultar métricas desde aplicaciones externas.

## 🌐 Producción

**Base URL:** `https://comfortable-nurturing-production-0bcee443.up.railway.app`

**Endpoints públicos:**
- `GET /api/health` - Ping
- `GET /api/status` - Estado del sistema (CPU, RAM, providers)

**Endpoints protegidos** (requieren `Authorization: Bearer <api_key>`):
- `POST /api/videos/generate` - Generar video
- `GET /api/videos/{job_id}` - Estado del trabajo
- `GET /api/videos/{job_id}/result` - Descargar video
- `GET /api/metrics/overview?days=7` - Métricas generales
- `GET /api/metrics/providers?days=30` - Métricas por provider
- `GET /api/metrics/steps?days=30` - Métricas por paso

## 🚀 Desarrollo Local

### Instalación

```bash
# Instalar dependencias
pip install -r requirements.txt

# Inicializar schema de BD
python src/init_api_schema.py

# Generar API key
python scripts/generate_api_key.py "Test Local"
```

### Ejecutar API

```bash
# Desarrollo (Windows)
python run_api.py

# Producción (Linux/Railway)
gunicorn -b 0.0.0.0:$PORT --workers 2 --timeout 300 src.api.app:app
```

API local: `http://localhost:5000`

---

## 🔑 Autenticación

Todas las peticiones (excepto `/health` y `/status`) requieren API key.

**Header**:
```
Authorization: Bearer tiktok_XXXXXXXXXXXX
```

**Generar key**:
```bash
python scripts/generate_api_key.py "Nombre de tu app"
```

---

## 📡 Endpoints

### Health Check

#### `GET /api/health`

Health check básico.

**Response** `200`:
```json
{
  "status": "ok",
  "timestamp": "2024-12-18T01:00:00Z",
  "version": "1.0.0"
}
```

---

#### `GET /api/status`

Estado detallado del sistema.

**Response** `200`:
```json
{
  "status": "ok",
  "timestamp": "2024-12-18T01:00:00Z",
  "version": "1.0.0",
  "system": {
    "cpu_percent": 15.2,
    "memory": {
      "total_gb": 16.0,
      "available_gb": 8.5,
      "percent": 46.9
    },
    "disk": {
      "total_gb": 500.0,
      "free_gb": 250.0,
      "percent": 50.0
    }
  },
  "services": {
    "database": "turso",
    "llm_providers": {
      "gemini": true,
      "deepseek": true,
      "cohere": true
    },
    "providers_count": 3
  }
}
```

---

### Generación de Videos

#### `POST /api/videos/generate`

Genera un video completo. Requiere autenticación.

**Headers**:
```
Authorization: Bearer tiktok_XXXXXXXXXXXX
Content-Type: application/json
```

**Request body**:
```json
{
  "mode": "nueva_historia",
  "prompt": "Una historia sobre un robot que aprende a cocinar",
  "language": "es",
  "max_duration": 60
}
```

**Response** `202 Accepted`:
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Video en cola para generación",
  "created_at": "2024-12-18T01:00:00Z"
}
```

**Errores**:
- `400`: Datos inválidos
- `401`: API key faltante o inválida
- `403`: API key desactivada

---

#### `GET /api/videos/{job_id}`

Consultar estado de un trabajo.

**Headers**:
```
Authorization: Bearer tiktok_XXXXXXXXXXXX
```

**Response** `200`:
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "mode": "nueva_historia",
  "language": "es",
  "result_path": "/app/data/videos/output_123.mp4",
  "error": null,
  "created_at": "2024-12-18T01:00:00Z",
  "updated_at": "2024-12-18T01:02:30Z",
  "completed_at": "2024-12-18T01:02:30Z"
}
```

**Estados posibles**:
- `pending`: En cola
- `processing`: Generando
- `completed`: Listo
- `failed`: Error

---

#### `GET /api/videos/{job_id}/result`

Descargar video generado.

**Headers**:
```
Authorization: Bearer tiktok_XXXXXXXXXXXX
```

**Response** `200`:
- Archivo MP4 (video completo)

**Errores**:
- `400`: Video aún no está listo
- `404`: Job no encontrado o video no existe

---

### Métricas (Read-Only)

#### `GET /api/metrics/overview`

KPIs generales del orquestador LLM.

**Headers**:
```
Authorization: Bearer tiktok_XXXXXXXXXXXX
```

**Query params**:
- `days=7` (opcional): Últimos N días

**Response** `200`:
```json
{
  "period": {
    "start": "2024-12-11T00:00:00Z",
    "end": "2024-12-18T00:00:00Z",
    "days": 7
  },
  "summary": {
    "total_llamadas": 150,
    "llamadas_exitosas": 143,
    "llamadas_error": 7,
    "tokens_totales": 25000,
    "tokens_entrada": 10000,
    "tokens_salida": 15000,
    "latencia_promedio_ms": 2500,
    "tasa_exito": 95.33
  },
  "by_provider": {...},
  "by_step": {...}
}
```

---

#### `GET /api/metrics/providers`

Métricas agrupadas por proveedor LLM.

**Response** `200`:
```json
{
  "period": {...},
  "providers": [
    {
      "provider": "gemini",
      "llamadas": 50,
      "llamadas_exitosas": 50,
      "llamadas_error": 0,
      "tokens": 10000,
      "latencia_promedio_ms": 2100,
      "tasa_exito": 100.0
    },
    {
      "provider": "deepseek",
      "llamadas": 60,
      "tokens": 8000,
      "latencia_promedio_ms": 2800,
      "tasa_exito": 93.33
    }
  ]
}
```

---

#### `GET /api/metrics/steps`

Métricas agrupadas por paso LLM.

**Response** `200`:
```json
{
  "period": {...},
  "steps": [
    {
      "step": "historia",
      "llamadas": 20,
      "provider_principal": "gemini",
      "latencia_promedio_ms": 2300,
      "tasa_exito": 100.0,
      "providers": {
        "gemini": {"total_llamadas": 15, ...},
        "cohere": {"total_llamadas": 5, ...}
      }
    }
  ]
}
```

---

## 📋 Variables de Entorno

```bash
# API
API_PORT=5000              # Puerto de la API
FLASK_ENV=development      # development|production

# Base de datos (igual que app principal)
TURSO_DATABASE_URL=libsql://...
TURSO_AUTH_TOKEN=...

# LLM Providers (igual que app principal)
GEMINI_API_KEY=...
DEEPSEEK_API_KEY=...
COHERE_API_KEY=...
```

---

## 🧪 Testing

```bash
# Todos los tests de API
pytest tests/test_api_*.py -v

# Solo health check
pytest tests/test_api_health.py -v
```

---

## 🚢 Deploy en Railway

**Opción 1: Mismo servicio (Streamlit + API)**

`Procfile`:
```
web: streamlit run src/app_v2.py --server.port $PORT & gunicorn -b 0.0.0.0:5000 run_api:app
```

**Opción 2: Dos servicios separados**

Servicio 1 (Streamlit):
- Start Command: `streamlit run src/app_v2.py --server.port $PORT`

Servicio 2 (API):
- Start Command: `gunicorn -w 4 -b 0.0.0.0:$PORT run_api:app`

---

## ✅ Estado Actual (MVP Completado)

**Endpoints implementados**:
- ✅ `GET /api/health` - Health check
- ✅ `GET /api/status` - Estado del sistema
- ✅ `POST /api/videos/generate` - Generar video (sync)
- ✅ `GET /api/videos/{id}` - Estado de job
- ✅ `GET /api/videos/{id}/result` - Descargar video
- ✅ `GET /api/metrics/overview` - KPIs generales
- ✅ `GET /api/metrics/providers` - Por proveedor
- ✅ `GET /api/metrics/steps` - Por paso LLM

**Características**:
- ✅ Autenticación con API keys
- ✅ CORS configurado
- ✅ Validación con Pydantic
- ✅ Error handling estandarizado

---

## 🔄 Próximas Mejoras (Futuro)

### Rate Limiting
```python
from flask_limiter import Limiter

limiter = Limiter(app, key_func=get_remote_address)

@limiter.limit("10/minute")
def mi_endpoint():
    pass
```

### Cola Async con Celery
```python
@celery.task
def generate_video_task(job_id, request_data):
    # Procesamiento en background
    pass
```

### Webhooks
```
POST /api/webhooks/register
DELETE /api/webhooks/{id}

# Notificación cuando job completa:
POST https://tu-webhook-url.com/callback
{
  "job_id": "...",
  "status": "completed",
  "result_url": "https://..."
}
```

### Streaming de Logs
```
GET /api/videos/{id}/logs
# Server-Sent Events (SSE)
```

---

## 📚 Ejemplos

### cURL

```bash
# Health check
curl http://localhost:5000/api/health

# Status del sistema
curl http://localhost:5000/api/status
```

### Python

```python
import requests

# Health check
response = requests.get("http://localhost:5000/api/health")
print(response.json())

# Con autenticación (próximo)
headers = {"Authorization": "Bearer tiktok_XXXXXXXXXXXX"}
response = requests.post(
    "http://localhost:5000/api/videos/generate",
    headers=headers,
    json={"mode": "nueva_historia", "prompt": "Una historia sobre..."}
)
print(response.json())
```

### JavaScript

```javascript
// Health check
fetch('http://localhost:5000/api/health')
  .then(res => res.json())
  .then(data => console.log(data));

// Con autenticación (próximo)
fetch('http://localhost:5000/api/videos/generate', {
  method: 'POST',
  headers: {
    'Authorization': 'Bearer tiktok_XXXXXXXXXXXX',
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    mode: 'nueva_historia',
    prompt: 'Una historia sobre...'
  })
})
  .then(res => res.json())
  .then(data => console.log(data));
```

---

## 🐛 Troubleshooting

**Error: "No module named 'flask'"**
```bash
pip install flask flask-cors gunicorn
```

**Error: "Table api_keys does not exist"**
```bash
python src/init_api_schema.py
```

**API no responde**
- Verificar que puerto 5000 esté libre
- Verificar logs: `python run_api.py`

---

## 📞 Soporte

Ver [docs/INTEGRATION.md](INTEGRATION.md) para casos de uso y ejemplos completos.
