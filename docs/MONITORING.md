# Monitoreo y Observabilidad - TikTok AI Kit

Fase 10.2: Error tracking, alertas y uptime monitoring.

---

## 1. Sentry - Error Tracking

### Configuración

**Variables de entorno:**

```env
# Sentry DSN (obtener de sentry.io)
SENTRY_DSN=https://[key]@[org].ingest.us.sentry.io/[project]

# Ambiente (production, staging, development)
SENTRY_ENVIRONMENT=production

# Release/versión
SENTRY_RELEASE=tiktok-ai-kit@1.1.0
```

**Crear proyecto en Sentry:**

1. Ve a [sentry.io](https://sentry.io)
2. Crea cuenta gratuita (5,000 errores/mes)
3. Nuevo proyecto → Python/Flask
4. Copia el DSN
5. Pega en `.env`

### Features activas

- ✅ **Error tracking automático** - Excepciones capturadas
- ✅ **Request tracing** - 10% de requests rastreados
- ✅ **Breadcrumbs** - Contexto de cada error
- ✅ **User context** - API key asociada
- ✅ **Release tracking** - Cambios entre deploys
- ✅ **Filtros** - Datos sensibles excluidos

### Uso manual

```python
from src.api.monitoring.sentry_init import capture_exception, capture_message

try:
    # Código que puede fallar
    result = risky_operation()
except Exception as e:
    # Capturar con contexto
    capture_exception(e, context={
        "operation": "risky_operation",
        "user_id": user_id,
        "params": params
    })
    raise

# Mensajes informativos
capture_message("Video generation started", level="info", context={
    "video_id": video_id,
    "topic": topic
})
```

---

## 2. Alertas por Email

### Configuración

**Variables de entorno:**

```env
# SMTP server (Gmail, SendGrid, AWS SES, etc.)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=tu-email@gmail.com
SMTP_PASSWORD=tu-app-password

# Remitente (opcional, default = SMTP_USER)
SMTP_FROM=alertas@tiktok-ai.dev

# Destinatarios (separados por coma)
ALERT_RECIPIENTS=admin@example.com,ops@example.com
```

**Gmail:**
1. Habilita 2FA en tu cuenta
2. Ve a [App Passwords](https://myaccount.google.com/apppasswords)
3. Genera password para "Mail"
4. Usa ese password en `SMTP_PASSWORD`

**SendGrid (recomendado para producción):**
1. Crea cuenta en [sendgrid.com](https://sendgrid.com) (100 emails/día gratis)
2. Genera API Key
3. Configura:
   ```env
   SMTP_HOST=smtp.sendgrid.net
   SMTP_PORT=587
   SMTP_USER=apikey
   SMTP_PASSWORD=SG.xxx_tu_api_key_xxx
   ```

### Tipos de alertas

**1. Errores automáticos:**
```python
# Capturados por error handler 500
# Email enviado automáticamente
```

**2. Alertas críticas:**
```python
from src.api.monitoring.alerts import alert_critical

# Base de datos inaccesible
alert_critical("Base de datos caída", details={
    "host": db_host,
    "last_success": last_success_time
})
```

**3. Rate limit excedido:**
```python
from src.api.monitoring.alerts import alert_rate_limit

# IP abusivo detectado
alert_rate_limit(ip="192.168.1.100", limit=300)
```

**4. Alertas personalizadas:**
```python
from src.api.monitoring.alerts import alert_manager

alert_manager.send_alert(
    subject="Video generation failed",
    body="Detalles del error...",
    severity="warning",
    recipients=["ops@example.com"]
)
```

---

## 3. Request Tracing

Cada request tiene un **Request-ID único** para correlacionar logs.

### Headers

**Request:**
```http
GET /api/videos
X-Request-ID: 550e8400-e29b-41d4-a716-446655440000
```

**Response:**
```http
HTTP/1.1 200 OK
X-Request-ID: 550e8400-e29b-41d4-a716-446655440000
```

### En logs

```json
{
  "timestamp": "2026-12-18T03:00:00Z",
  "level": "ERROR",
  "message": "Failed to generate video",
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "user": "api_key_123",
  "error": "Timeout after 30s"
}
```

### Uso en código

```python
from src.api.middleware.request_id import get_request_id

def my_function():
    request_id = get_request_id()
    logger.info(f"Processing {request_id}")
```

---

## 4. Uptime Monitoring (externo)

Kiro Crew no incluye uptime monitor propio. Usar servicio externo:

### UptimeRobot (recomendado)

**Setup:**
1. Crea cuenta en [uptimerobot.com](https://uptimerobot.com) (gratis)
2. Add New Monitor → HTTP(s)
3. URL: `https://tu-api.railway.app/api/health`
4. Interval: 5 minutos
5. Alert Contacts: tu email/Slack

**Alertas:**
- Down después de 2 fallos consecutivos
- Email + Slack + SMS (plan paid)
- Status page público (opcional)

### Alternativas

**Better Uptime (antes Better Stack):**
- [betteruptime.com](https://betteruptime.com)
- 10 monitores gratis
- Checks cada 30s
- Incidentes automáticos

**Pingdom:**
- [pingdom.com](https://pingdom.com)
- Trial 30 días
- Monitoreo desde múltiples regiones
- Métricas de performance

**Datadog:**
- [datadog.com](https://datadog.com)
- Trial 14 días
- Synthetics + APM integrado
- Overkill para MVP

### Health check endpoint

```bash
# Verificar disponibilidad
curl https://tu-api.railway.app/api/health

# Respuesta esperada (200 OK)
{
  "status": "ok",
  "timestamp": "2026-12-18T03:00:00Z",
  "version": "1.1.0"
}
```

---

## 5. Métricas en Tiempo Real

### Admin Dashboard

**Endpoint:** `GET /api/admin/health/dashboard`

**Headers:**
```http
X-Admin-Key: tu_admin_key_secreta
```

**Response:**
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
    "active_connections": 12
  },
  "storage": {
    "r2_status": "operational"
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

### Logs estructurados

**Endpoint:** `GET /api/admin/logs?level=ERROR&limit=100`

**Response:**
```json
{
  "logs": [
    {
      "timestamp": "2026-12-18T03:00:00Z",
      "level": "ERROR",
      "message": "Database connection timeout",
      "context": {
        "request_id": "550e8400-...",
        "user": "api_key_123",
        "duration_ms": 5000
      }
    }
  ]
}
```

---

## 6. Performance Profiling

### Métricas básicas (implementadas)

**Por request:**
- Duración total (en response headers)
- Request-ID para tracing
- Rate limit counters

**Por endpoint:**
- Calls por minuto
- Latencia promedio
- Error rate

**Por provider LLM:**
- Tokens usados
- Latencia promedio
- Tasa de éxito

### Profiling avanzado (futuro)

**Sentry Performance Monitoring:**
```python
# Ya configurado (10% sample rate)
# Ver en Sentry → Performance
```

**Custom spans:**
```python
import sentry_sdk

with sentry_sdk.start_span(op="db.query", description="fetch videos") as span:
    videos = db.execute("SELECT * FROM videos LIMIT 100")
    span.set_data("count", len(videos))
```

---

## 7. Dashboard de Costos

**Endpoint:** `GET /api/metrics/providers`

**Response:**
```json
{
  "llm": {
    "openai": {
      "requests": 85,
      "tokens": 320000,
      "cost_usd": 6.40
    }
  },
  "tts": {
    "azure": {
      "requests": 128,
      "seconds": 3840,
      "cost_usd": 1.92
    }
  }
}
```

**Alertas futuras (Fase 11):**
- Email cuando costo mensual > umbral
- Slack cuando quota de provider cerca del límite
- Dashboard con proyección de costos

---

## 8. Checklist de Setup

**Desarrollo:**
- [ ] Sin Sentry (opcional)
- [ ] Sin SMTP (logs en consola)
- [ ] Sin uptime monitor

**Staging:**
- [ ] Sentry con ambiente "staging"
- [ ] SMTP configurado
- [ ] UptimeRobot cada 5 min

**Producción:**
- [ ] Sentry con releases
- [ ] SMTP con SendGrid
- [ ] UptimeRobot cada 1 min
- [ ] Status page público
- [ ] Alertas por Slack (opcional)
- [ ] Backups automáticos (Fase 10.5)

---

## 9. Troubleshooting

**Sentry no captura errores:**
```python
# Verificar que init_sentry() se llamó
from src.api.monitoring.sentry_init import init_sentry
init_sentry()

# Forzar un error de prueba
raise ValueError("Test error")
```

**Alertas no llegan:**
```bash
# Test manual
python -c "
from src.api.monitoring.alerts import alert_manager
alert_manager.send_alert('Test', 'Probando alertas', 'info')
"
```

**Request-ID no aparece:**
```bash
# Verificar headers
curl -v http://localhost:5000/api/health | grep X-Request-ID
```

---

## 10. Costos

| Servicio | Plan Gratis | Límite | Costo Paid |
|----------|-------------|--------|------------|
| Sentry | 5k errores/mes | 5k | $26/mes (50k) |
| UptimeRobot | 50 monitores | Check cada 5min | $7/mes (checks 1min) |
| SendGrid | 100 emails/día | 3k/mes | $15/mes (40k) |
| Better Uptime | 10 monitores | Check cada 30s | $18/mes (ilimitado) |

**Total para MVP:** $0/mes (todo gratis)  
**Total para producción:** ~$50/mes

---

## Referencias

- [Sentry Python SDK](https://docs.sentry.io/platforms/python/integrations/flask/)
- [Flask Error Handling](https://flask.palletsprojects.com/en/2.3.x/errorhandling/)
- [SMTP with Python](https://docs.python.org/3/library/smtplib.html)
- [UptimeRobot API](https://uptimerobot.com/api/)
