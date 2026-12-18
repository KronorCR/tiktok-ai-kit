# 🚀 Quick Start - TikTok AI Kit API

Guía de 5 minutos para empezar a generar videos.

---

## 1. Instala y corre la API

```bash
# Instala dependencias
pip install -r requirements.txt

# Corre la API en local
python -m src.api.app
# API disponible en http://localhost:5000
```

---

## 2. Obtén tu API key

```bash
# Crea una key de administrador
python -m src.api.scripts.create_api_key --name "Mi App" --admin
# Guarda la key que te da (empieza con sk_...)
```

---

## 3. Genera tu primer video

### Con cURL:

```bash
curl -X POST http://localhost:5000/api/videos/generate \
  -H "X-API-Key: tu_key_aqui" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Receta de pasta carbonara en 30 segundos",
    "style": "cooking",
    "duration": 30,
    "voice": "female",
    "music": true
  }'
```

**Respuesta:**
```json
{
  "video_id": "abc123-def456",
  "status": "pending",
  "estimated_time": 120,
  "message": "Video en cola para generación"
}
```

### Con Python:

```python
import requests

API_URL = "http://localhost:5000/api"
API_KEY = "tu_key_aqui"

# Genera video
response = requests.post(
    f"{API_URL}/videos/generate",
    headers={"X-API-Key": API_KEY},
    json={
        "topic": "Receta de pasta carbonara",
        "style": "cooking",
        "duration": 30
    }
)

video_id = response.json()["video_id"]
print(f"Video ID: {video_id}")
```

---

## 4. Consulta el estado

```bash
curl http://localhost:5000/api/videos/abc123-def456 \
  -H "X-API-Key: tu_key_aqui"
```

**Respuesta (en progreso):**
```json
{
  "video_id": "abc123-def456",
  "status": "processing",
  "progress": 65,
  "url": null,
  "created_at": "2024-01-15T10:30:00Z"
}
```

**Respuesta (completado):**
```json
{
  "video_id": "abc123-def456",
  "status": "completed",
  "progress": 100,
  "url": "https://r2.cloudflarestorage.com/videos/abc123-def456.mp4",
  "created_at": "2024-01-15T10:30:00Z",
  "completed_at": "2024-01-15T10:32:15Z"
}
```

---

## 5. Explora la API

**Swagger UI (interactivo):**
- Abre http://localhost:5000/api/docs
- Prueba todos los endpoints desde el navegador
- Ve respuestas de ejemplo

**Postman:**
1. Importa `docs/postman_collection.json`
2. Configura tu API key en variables
3. Ejecuta requests desde Postman

---

## Endpoints principales

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/api/videos/generate` | POST | Genera nuevo video |
| `/api/videos/{id}` | GET | Estado de un video |
| `/api/videos` | GET | Lista videos (paginado) |
| `/api/metrics` | GET | Métricas de uso |
| `/api/keys/rotate` | POST | Rota tu API key |
| `/api/health` | GET | Health check |

---

## Rate Limits

- **Por IP:** 300 requests/hora (anónimo)
- **Por API key:** 50-200 req/h según scopes
- **Admin keys:** Sin límite

**Headers de respuesta:**
```
X-RateLimit-Limit: 200
X-RateLimit-Remaining: 195
X-RateLimit-Reset: 1705318800
```

---

## Scopes y permisos

Cada API key tiene scopes que definen qué puede hacer:

| Scope | Permisos |
|-------|----------|
| `videos:generate` | Generar nuevos videos |
| `videos:read` | Leer estado de videos |
| `metrics:read` | Ver métricas |
| `admin:*` | Acceso total (admin) |

**Ejemplo:**
```bash
# Key solo para leer métricas (sin generar videos)
python -m src.api.scripts.create_api_key \
  --name "Dashboard público" \
  --scopes "metrics:read,videos:read"
```

---

## Errores comunes

### 401 Unauthorized
```json
{
  "error": "Unauthorized",
  "message": "API key inválida",
  "status": 401
}
```
**Solución:** Verifica que el header `X-API-Key` esté correcto.

### 403 Forbidden
```json
{
  "error": "Forbidden",
  "message": "Scope 'videos:generate' requerido",
  "status": 403
}
```
**Solución:** Tu key no tiene ese scope. Crea una key con más permisos.

### 429 Too Many Requests
```json
{
  "error": "Too Many Requests",
  "message": "Rate limit: 200 req/h para tu API key",
  "status": 429
}
```
**Solución:** Espera 1 hora o usa otra key.

---

## Próximos pasos

- 📘 [API Reference completa](API_REFERENCE.md) - Todos los campos y opciones
- 🔒 [Guía de seguridad](SECURITY.md) - Rotación de keys, HTTPS, etc.
- 🚀 [Deploy a producción](DEPLOYMENT.md) - Railway, AWS, Docker
- 📊 [Monitoreo](MONITORING.md) - Sentry, alertas, uptime

---

## Ejemplos adicionales

### Lista videos con filtros

```python
# Lista solo videos completados, página 2
response = requests.get(
    f"{API_URL}/videos",
    headers={"X-API-Key": API_KEY},
    params={
        "page": 2,
        "per_page": 20,
        "status": "completed"
    }
)

videos = response.json()["videos"]
for video in videos:
    print(f"{video['video_id']}: {video['url']}")
```

### Métricas del día

```python
response = requests.get(
    f"{API_URL}/metrics",
    headers={"X-API-Key": API_KEY},
    params={"period": "day"}
)

metrics = response.json()
print(f"Videos generados: {metrics['videos_generated']}")
print(f"Tasa de éxito: {metrics['success_rate']*100}%")
```

### Rota tu API key

```python
# La key anterior sigue válida 24h
response = requests.post(
    f"{API_URL}/keys/rotate",
    headers={"X-API-Key": API_KEY}
)

new_key = response.json()["new_key"]
print(f"Nueva key: {new_key}")
print("Actualiza tu app en las próximas 24h")
```

---

**¿Necesitas ayuda?** Abre un issue en GitHub o revisa los docs completos.
