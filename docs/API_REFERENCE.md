# API Reference - TikTok AI Kit

## Base URL

**Producción:** `https://comfortable-nurturing-production-0bcee443.up.railway.app`  
**Local:** `http://localhost:8000`

---

## Autenticación

Todos los endpoints (excepto `/health` y `/status`) requieren API key en el header:

```http
X-API-Key: tu_api_key_aqui
```

### Rate Limits

- **Sin autenticación:** 300 requests/hora por IP
- **Con API key:** 50-200 requests/hora según endpoint

Headers de respuesta:
```http
X-RateLimit-Limit: 50
X-RateLimit-Remaining: 49
X-RateLimit-Reset: 1703001234
```

Si excedes el límite: `429 Too Many Requests` con header `Retry-After`.

---

## Endpoints

### Health Check

#### `GET /api/health`

Verifica que el API está operativo.

**Respuesta 200:**
```json
{
  "status": "healthy",
  "timestamp": "2026-12-17T22:00:00Z"
}
```

**Rate limit:** 300 req/hora por IP

---

### Status del Sistema

#### `GET /api/status`

Estado de servicios y configuración.

**Respuesta 200:**
```json
{
  "api": "operational",
  "database": "connected",
  "storage": "ready",
  "llm_providers": {
    "openai": "configured",
    "anthropic": "configured",
    "gemini": "not_configured"
  },
  "timestamp": "2026-12-17T22:00:00Z"
}
```

**Rate limit:** 300 req/hora por IP

---

### Generar Video

#### `POST /api/videos/generate`

Genera historia, imágenes, audio y compila video TikTok.

**Headers:**
```http
X-API-Key: tu_api_key
Content-Type: application/json
```

**Body:**
```json
{
  "topic": "El descubrimiento de América",
  "duration": 30,
  "style": "educativo",
  "language": "es",
  "voice_id": "es-MX-DaliaNeural",
  "video_format": "vertical"
}
```

**Parámetros:**

| Campo | Tipo | Requerido | Default | Descripción |
|-------|------|-----------|---------|-------------|
| `topic` | string | Sí | - | Tema del video |
| `duration` | int | No | 30 | Duración en segundos (15-60) |
| `style` | string | No | "educativo" | Estilo: `educativo`, `entretenimiento`, `documental` |
| `language` | string | No | "es" | Idioma: `es`, `en`, `pt` |
| `voice_id` | string | No | "es-MX-DaliaNeural" | ID de voz Azure TTS |
| `video_format` | string | No | "vertical" | Formato: `vertical` (9:16), `horizontal` (16:9) |

**Respuesta 201:**
```json
{
  "video_id": "abc123xyz",
  "status": "completed",
  "url": "https://r2.tiktok-ai.dev/videos/abc123xyz.mp4",
  "metadata": {
    "duration": 30,
    "scenes_count": 5,
    "file_size_mb": 8.5
  },
  "created_at": "2026-12-17T22:00:00Z"
}
```

**Respuesta 202 (en proceso):**
```json
{
  "video_id": "abc123xyz",
  "status": "processing",
  "message": "Video en cola. Consulta /api/videos/{id} en 60s"
}
```

**Errores:**
- `400`: Parámetros inválidos
- `422`: Validación falló (ver detalles en response)
- `429`: Rate limit excedido
- `500`: Error interno

**Rate limit:** 50 req/hora por API key

**Cache:** Si el mismo `topic` + `style` + `language` fue generado en las últimas 24h, retorna el video cacheado.

---

### Obtener Video

#### `GET /api/videos/{video_id}`

Consulta estado y URL de un video.

**Headers:**
```http
X-API-Key: tu_api_key
```

**Respuesta 200:**
```json
{
  "video_id": "abc123xyz",
  "status": "completed",
  "url": "https://r2.tiktok-ai.dev/videos/abc123xyz.mp4",
  "metadata": {
    "duration": 30,
    "scenes_count": 5,
    "file_size_mb": 8.5,
    "transcript": "Texto completo del narrador..."
  },
  "created_at": "2026-12-17T22:00:00Z"
}
```

**Estados posibles:**
- `queued`: En cola
- `processing`: Generando
- `completed`: Listo
- `failed`: Error (ver `error_message`)

**Errores:**
- `404`: Video no encontrado
- `429`: Rate limit excedido

**Rate limit:** 200 req/hora por API key

---

### Listar Videos

#### `GET /api/videos`

Lista videos generados por tu API key con **paginación**.

**Headers:**
```http
X-API-Key: tu_api_key
```

**Query params:**

| Param | Tipo | Default | Descripción |
|-------|------|---------|-------------|
| `page` | int | 1 | Número de página (min 1) |
| `per_page` | int | 20 | Videos por página (min 1, max 100) |
| `status` | string | - | Filtrar por estado: `pending`, `processing`, `completed`, `failed` |

**Respuesta 200:**
```json
{
  "videos": [
    {
      "job_id": "abc123xyz",
      "status": "completed",
      "mode": "nueva_historia",
      "result_path": "https://r2.tiktok-ai.dev/videos/abc123xyz.mp4",
      "created_at": "2026-12-17T22:00:00Z",
      "updated_at": "2026-12-17T22:03:30Z",
      "completed_at": "2026-12-17T22:03:30Z"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 150,
    "pages": 8,
    "has_next": true,
    "has_prev": false
  }
}
```

**Notas:**
- **Performance:** Usa índice `idx_videos_created_at` para ordenar eficientemente
- **Paginación:** LIMIT/OFFSET sobre índice ordenado
- **Filtro:** `status=completed` usa índice `idx_videos_status`

