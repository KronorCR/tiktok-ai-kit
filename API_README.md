# 🎬 TikTok AI Kit - API REST

API REST para generación automática de videos TikTok usando IA.

## 🚀 Quick Start

### Instalación

```bash
pip install -r requirements.txt
```

### Variables de Entorno

```bash
# .env
TURSO_DATABASE_URL=libsql://your-db.turso.io
TURSO_AUTH_TOKEN=your-token
GEMINI_API_KEY=your-gemini-key
SENTRY_DSN=your-sentry-dsn  # opcional
```

### Iniciar Servidor

```bash
# Desarrollo
python -m src.api.app

# Producción (Gunicorn)
gunicorn src.api.app:app --bind 0.0.0.0:8080 --workers 2
```

La API estará disponible en `http://localhost:8080/api`

## 📚 Documentación

**Swagger UI:** [http://localhost:8080/api/docs](http://localhost:8080/api/docs)

**OpenAPI Spec:** [http://localhost:8080/api/openapi.yaml](http://localhost:8080/api/openapi.yaml)

## 🔑 Autenticación

Todas las rutas (excepto `/health`) requieren API key en el header:

```bash
curl -H "X-API-Key: tiktok_your_key_here" \
  http://localhost:8080/api/videos
```

### Crear API Key (admin)

```python
import secrets
from src.db_cloud import get_conn

key = f"tiktok_{secrets.token_urlsafe(32)}"
scopes = ["videos:read", "videos:write"]

conn = get_conn()
conn.execute(
    "INSERT INTO api_keys (key, name, scopes, is_active) VALUES (?, ?, ?, 1)",
    (key, "Mi App", json.dumps(scopes))
)
conn.commit()
print(f"Nueva key: {key}")
```

### Scopes Disponibles

| Scope | Descripción |
|-------|-------------|
| `videos:read` | Listar y ver estado de videos |
| `videos:write` | Generar nuevos videos |
| `metrics:read` | Ver métricas del orquestador |
| `admin:keys` | Rotar API keys |
| `admin:*` | Acceso total (admin) |

## 📡 Endpoints

### Health

```bash
# Health check básico
GET /api/health

# Health detallado (admin)
GET /api/admin/health/detailed
```

### Videos

#### Generar Video

```bash
POST /api/videos/generate
Content-Type: application/json
X-API-Key: tiktok_xxx

{
  "mode": "nueva_historia",
  "prompt": "Receta rápida de pasta carbonara",
  "language": "es",
  "duration": 30,
  "aspect_ratio": "9:16"
}
```

**Response** (202 Accepted):
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Video en cola para generación",
  "created_at": "2026-12-18T05:00:00Z"
}
```

#### Ver Estado

```bash
GET /api/videos/{job_id}
X-API-Key: tiktok_xxx
```

**Response**:
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "mode": "nueva_historia",
  "language": "es",
  "result_path": "/videos/output_550e8400.mp4",
  "created_at": "2026-12-18T05:00:00Z",
  "updated_at": "2026-12-18T05:02:30Z",
  "completed_at": "2026-12-18T05:02:30Z"
}
```

**Estados posibles:**
- `pending` - En cola
- `processing` - Generando
- `completed` - Listo ✅
- `failed` - Error ❌

#### Descargar Video

```bash
GET /api/videos/{job_id}/result
X-API-Key: tiktok_xxx
```

Devuelve el archivo MP4 directamente.

#### Listar Videos

```bash
GET /api/videos?page=1&per_page=20&status=completed
X-API-Key: tiktok_xxx
```

**Response**:
```json
{
  "videos": [
    {
      "job_id": "550e8400-e29b-41d4-a716-446655440000",
      "status": "completed",
      "mode": "nueva_historia",
      "result_path": "/videos/output_550e8400.mp4",
      "created_at": "2026-12-18T05:00:00Z",
      "updated_at": "2026-12-18T05:02:30Z",
      "completed_at": "2026-12-18T05:02:30Z"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 50,
    "pages": 3,
    "has_next": true,
    "has_prev": false
  }
}
```

### Métricas

```bash
GET /api/metrics/overview?days=30
X-API-Key: tiktok_xxx
```

**Response**:
```json
{
  "period": {
    "days": 30,
    "from": "2026-11-18T00:00:00Z",
    "to": "2026-12-18T00:00:00Z"
  },
  "total_requests": 1234,
  "avg_latency_ms": 850.5,
  "success_rate": 0.98,
  "providers": [
    {
      "provider": "gemini",
      "total_requests": 500,
      "avg_latency_ms": 750.2,
      "success_rate": 0.99
    }
  ]
}
```

### API Keys

#### Rotar Key

```bash
POST /api/keys/rotate
X-API-Key: tiktok_xxx
```

**Response**:
```json
{
  "old_key": "tiktok_abc123...",
  "new_key": "tiktok_xyz789...",
  "message": "Key rotada exitosamente. Actualiza tu aplicación con la nueva key.",
  "rotated_at": "2026-12-18T05:00:00Z",
  "scopes": ["videos:read", "videos:write"]
}
```

La key vieja se desactiva inmediatamente.

#### Info de Key Actual

```bash
GET /api/keys/info
X-API-Key: tiktok_xxx
```

**Response**:
```json
{
  "id": 123,
  "name": "Mi App",
  "scopes": ["videos:read", "videos:write"],
  "rate_limits": {"videos:generate": 100},
  "created_at": "2026-01-01T00:00:00Z",
  "last_used_at": "2026-12-18T05:00:00Z",
  "requests_count": 1234,
  "is_active": true,
  "needs_rotation": false
}
```

### Admin

#### Limpiar Cache

```bash
POST /api/admin/cache/clear
X-API-Key: tiktok_admin_xxx

# O solo entradas expiradas
POST /api/admin/cache/cleanup
```

## 🛡️ Rate Limits

| Endpoint | Límite por IP | Límite por Key |
|----------|--------------|----------------|
| `/videos/generate` | - | 50 req/h |
| `/videos` (list) | - | 200 req/h |
| `/videos/{id}` | - | 200 req/h |
| `/metrics` | - | 200 req/h |
| `/keys/rotate` | - | 10 req/h |
| `/admin/*` | 300 req/h | 100 req/h |

**Headers de respuesta:**
```
X-RateLimit-Limit: 50
X-RateLimit-Remaining: 45
X-RateLimit-Reset: 1703001600
```

**Error 429:**
```json
{
  "error": "Too Many Requests",
  "message": "Rate limit: 50 req/h para 'videos:generate'",
  "retry_after": 3600,
  "status": 429
}
```

## ⚡ Caché

La API cachea métricas y listados para mejorar rendimiento.

**TTL por endpoint:**
- `/metrics/overview`: 5 minutos
- `/videos` (list): 1 minuto
- `/videos/{id}`: 30 segundos

**Invalidar cache:**
```bash
# Limpiar todo (admin)
POST /api/admin/cache/clear

# Solo expirados
POST /api/admin/cache/cleanup
```

## 🔍 Request ID

Cada request tiene un ID único para trazabilidad:

```bash
X-Request-ID: 550e8400-e29b-41d4-a716-446655440000
```

Aparece en:
- Headers de respuesta
- Logs del servidor
- Respuestas de error

## ❌ Manejo de Errores

Todas las respuestas de error siguen el mismo formato:

```json
{
  "error": "Error Type",
  "message": "Descripción legible",
  "status": 400,
  "request_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Códigos comunes:**

| Código | Significado |
|--------|-------------|
| 400 | Request inválido (datos incorrectos) |
| 401 | API key faltante o inválida |
| 403 | Scope insuficiente |
| 404 | Recurso no encontrado |
| 429 | Rate limit excedido |
| 500 | Error interno del servidor |

## 🧪 Testing

### Con cURL

```bash
# Health check
curl http://localhost:8080/api/health

# Generar video
curl -X POST http://localhost:8080/api/videos/generate \
  -H "Content-Type: application/json" \
  -H "X-API-Key: tiktok_your_key" \
  -d '{
    "mode": "nueva_historia",
    "prompt": "Receta de galletas",
    "language": "es"
  }'

