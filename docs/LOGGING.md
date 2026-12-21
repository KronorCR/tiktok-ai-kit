# Logging Estructurado - TikTok AI Kit

**Implementado en:** Fase 4 - A3  
**Librería:** `structlog` 24.1.0

---

## 🎯 Objetivo

Logs parseables en Railway para debugging rápido:
- **Request tracing:** Seguir un request completo con `request_id`
- **LLM observability:** Latencias, tokens, errores por provider
- **Métricas automatizadas:** Extraer KPIs sin parsing manual

---

## 📋 Configuración

Cada servicio debe llamar `setup_logging()` al inicio:

```python
from logging_config import setup_logging

# Primera línea después de imports
logger = setup_logging("api", level="INFO")
```

**Servicios configurados:**
- ✅ `src/api/app.py` → `service="api"`
- ✅ `src/app_v2.py` → `service="streamlit"`
- ✅ `bot_telegram.py` → `service="bot"`

---

## 🔧 Uso en Módulos

```python
from logging_config import get_logger

logger = get_logger(__name__)

# ✅ CORRECTO: Key-value pairs
logger.info(
    "user_action",
    action="video_created",
    user_id=123,
    duration_s=45,
    file_size_mb=2.3
)

# ✅ CORRECTO: Con contexto de error
logger.error(
    "provider_failed",
    provider="gemini",
    model="gemini-2.0-flash-exp",
    error_type="QuotaExhaustedError",
    retry_count=2,
    exc_info=True  # Stack trace automático
)

# ❌ INCORRECTO: f-strings (no parseable)
logger.info(f"User {user_id} created video")

# ❌ INCORRECTO: String concatenation
logger.error("Error: " + str(error))
```

---

## 🔎 Búsqueda en Railway

Railway logs panel acepta queries tipo key=value:

```bash
# Buscar todos los errores de Gemini:
provider="gemini" AND level="error"

# Buscar request específico:
request_id="abc-123-def-456"

# Buscar latencias >5s:
event="llm_call_success" AND latency_ms>5000

# Buscar por servicio:
service="api" AND path="/api/videos/generate"

# Buscar excepciones no capturadas:
event="request_exception"
```

---

## 📊 Eventos Estándar

### API Requests

| Evento | Campos | Cuándo |
|--------|--------|--------|
| `request_started` | `method`, `path`, `ip`, `user_agent` | Al recibir request |
| `request_completed` | `status_code`, `latency_ms`, `content_length` | Al enviar response |
| `request_exception` | `error_type`, `error_msg`, `exc_info` | Excepción no capturada |

**Headers agregados:**
- Response incluye `X-Request-ID` para correlación cliente/servidor

### LLM Calls

| Evento | Campos | Cuándo |
|--------|--------|--------|
| `llm_call_start` | `provider`, `model`, `prompt_length`, `max_tokens` | Antes de llamar LLM |
| `llm_call_success` | `provider`, `tokens_in`, `tokens_out`, `latency_ms` | LLM respondió OK |
| `llm_call_failed` | `provider`, `error_type`, `retry_count` | LLM falló |
| `circuit_breaker_opened` | `provider`, `ttl_s` | Circuit breaker activado |
| `circuit_breaker_closed` | `provider` | Circuit breaker reseteado |

### Video Generation

| Evento | Campos | Cuándo |
|--------|--------|--------|
| `video_generation_started` | `job_id`, `provider`, `story_length` | Usuario inicia generación |
| `video_generation_completed` | `job_id`, `duration_s`, `file_size_mb` | Video listo |
| `video_generation_failed` | `job_id`, `error_type`, `step_failed` | Generación falló |

---

## 🏭 Formato de Output

### Desarrollo (local)
```
2024-12-21T23:45:12.345Z [info    ] request_started method=POST path=/api/videos/generate ip=127.0.0.1 request_id=abc-123-def
2024-12-21T23:45:14.678Z [info    ] llm_call_start provider=gemini model=gemini-2.0-flash-exp prompt_length=1234
2024-12-21T23:45:16.890Z [info    ] llm_call_success provider=gemini tokens_in=1234 tokens_out=567 latency_ms=2212
2024-12-21T23:45:17.000Z [info    ] request_completed status_code=200 latency_ms=4655 request_id=abc-123-def
```