**Ejemplos:**

```bash
# Primera página (20 videos más recientes)
curl http://localhost:5000/api/videos?page=1&per_page=20 \
  -H "X-API-Key: tu_key"

# Página 5 con 50 videos por página
curl http://localhost:5000/api/videos?page=5&per_page=50 \
  -H "X-API-Key: tu_key"

# Solo videos completados
curl "http://localhost:5000/api/videos?status=completed" \
  -H "X-API-Key: tu_key"
```

**Rate limit:** 200 req/hora por API key

---

### Métricas de Uso

#### `GET /api/metrics/overview`

Resumen de uso de tu API key.

**Headers:**
```http
X-API-Key: tu_api_key
```

**Respuesta 200:**
```json
{
  "period": "last_30_days",
  "usage": {
    "videos_generated": 128,
    "total_duration_seconds": 3840,
    "api_requests": 1245
  },
  "costs": {
    "llm_tokens": 450000,
    "image_generations": 640,
    "audio_seconds": 3840,
    "estimated_usd": 15.75
  },
  "rate_limits": {
    "current_hour_requests": 12,
    "limit": 50,
    "resets_at": "2026-12-17T23:00:00Z"
  }
}
```

**Cache:** 5 minutos

**Rate limit:** 200 req/hora por API key

---

### Métricas por Provider

#### `GET /api/metrics/providers`

Desglose de uso por proveedor LLM/TTS.

**Headers:**
```http
X-API-Key: tu_api_key
```

**Respuesta 200:**
```json
{
  "llm": {
    "openai": {
      "requests": 85,
      "tokens": 320000,
      "cost_usd": 6.40
    },
    "anthropic": {
      "requests": 43,
      "tokens": 130000,
      "cost_usd": 3.25
    }
  },
  "tts": {
    "azure": {
      "requests": 128,
      "seconds": 3840,
      "cost_usd": 1.92
    }
  },
  "image": {
    "openai_dalle": {
      "requests": 640,
      "cost_usd": 4.18
    }
  }
}
```

**Cache:** 5 minutos

**Rate limit:** 200 req/hora por API key

---

## Monitoreo (Admin)

Endpoints solo para administradores del sistema.

### Dashboard de Salud

#### `GET /api/admin/health/dashboard`

Vista completa del estado del sistema.

**Headers:**
```http
X-Admin-Key: admin_key_secreta
```

**Respuesta 200:**
```json
{
  "system": {
    "uptime_seconds": 86400,
    "cpu_percent": 23.5,
    "memory_percent": 45.2,
    "disk_percent": 67.8
  },
  "database": {
    "status": "connected",
    "active_connections": 12,
    "query_avg_ms": 15.3
  },
  "storage": {
    "r2_status": "operational",
    "total_files": 3842,
    "total_size_gb": 125.6
  },
  "rate_limits": {
    "active_ips": 45,
    "blocked_last_hour": 3
  },
  "cache": {
    "hit_rate": 0.78,
    "entries": 234
  }
}
```

---

### Logs del Sistema

#### `GET /api/admin/logs`

Logs de errores y eventos.

**Headers:**
```http
X-Admin-Key: admin_key_secreta
```

**Query params:**

| Param | Tipo | Default | Descripción |
|-------|------|---------|-------------|
| `level` | string | - | Filtrar por nivel: `ERROR`, `WARNING`, `INFO` |
| `limit` | int | 100 | Máximo de logs (max 1000) |
| `since` | string | - | ISO timestamp (ej: `2026-12-17T20:00:00Z`) |

**Respuesta 200:**
```json
{
  "logs": [
    {
      "timestamp": "2026-12-17T22:15:30Z",
      "level": "ERROR",
      "message": "Failed to generate image for scene 3",
      "context": {
        "video_id": "abc123xyz",
        "provider": "openai_dalle",
        "error": "Rate limit exceeded"
      }
    }
  ],
  "count": 1
}
```

---

## Webhooks

Próximamente: notificaciones cuando un video termine de procesarse.

---

## Códigos de Error

| Código | Significado |
|--------|-------------|
| 400 | Bad Request - Parámetros inválidos |
| 401 | Unauthorized - API key faltante o inválida |
| 403 | Forbidden - Permisos insuficientes |
| 404 | Not Found - Recurso no existe |
| 422 | Unprocessable Entity - Validación falló |
| 429 | Too Many Requests - Rate limit excedido |
| 500 | Internal Server Error - Error del servidor |
| 503 | Service Unavailable - Servicio temporalmente fuera |

---

## SDKs y Colecciones

- **Postman Collection:** [Import JSON](./postman_collection.json)
- **OpenAPI Spec:** [Ver YAML](./openapi.yaml)
- **Python SDK:** Próximamente
- **JavaScript SDK:** Próximamente

---

## Límites y Cuotas

| Recurso | Límite |
|---------|--------|
| Duración máxima video | 60 segundos |
| Scenes por video | 10 máximo |
| Requests por hora (con API key) | 50-200 según endpoint |
| Requests por hora (sin API key) | 300 en `/health` y `/status` |
| Tamaño máximo payload | 1 MB |
| Retención videos | 30 días |

---

## Soporte

**Documentación:** [docs.tiktok-ai.dev](https://docs.tiktok-ai.dev)  
**GitHub Issues:** [github.com/sarab97/ProyectoTikTok/issues](https://github.com/sarab97/ProyectoTikTok/issues)  
**Email:** soporte@tiktok-ai.dev
