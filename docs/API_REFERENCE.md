# API Reference - TikTok AI Kit

Base URL (producción): `https://comfortable-nurturing-production-0bcee443.up.railway.app`

## Autenticación

Todos los endpoints protegidos requieren:
```
Authorization: Bearer <api_key>
```

Genera tu API key con:
```bash
python scripts/generate_api_key.py "Mi App"
```

---

## Endpoints Públicos

### GET /api/health

Health check básico.

**Response 200:**
```json
{
  "status": "ok",
  "timestamp": "2024-12-18T03:00:00Z",
  "version": "1.0.0"
}
```

**Rate Limit:** 300 requests/hora por IP

---

### GET /api/status

Estado detallado del sistema.

**Response 200:**
```json
{
  "status": "ok",
  "system": {
    "cpu_percent": 15.2,
    "memory": {
      "total_gb": 16,
      "available_gb": 8.5,
      "percent": 47
    },
    "disk": {
      "total_gb": 500,
      "free_gb": 350,
      "percent": 30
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
  },
  "timestamp": "2024-12-18T03:00:00Z"
}
```

**Rate Limit:** 300 requests/hora por IP

---

## Endpoints Protegidos

### POST /api/videos/generate

Genera un video completo.

**Headers:**
```
Authorization: Bearer <api_key>
Content-Type: application/json
```

**Request Body:**
```json
{
  "mode": "nueva_historia",
  "prompt": "Una historia sobre un gato que descubre que puede volar",
  "language": "es"
}
```

**Parámetros:**
- `mode` (string, requerido): `nueva_historia` | `remake` | `segunda_parte`
- `prompt` (string, requerido para nueva_historia): Descripción del video
- `language` (string, opcional): `es` | `en`. Default: `es`
- `video_path` (string, requerido para remake/segunda_parte): Path del video base

**Response 201:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "created_at": "2024-12-18T03:00:00Z",
  "cached": false,
  "message": "Video en cola de generación"
}
```

**Response 200 (cached):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "created_at": "2024-12-17T10:00:00Z",
  "cached": true,
  "message": "Video ya generado previamente"
}
```

**Errores:**
- `400` - Datos inválidos o input malicioso
- `401` - API key inválida o missing
- `429` - Rate limit excedido (50 videos/hora)
- `500` - Error interno

**Rate Limit:** 50 requests/hora por API key

**Cache:** 24 horas (mismo prompt retorna mismo video)

---

### GET /api/videos/{job_id}

Consulta el estado de un job.

**Response 200:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "created_at": "2024-12-18T03:00:00Z",
  "completed_at": "2024-12-18T03:05:00Z",
  "result_url": "/api/videos/550e8400-e29b-41d4-a716-446655440000/result"
}
```

**Estados posibles:**
- `pending` - En cola
- `processing` - Generando
- `completed` - Listo para descargar
- `failed` - Error en generación

---

### GET /api/metrics/overview

KPIs generales del orquestador LLM.

**Query Params:**
- `days` (int, opcional): Últimos N días. Default: 7

**Response 200:**
```json
{
  "period": {
    "start": "2024-12-11T00:00:00Z",
    "end": "2024-12-18T00:00:00Z",
    "days": 7
  },
  "summary": {
    "total_llamadas": 1234,
    "tokens_totales": 450000,
    "latencia_promedio_ms": 2500,
    "tasa_exito": 98.5
  },
  "by_provider": {
    "gemini": {"llamadas": 800, "exitos": 790},
    "deepseek": {"llamadas": 300, "exitos": 298},
    "cohere": {"llamadas": 134, "exitos": 132}
  }
}
```

**Rate Limit:** 200 requests/hora por API key

**Cache:** 5 minutos

---

## Endpoints Admin

Requieren API key con permisos admin.

### GET /api/admin/health/detailed

Diagnóstico completo del sistema.

**Response 200:**
```json
{
  "status": "ok",
  "system": { ... },
  "cache": {
    "total_entries": 42,
    "expired_entries": 3,
    "memory_estimate_kb": 850.5
  },
  "rate_limits": {
    "active_limiters": 15,
    "total_entries": 128
  },
  "python_processes": [...]
}
```

---

### POST /api/admin/cache/clear

Limpia todo el cache.

**Response 200:**
```json
{
  "status": "ok",
  "entries_cleared": 42,
  "timestamp": "2024-12-18T03:00:00Z"
}
```

---

### POST /api/admin/cache/cleanup

Elimina solo entradas expiradas.

**Response 200:**
```json
{
  "status": "ok",
  "expired_entries_removed": 5,
  "timestamp": "2024-12-18T03:00:00Z"
}
```

---

## Rate Limits

| Endpoint | Límite | Por |
|----------|--------|-----|
| `/api/health` | 300/hora | IP |
| `/api/status` | 300/hora | IP |
| `/api/videos/generate` | 50/hora | API key |
| `/api/metrics/*` | 200/hora | API key |
| `/api/admin/*` | 10-100/hora | API key |

**Headers de respuesta:**
- `X-RateLimit-Limit` - Límite total
- `X-RateLimit-Remaining` - Requests restantes
- `X-RateLimit-Reset` - Timestamp de reset (Unix)
- `Retry-After` - Segundos hasta poder reintentar (solo en 429)

---

## Errores

Formato estándar:
```json
{
  "error": "Bad Request",
  "message": "Descripción del error",
  "status": 400
}
```

**Códigos comunes:**
- `400` - Request inválido
- `401` - No autenticado
- `403` - API key desactivada
- `404` - Recurso no encontrado
- `429` - Rate limit excedido
- `500` - Error interno

---

## Ejemplos

### cURL

```bash
# Health check
curl https://comfortable-nurturing-production-0bcee443.up.railway.app/api/health

# Generar video
curl -X POST \
  https://comfortable-nurturing-production-0bcee443.up.railway.app/api/videos/generate \
  -H "Authorization: Bearer tiktok_YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "nueva_historia",
    "prompt": "Un perro astronauta",
    "language": "es"
  }'
```

### Python

```python
import requests

API_KEY = "tiktok_YOUR_API_KEY"
BASE_URL = "https://comfortable-nurturing-production-0bcee443.up.railway.app"

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

# Generar video
response = requests.post(
    f"{BASE_URL}/api/videos/generate",
    headers=headers,
    json={
        "mode": "nueva_historia",
        "prompt": "Una ballena en el espacio",
        "language": "es"
    }
)

job = response.json()
print(f"Job ID: {job['job_id']}")
```

### JavaScript

```javascript
const API_KEY = 'tiktok_YOUR_API_KEY';
const BASE_URL = 'https://comfortable-nurturing-production-0bcee443.up.railway.app';

// Generar video
fetch(`${BASE_URL}/api/videos/generate`, {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${API_KEY}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    mode: 'nueva_historia',
    prompt: 'Un robot que aprende a bailar',
    language: 'es'
  })
})
.then(res => res.json())
.then(job => console.log('Job ID:', job.job_id));
```