# Ver estado
curl -H "X-API-Key: tiktok_your_key" \
  http://localhost:8080/api/videos/550e8400-e29b-41d4-a716-446655440000

# Descargar
curl -H "X-API-Key: tiktok_your_key" \
  http://localhost:8080/api/videos/550e8400-e29b-41d4-a716-446655440000/result \
  -o video.mp4
```

### Con Python

```python
import requests

API_URL = "http://localhost:8080/api"
API_KEY = "tiktok_your_key"

headers = {"X-API-Key": API_KEY}

# Generar video
response = requests.post(
    f"{API_URL}/videos/generate",
    json={
        "mode": "nueva_historia",
        "prompt": "Receta de brownies",
        "language": "es",
        "duration": 30
    },
    headers=headers
)
job = response.json()
print(f"Job ID: {job['job_id']}")

# Polling de estado
import time
while True:
    status = requests.get(
        f"{API_URL}/videos/{job['job_id']}",
        headers=headers
    ).json()
    
    print(f"Estado: {status['status']}")
    
    if status['status'] == 'completed':
        # Descargar
        video = requests.get(
            f"{API_URL}/videos/{job['job_id']}/result",
            headers=headers
        )
        with open("video.mp4", "wb") as f:
            f.write(video.content)
        break
    elif status['status'] == 'failed':
        print(f"Error: {status['error']}")
        break
    
    time.sleep(5)
```

### Con JavaScript (Node.js)

```javascript
const axios = require('axios');
const fs = require('fs');

const API_URL = 'http://localhost:8080/api';
const API_KEY = 'tiktok_your_key';

const headers = { 'X-API-Key': API_KEY };

// Generar video
const generateVideo = async () => {
  const response = await axios.post(
    `${API_URL}/videos/generate`,
    {
      mode: 'nueva_historia',
      prompt: 'Receta de pizza',
      language: 'es',
      duration: 30
    },
    { headers }
  );
  
  return response.data.job_id;
};

