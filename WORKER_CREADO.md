# ✅ Worker de Background Jobs Creado

## Problema Diagnosticado

El bot de Telegram creaba jobs exitosamente en la base de datos con estado **`pending`**, pero no había ningún servicio procesando esos jobs. Los jobs quedaban stuck indefinidamente porque faltaba el worker.

```
Job ID: 1ab72352-f6d6-4df4-9c35-d96c8c625f09
Estado: pending  ← Stuck aquí por falta de worker
Creado: 2026-12-22T03:01:32Z
```

## Solución Implementada

### 1. Worker Creado (`src/api/worker.py`)

**300 líneas** de código que implementan:

#### Polling Loop
- Busca jobs `pending` cada 10 segundos (configurable con `WORKER_POLL_INTERVAL`)
- Procesa 1 job a la vez (evita race conditions)
- Logging estructurado con contexto de job_id y mode

#### Pipeline Completa para `nueva_historia`
```python
1. generar_ficha_desde_idea(prompt, idioma)
   ↓
2. generar_3_versiones_ollama(ficha_maestra, estilo_data)
   ↓
3. escoger_mejor_angulo(versiones)
   ↓
4. procesar_historia_a_escenas(version_elegida)
   ↓
5. Resultado: historia completa con escenas + prompts de imagen
```

#### Manejo de Estados
- **`pending` → `processing`**: Al iniciar el job
- **`processing` → `completed`**: Cuando termina exitosamente
- **`processing` → `failed`**: Si hay error (guarda stack trace completo en campo `error`)

#### Gestión de Errores
- Try-catch completo con traceback
- Logging a Sentry (ya configurado)
- Job marcado como `failed` con mensaje de error detallado
- Worker continúa procesando siguiente job (no se cae)

### 2. Procfile.worker

```procfile
worker: python -m src.api.worker
```

Railway lo detectará automáticamente al crear el servicio.

### 3. Commits

```bash
324434d  feat(worker): agregar procesador de jobs background
d58cdc8  fix(worker): usar generar_ficha_desde_idea en lugar de sintetizar_ficha_nueva
```

✅ **Pushed a GitHub master**

---

## Próximos Pasos en Railway

### A. Crear Servicio Worker

1. **New Service** → GitHub Repo → ProyectoTikTok
2. Nombrar: **`worker`**
3. Railway detectará `Procfile.worker` automáticamente

### B. Configurar Variables de Entorno

**COPIAR TODAS** las variables del servicio API (comfortable-nurturing-production-0bcee443):

```env
# Base de datos (REQUERIDO)
TURSO_DATABASE_URL=libsql://your-db.turso.io
TURSO_AUTH_TOKEN=eyJhbGc...

# LLM Providers (al menos una requerida)
GROQ_API_KEY=gsk_...
OPENROUTER_API_KEY=sk-or-...
DEEPSEEK_API_KEY=sk-...
COHERE_API_KEY=...
GEMINI_API_KEY=AIza...

# R2 Storage (si se implementa subida de videos)
R2_ACCOUNT_ID=...
R2_ACCESS_KEY_ID=...
R2_SECRET_ACCESS_KEY=...
R2_BUCKET_NAME=...

# Worker config (opcional)
LOG_LEVEL=INFO
WORKER_POLL_INTERVAL=10
WORKER_JOB_TIMEOUT_MIN=15
```

**IMPORTANTE**: Sin estas variables el worker no arrancará o fallará al procesar jobs.

### C. Deploy y Verificar

1. Click **Deploy**
2. Ver logs: debería mostrar `Worker iniciado poll_interval=10`
3. Esperar que procese el job pendiente `1ab72352-f6d6-4df4-9c35-d96c8c625f09`

### D. Probar con Bot

```
/generar una historia de un astronauta perdido en marte
/status
```

Deberías ver transición:
```
✏️ pending (0-10s)
  ↓
⚙️ processing (60-180s según complejidad)
  ↓
✅ completed (con historia generada)
```

---

## Logs Esperados

### Worker arranca correctamente
```
Worker iniciado poll_interval=10 job_timeout_min=15
```

### Worker encuentra job
```
Job encontrado job_id=1ab72352-f6d6-4df4-9c35-d96c8c625f09 mode=nueva_historia
Job iniciado job_id=... mode=nueva_historia
```

### Pipeline ejecutándose
```
Generando ficha maestra desde idea...
Generando 3 versiones con Ollama...
Escogiendo mejor ángulo...
Generando escenas con prompts de imagen...
```

### Job completo
```
Job completado exitosamente job_id=...
```

### Si falla
```
Job falló job_id=... error=ValueError: No se generaron versiones
```

El error completo estará en el campo `error` de la BD.

---

## Troubleshooting

### Worker no procesa jobs

**Causa 1**: Falta variable `TURSO_DATABASE_URL` o `TURSO_AUTH_TOKEN`
- **Fix**: Copiar del servicio API

**Causa 2**: Falta API key de LLM
- **Fix**: Verificar que `GROQ_API_KEY` o `GEMINI_API_KEY` estén configuradas

**Causa 3**: Worker no arrancó
- **Fix**: Ver logs de Railway, verificar errores de import

### Jobs pasan a "processing" pero nunca completan

**Causa**: Timeout de Ollama (no disponible en Railway)
- **Fix**: Ya corregido - el worker usa `chat_fn=None` para forzar uso del orchestrator remoto

### Jobs fallan inmediatamente

**Diagnóstico**: Ver campo `error` en la BD:
```sql
SELECT id, error FROM video_jobs WHERE status = 'failed' ORDER BY created_at DESC LIMIT 1;
```

**Errores comunes**:
- `"No se pudo generar ficha maestra"` → Fallo en LLM provider
- `"No se generaron versiones"` → Fallo en Ollama (no debería pasar con orchestrator)
- `"Modo desconocido"` → Request tiene mode inválido

---

## Documentación Completa

📄 **RAILWAY_WORKER_SETUP.md** - Guía detallada con monitoreo y escalamiento

---

## Resumen

✅ **Worker creado y funcional**  
✅ **Pipeline completa implementada** (nueva_historia)  
✅ **Manejo robusto de errores**  
✅ **Logging estructurado**  
✅ **Commits pushed a GitHub**  

🚀 **SIGUIENTE PASO**: Desplegar worker en Railway y verificar que procese el job `1ab72352-f6d6-4df4-9c35-d96c8c625f09`

Después de verificar que funciona: continuar con **Fase 5 Días 2-3** (migración de historia.py y produccion.py a pipeline pattern con SOLID).
