# Configuración del Worker en Railway

El worker (`src/api/worker.py`) es un servicio background que procesa los jobs creados por el bot de Telegram y la API REST.

## ¿Qué hace el worker?

1. **Polling cada 10 segundos** (configurable con `WORKER_POLL_INTERVAL`)
2. **Busca jobs con status='pending'** en la tabla `video_jobs` de Turso
3. **Ejecuta la pipeline completa**:
   - `nueva_historia`: sintetizar ficha → generar versiones → escoger mejor → producir escenas
   - `remake`: (TODO)
   - `segunda_parte`: (TODO)
4. **Actualiza el job** a:
   - `processing` cuando inicia
   - `completed` cuando termina exitosamente (con historia en JSON)
   - `failed` si hay error (con mensaje de error completo)

## Deploy en Railway

### 1. Crear nuevo servicio

En tu proyecto Railway:

1. Click **"New Service"** → **"GitHub Repo"**
2. Selecciona tu repositorio `ProyectoTikTok`
3. Nombra el servicio: **`worker`**

### 2. Configurar Variables de Entorno

El worker necesita **las mismas variables** que el servicio API:

```env
# Base de datos
TURSO_DATABASE_URL=libsql://your-db.turso.io
TURSO_AUTH_TOKEN=eyJhbGc...

# LLM Providers (necesarios para generar historias)
GROQ_API_KEY=gsk_...
OPENROUTER_API_KEY=sk-or-...
DEEPSEEK_API_KEY=sk-...
COHERE_API_KEY=...
GEMINI_API_KEY=AIza...

# R2 Storage (si se guardaran videos)
R2_ACCOUNT_ID=...
R2_ACCESS_KEY_ID=...
R2_SECRET_ACCESS_KEY=...
R2_BUCKET_NAME=...

# Worker config (opcional)
LOG_LEVEL=INFO
WORKER_POLL_INTERVAL=10
WORKER_JOB_TIMEOUT_MIN=15

# Feature flags (heredadas del proyecto)
ENABLE_GROQ=true
ENABLE_OPENROUTER=true
ENABLE_DEEPSEEK=true
```

**IMPORTANTE**: Copia todas las variables del servicio API (comfortable-nurturing-production-0bcee443) al nuevo servicio worker.

### 3. Configurar Procfile

Railway detectará automáticamente `Procfile.worker`:

```procfile
worker: python -m src.api.worker
```

Si no lo detecta:
1. Settings → Build Command: (vacío)
2. Settings → Start Command: `python -m src.api.worker`

### 4. Deploy

1. Click **"Deploy"**
2. Espera que el build termine
3. Verifica logs: deberías ver `Worker iniciado`

### 5. Verificar funcionamiento

#### En el bot de Telegram:

```
/generar una historia de un astronauta perdido
/status
```

Deberías ver el job pasar de:
- ✏️ **pending** (recién creado)
- ⚙️ **processing** (worker lo tomó)
- ✅ **completed** (historia generada)

#### En los logs del worker:

```
Worker iniciado poll_interval=10 job_timeout_min=15
Job encontrado job_id=... mode=nueva_historia
Sintetizando ficha maestra...
Generando 3 versiones con Ollama...
Escogiendo mejor ángulo...
Generando escenas con prompts de imagen...
Job completado exitosamente job_id=...
```

## Troubleshooting

### Worker no arranca

**Error**: `ModuleNotFoundError: No module named 'src'`

**Solución**: Railway debe ejecutar desde la raíz del proyecto. Verificar que `Procfile.worker` esté en la raíz.

---

**Error**: `No module named 'ollama'`

**Solución**: Verificar que `requirements.txt` incluya `ollama`. Railway lo instalará automáticamente.

---

### Worker arranca pero no procesa jobs

**Síntoma**: Worker muestra "Worker iniciado" pero jobs quedan en "pending"

**Diagnóstico**:
1. Verificar variables `TURSO_DATABASE_URL` y `TURSO_AUTH_TOKEN`
2. Revisar logs para ver si hay errores de conexión a BD
3. Verificar que el worker pueda leer la tabla `video_jobs`

---

### Jobs pasan a "processing" pero nunca completan

**Síntoma**: Job queda stuck en "processing" por >15 minutos

**Posibles causas**:
1. **Falta API key de LLM**: Verificar que `GROQ_API_KEY` o `GEMINI_API_KEY` estén configuradas
2. **Timeout de Ollama**: El worker intenta usar Ollama local (no disponible en Railway). Asegurar que `chat_fn=None` para que use orchestrator remoto
3. **Error silencioso**: Revisar logs del worker para stack trace completo

**Fix temporal**: Resetear el job manualmente en Turso:
```sql
UPDATE video_jobs SET status = 'pending' WHERE id = 'job-id-aqui';
```

---

### Jobs fallan con error

**Síntoma**: Job pasa directamente de "pending" a "failed"

**Diagnóstico**: El campo `error` en la BD contiene el stack trace completo.

Consultar con:
```sql
SELECT id, error FROM video_jobs WHERE status = 'failed' ORDER BY created_at DESC LIMIT 1;
```

**Errores comunes**:
- `"No se pudo sintetizar ficha maestra"`: Fallo en `sintetizar_ficha_nueva` → verificar API keys LLM
- `"No se generaron versiones"`: Fallo en Ollama → worker debe usar orchestrator
- `"Modo desconocido"`: Request tiene `mode` inválido → verificar bot/API

---

## Escalamiento

### Múltiples workers

Railway permite escalar horizontalmente. Para procesar múltiples jobs en paralelo:

1. Ajusta `LIMIT 1` en `poll_pending_jobs()` para procesar N jobs simultáneos
2. O despliega múltiples instancias del servicio worker (Railway hará load balancing)

**Precaución**: Evitar race conditions donde 2 workers toman el mismo job. Solución:
- Agregar SELECT ... FOR UPDATE en Turso (si lo soporta)
- O agregar campo `worker_id` y hacer claim atómico

### Monitoreo

Métricas importantes:
- **Latencia por job**: tiempo desde `created_at` hasta `completed_at`
- **Tasa de éxito**: `COUNT(*) WHERE status='completed'` vs `'failed'`
- **Jobs pendientes**: `COUNT(*) WHERE status='pending'`
- **Throughput**: jobs completados por hora

Integrar con Sentry (ya configurado en `src/api/monitoring/sentry_init.py`) para alertas automáticas.

---

## Resumen

✅ **Creado**: `src/api/worker.py` (300 líneas)  
✅ **Creado**: `Procfile.worker`  
✅ **Commited**: `324434d`  
✅ **Pushed**: a GitHub master  

🚀 **Siguiente paso**: Crear servicio en Railway con variables de entorno y verificar que procese el job `1ab72352-f6d6-4df4-9c35-d96c8c625f09`