// Polling de estado
const waitForVideo = async (jobId) => {
  while (true) {
    const { data } = await axios.get(
      `${API_URL}/videos/${jobId}`,
      { headers }
    );
    
    console.log(`Estado: ${data.status}`);
    
    if (data.status === 'completed') {
      return true;
    } else if (data.status === 'failed') {
      throw new Error(data.error);
    }
    
    await new Promise(resolve => setTimeout(resolve, 5000));
  }
};

// Descargar video
const downloadVideo = async (jobId) => {
  const response = await axios.get(
    `${API_URL}/videos/${jobId}/result`,
    { headers, responseType: 'stream' }
  );
  
  const writer = fs.createWriteStream('video.mp4');
  response.data.pipe(writer);
  
  return new Promise((resolve, reject) => {
    writer.on('finish', resolve);
    writer.on('error', reject);
  });
};

// Uso
(async () => {
  const jobId = await generateVideo();
  await waitForVideo(jobId);
  await downloadVideo(jobId);
  console.log('Video descargado: video.mp4');
})();
```

## 🏗️ Arquitectura

```
src/api/
├── app.py                  # App Flask + config
├── openapi.yaml            # Spec OpenAPI 3.0
├── routes/
│   ├── health.py          # /health
│   ├── videos.py          # /videos/*
│   ├── metrics.py         # /metrics/*
│   ├── keys.py            # /keys/*
│   └── admin.py           # /admin/*
├── middleware/
│   ├── auth.py            # API key validation
│   ├── rate_limit.py      # Rate limiting
│   ├── request_id.py      # Request ID tracking
│   ├── scopes.py          # Scope validation
│   └── security.py        # XSS, injection protection
├── schemas/
│   ├── request.py         # Pydantic models (input)
│   └── response.py        # Pydantic models (output)
├── cache.py               # In-memory cache
└── monitoring/
    ├── logger.py          # Structured logging
    ├── alerts.py          # Email/Slack alerts
    └── sentry_init.py     # Sentry integration
```

## 🚦 Deploy en Producción

### Railway

```bash
# railway.toml
[build]
builder = "nixpacks"

[deploy]
startCommand = "gunicorn src.api.app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120"
healthcheckPath = "/api/health"
healthcheckTimeout = 60
restartPolicyType = "on_failure"
```

### Docker

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
EXPOSE 8080

CMD ["gunicorn", "src.api.app:app", \
     "--bind", "0.0.0.0:8080", \
     "--workers", "2", \
     "--timeout", "120"]
```

```bash
docker build -t tiktok-api .
docker run -p 8080:8080 --env-file .env tiktok-api
```

### Variables de Entorno (Producción)

```bash
# Base de datos
TURSO_DATABASE_URL=libsql://your-db.turso.io
TURSO_AUTH_TOKEN=your-token

# IA
GEMINI_API_KEY=your-gemini-key

# Monitoreo (opcional)
SENTRY_DSN=your-sentry-dsn

# Email (opcional, para alertas)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
ALERT_EMAIL=admin@example.com

# Seguridad
ALLOWED_ORIGINS=https://your-app.com,https://app2.com
```

## 🔒 Seguridad

**Headers de seguridad:**
- `X-Frame-Options: DENY`
- `X-Content-Type-Options: nosniff`
- `X-XSS-Protection: 1; mode=block`

**Protecciones activas:**
- ✅ XSS (sanitización de inputs)
- ✅ SQL Injection (prepared statements)
- ✅ CSRF (stateless API)
- ✅ Rate limiting
- ✅ API key rotation
- ✅ Request ID tracking
- ✅ Error masking (no stack traces en prod)

**Best Practices:**
1. Rotar API keys cada 90 días
2. Usar HTTPS en producción
3. Configurar CORS restrictivo
4. Monitorear rate limits
5. Revisar logs de Sentry

## 📊 Métricas y Monitoreo

### Logs

Todos los requests se loguean con:
```json
{
  "timestamp": "2026-12-18T05:00:00Z",
  "request_id": "550e8400...",
  "method": "POST",
  "path": "/api/videos/generate",
  "api_key_id": 123,
  "status": 202,
  "latency_ms": 125.5,
  "user_agent": "curl/7.88.1"
}
```

### Sentry

Errores 500 se reportan automáticamente a Sentry con:
- Stack trace completo
- Request headers (sin API keys)
- User context (API key ID)
- Breadcrumbs de caché y DB

### Health Checks

```bash
# Básico (200 si está vivo)
GET /api/health

# Detallado (admin)
GET /api/admin/health/detailed
```

## 🤝 Soporte

**Issues:** [https://github.com/tu-usuario/ProyectoTikTok/issues](https://github.com/tu-usuario/ProyectoTikTok/issues)

**Email:** support@example.com

## 📄 Licencia

MIT License - ver `LICENSE` para detalles.

---

**Versión:** 1.0.0  
**Última actualización:** 2026-12-18