### Producción (Railway)
```json
{
  "event": "request_started",
  "timestamp": "2024-12-21T23:45:12.345Z",
  "level": "info",
  "app": "tiktok-ai-kit",
  "environment": "production",
  "service": "api",
  "request_id": "abc-123-def-456",
  "method": "POST",
  "path": "/api/videos/generate",
  "ip": "54.23.1.45",
  "user_agent": "Mozilla/5.0..."
}
```

Railway parsea JSON automáticamente y permite filtros por campo.

---

## 🔄 Migración de Código Antiguo

### Patrón 1: Logger básico
```python
# ANTES:
import logging
logger = logging.getLogger(__name__)
logger.info(f"Processing user {user_id}")

# DESPUÉS:
from logging_config import get_logger
logger = get_logger(__name__)
logger.info("user_processing", user_id=user_id)
```

### Patrón 2: Print statements
```python
# ANTES:
print(f"[DEBUG] Request data: {data}")

# DESPUÉS:
logger.debug("request_received", data=data)
```

### Patrón 3: Excepciones
```python
# ANTES:
logger.error(f"Error in {func_name}: {str(e)}")

# DESPUÉS:
logger.error(
    "function_failed",
    function=func_name,
    error_type=type(e).__name__,
    error_msg=str(e),
    exc_info=True  # Stack trace
)
```

---

## 🎓 Best Practices

### 1. Nombres de eventos consistentes
```python
# ✅ BUENO: snake_case, verbo pasado
logger.info("video_created", ...)
logger.info("user_logged_in", ...)

# ❌ MALO: Mixto, presente
logger.info("VideoCreated", ...)
logger.info("logging in user", ...)
```

### 2. Campos con tipos primitivos
```python
# ✅ BUENO: int, float, str, bool
logger.info("metric", value=123, ratio=0.95, name="accuracy")

# ❌ MALO: Objetos complejos (no serializable a JSON)
logger.info("metric", obj=some_dataclass)

# ✅ SOLUCIÓN: Extraer campos
logger.info("metric", obj_id=obj.id, obj_name=obj.name)
```

### 3. No loguear secretos
```python
# ❌ PELIGROSO
logger.info("api_call", api_key=api_key)

# ✅ SEGURO: Ofuscar o no loguear
logger.info("api_call", api_key_prefix=api_key[:8] + "...")
```

### 4. Usar exc_info para stack traces
```python
try:
    risky_operation()
except Exception as e:
    # exc_info=True agrega stack trace completo
    logger.error(
        "operation_failed",
        error_type=type(e).__name__,
        exc_info=True
    )
```

---

## 📈 Métricas Derivadas

Con logs estructurados, Railway puede generar métricas automáticas:

### Latencia p50/p95/p99
```
Filtro: event="request_completed"
Métrica: percentile(latency_ms, 50/95/99)
```

### Tasa de error por endpoint
```
Filtro: level="error" AND path="/api/videos/generate"
Métrica: count / total_requests
```

### Tokens consumidos por provider
```
Filtro: event="llm_call_success"
Métrica: sum(tokens_in + tokens_out) GROUP BY provider
```

### Uptime de providers
```
Filtro: event="llm_call_failed"
Métrica: 1 - (failed_calls / total_calls) por provider
```

---

## 🛠️ Troubleshooting

### "AttributeError: 'Logger' object has no attribute 'info'"

**Causa:** Estás usando `logging.getLogger()` en lugar de `get_logger()`.

**Fix:**
```python
# ANTES:
import logging
logger = logging.getLogger(__name__)

# DESPUÉS:
from logging_config import get_logger
logger = get_logger(__name__)
```

### "Logs no aparecen en Railway"

**Checklist:**
1. ✅ Verificar que `setup_logging()` se llama al inicio del servicio
2. ✅ Logs van a `stdout` (no `stderr`)
3. ✅ Railway está en modo JSON (detecta `RAILWAY_ENVIRONMENT`)
4. ✅ Level es suficientemente bajo (`INFO` o `DEBUG`)

### "Logs aparecen duplicados"

**Causa:** `setup_logging()` se llama múltiples veces.

**Fix:** Llamar solo una vez en el entry point del servicio.

---

## 📚 Referencias

- [structlog docs](https://www.structlog.org/en/stable/)
- [Railway logging best practices](https://docs.railway.app/guides/logs)
- [12-factor app: Logs](https://12factor.net/logs)

---

**Generado:** Fase 4 - A3  
**Responsable:** Kiro (AI Agent)
