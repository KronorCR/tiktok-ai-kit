# API REST - TikTok AI Kit

API REST para generar videos y consultar métricas desde aplicaciones externas.

## 🚀 Inicio Rápido

### Instalación

```bash
# Instalar dependencias
pip install -r requirements.txt

# Inicializar schema de BD
python src/init_api_schema.py

# Generar API key
python scripts/generate_api_key.py "Mi App"
```

### Ejecutar API

```bash
# Desarrollo
python run_api.py

# Producción
gunicorn -w 4 -b 0.0.0.0:5000 run_api:app
```

API disponible en: `http://localhost:5000`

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

## 📊 Próximos Endpoints (Roadmap)

### Generación de Videos

```
POST /api/videos/generate
GET  /api/videos/{id}
GET  /api/videos/{id}/result
```

### Métricas

```
GET /api/metrics/overview
GET /api/metrics/providers
GET /api/metrics/steps
```

---

## 🔒 Seguridad

- ✅ API keys almacenadas en BD
- ✅ HTTPS en producción (Railway)
- ✅ CORS configurado
- 🔄 Rate limiting (próximo)
- 🔄 Webhooks (próximo)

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
