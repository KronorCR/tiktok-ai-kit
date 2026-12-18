# 🌐 Guía de Webhooks para el Bot de Telegram

## ¿Qué es un Webhook?

**Polling (modo actual):**
```
Bot pregunta cada 0.5s: "¿Hay mensajes nuevos?"
└─> Telegram responde: "No" / "Sí, aquí están"
```

**Webhook (modo eficiente):**
```
Usuario envía mensaje
└─> Telegram lo envía directamente a tu URL
    └─> Bot lo procesa inmediatamente
```

---

## 📊 Comparación

| Aspecto | Polling | Webhook |
|---------|---------|---------|
| Latencia | 0.5-2s | <100ms |
| Requests por hora | ~7,200 | ~50 (solo mensajes reales) |
| CPU | Constante (~5%) | Solo al recibir mensajes |
| Configuración | Simple | Necesita HTTPS y dominio público |
| Desarrollo local | ✅ Funciona | ❌ Necesita túnel (ngrok) |

**Recomendación:**
- Desarrollo local → **Polling**
- Producción Railway → **Webhook**

---

## 🚀 Configurar Webhook en Railway

### 1. Desplegar el Bot como Web Service

**Cambiar de `worker` a `web`:**

```bash
# Usar Procfile.webhook en lugar de Procfile.bot
mv Procfile.webhook Procfile

# O editar Procfile manualmente:
web: python telegram_bot_webhook.py
```

**Nota:** Railway asigna automáticamente:
- Variable `PORT` (ej: 8080)
- Una URL pública: `https://telegram-bot-xxx.railway.app`

### 2. Configurar Variables de Entorno

En Railway, añadir:

```env
# Existentes
TELEGRAM_BOT_TOKEN=9075636452:AAE...
API_URL=https://tiktok-ai-kit.railway.app/api
API_KEY=tiktok_...

# Nueva para webhooks
WEBHOOK_URL=https://telegram-bot-xxx.railway.app
```

**Obtener WEBHOOK_URL:**
1. Despliega el servicio primero
2. Railway → `telegram-bot` → **Settings** → **Domains**
3. Copia la URL generada (ej: `https://telegram-bot-production-abc.up.railway.app`)
4. Añádela como variable `WEBHOOK_URL`
5. Redeploy (Railway detecta el cambio y redespliega)

### 3. Verificar Configuración

Una vez desplegado:

```bash
# Localmente, con las variables de Railway
python test_webhook.py
```

Debe mostrar:
```
✅ Webhook configurado en Telegram
✅ WEBHOOK_URL configurado
✅ URLs coinciden
```

---

## 🧪 Testing

### Test Automático

```bash
# Crear .env con las variables de Railway
cat > .env << EOF
TELEGRAM_BOT_TOKEN=9075636452:AAE...
WEBHOOK_URL=https://telegram-bot-xxx.railway.app
EOF

# Correr test
python test_webhook.py
```

### Test Manual desde Telegram

1. Envía `/webhook` a tu bot
2. Debe responder con:
   ```
   🌐 Webhook Activo
   
   URL: https://telegram-bot-xxx.railway.app/webhook
   Pending updates: 0
   Max connections: 40
   ```

### Test desde cURL

```bash
# Verificar que el endpoint responde
curl https://telegram-bot-xxx.railway.app/webhook

# Debe devolver 200 (aunque puede dar error de contenido, es normal)
```

---

## 🔧 Troubleshooting

### Webhook no se configura automáticamente

**Causa:** Railway no expuso la URL pública aún.

**Solución:**
1. Ve a Railway → `telegram-bot` → **Settings** → **Networking**
2. Asegúrate de que el servicio esté como `web` (no `worker`)
3. Verifica que haya un dominio generado en **Domains**
4. Si no hay, genera uno: **+ Generate Domain**

### Error "Webhook URL is not valid"

**Causa:** Telegram requiere HTTPS válido.

**Solución:**
- ✅ Railway tiene HTTPS automáticamente
- ❌ No uses `http://`
- ❌ No uses `localhost` o IPs privadas

### Logs muestran "No route matched"

**Causa:** Telegram envía updates a `/webhook`, pero el bot no tiene ese path.

**Solución:**

Verifica en `telegram_bot_webhook.py`:
```python
WEBHOOK_PATH = "/webhook"  # Debe ser exactamente esto

app.run_webhook(
    url_path=WEBHOOK_PATH,  # ← Debe coincidir
    ...
)
```

### Bot responde lento (modo webhook)

**Causa 1:** Railway pone el servicio en sleep después de inactividad.

**Solución:**
- Railway Pro: configurar "Always On"
- Railway Hobby: el primer mensaje tras sleep tarda ~5s (normal)

**Causa 2:** El bot sigue en polling.

**Solución:**
```bash
# Verificar logs en Railway
# Debe decir:
🌐 Modo: WEBHOOK

# Si dice:
🔄 Modo: POLLING
# → WEBHOOK_URL no está configurado
```

### "Connection refused" en test_webhook.py

**Causa:** El bot no está corriendo o Railway no expuso el puerto.

**Solución:**
1. Verifica logs en Railway → debe decir "✅ Bot iniciado"
2. Verifica que el Procfile tenga `web:` (no `worker:`)
3. Railway debe asignar un puerto automáticamente (variable `PORT`)

---

## 🔄 Volver a Polling Mode

Si webhooks causan problemas:

```bash
# 1. Eliminar webhook de Telegram
curl -X POST "https://api.telegram.org/bot<TOKEN>/deleteWebhook"

# 2. En Railway, cambiar Procfile:
worker: python telegram_bot.py

# 3. Eliminar variable WEBHOOK_URL

# 4. Redeploy
```

---

## 🛡️ Seguridad del Webhook

### Validar que los requests vienen de Telegram

Telegram NO envía un header de autenticación, pero puedes:

**Opción 1: Secret Token (recomendado)**

```python
# En telegram_bot_webhook.py
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "mi_secreto_aleatorio")

app.run_webhook(
    ...,
    secret_token=WEBHOOK_SECRET
)
```

Telegram incluirá el header:
```
X-Telegram-Bot-Api-Secret-Token: mi_secreto_aleatorio
```

**Opción 2: Validar IPs**

Telegram usa estos rangos:
- `149.154.160.0/20`
- `91.108.4.0/22`

```python
from ipaddress import ip_address, ip_network

TELEGRAM_RANGES = [
    ip_network("149.154.160.0/20"),
    ip_network("91.108.4.0/22"),
]

def is_telegram_ip(ip_str):
    ip = ip_address(ip_str)
    return any(ip in network for network in TELEGRAM_RANGES)
```

---

## 📊 Monitoreo

### Ver info del webhook desde Telegram

```python
# Comando /webhook en el bot
# O manualmente:
curl "https://api.telegram.org/bot<TOKEN>/getWebhookInfo"
```

Respuesta:
```json
{
  "ok": true,
  "result": {
    "url": "https://telegram-bot-xxx.railway.app/webhook",
    "has_custom_certificate": false,
    "pending_update_count": 0,
    "max_connections": 40,
    "ip_address": "1.2.3.4"
  }
}
```

**Campos importantes:**
- `pending_update_count`: Mensajes en cola (debe ser 0)
- `last_error_date`: Última vez que falló
- `last_error_message`: Qué falló

### Logs en Railway

```
telegram-bot → Logs

# Buscar:
🌐 Modo: WEBHOOK
   URL: https://...railway.app/webhook
   Puerto: 8080

# Cada mensaje recibido:
INFO - Update 123456789 received
```

---

## 🚀 Deploy Paso a Paso (Webhook)

```bash
# 1. Código
git add telegram_bot_webhook.py Procfile.webhook test_webhook.py
git commit -m "feat: soporte para webhooks"
git push origin main

# 2. Railway Dashboard
# - Crear servicio "telegram-bot" (o usar el existente)
# - Settings → Deploy → Start Command:
#   web: python telegram_bot_webhook.py

# 3. Variables (añadir):
WEBHOOK_URL=<dejar vacío por ahora>

# 4. Deploy y obtener URL
# Railway → Domains → copiar URL generada
# Ejemplo: https://telegram-bot-production-abc.up.railway.app

# 5. Actualizar variable
WEBHOOK_URL=https://telegram-bot-production-abc.up.railway.app

# 6. Redeploy (Railway lo hace automáticamente)

# 7. Test
python test_webhook.py

# 8. Test en Telegram
# Enviar /webhook al bot
```

---

## 📝 Checklist de Webhook

- [ ] Bot desplegado en Railway como `web` service
- [ ] Railway generó una URL pública
- [ ] Variable `WEBHOOK_URL` configurada
- [ ] Variable `PORT` asignada automáticamente por Railway
- [ ] `Procfile` tiene `web: python telegram_bot_webhook.py`
- [ ] Logs muestran "🌐 Modo: WEBHOOK"
- [ ] `test_webhook.py` pasa todos los tests
- [ ] `/webhook` en Telegram muestra info correcta
- [ ] Bot responde en <1s (vs 2-3s en polling)

---

## 🆚 Polling vs Webhook - Cuándo Usar Cada Uno

### Usa Polling Si:
- ✅ Estás en desarrollo local
- ✅ No tienes dominio público
- ✅ El bot recibe <100 mensajes/día
- ✅ Latencia de 1-2s es aceptable

### Usa Webhook Si:
- ✅ En producción (Railway, Heroku, etc.)
- ✅ Tienes URL pública con HTTPS
- ✅ El bot recibe >100 mensajes/día
- ✅ Necesitas respuesta instantánea
- ✅ Quieres reducir costos de CPU

---

## 🔄 Migración: Polling → Webhook

**Sin downtime:**

1. Deploy `telegram_bot_webhook.py` (aún sin `WEBHOOK_URL`)
   → Corre en polling automáticamente
2. Configura `WEBHOOK_URL`
3. Redeploy
   → Cambia a webhook automáticamente
4. El viejo bot en polling se detiene solo (Railway lo reemplaza)

**Rollback rápido:**

Si algo falla, elimina `WEBHOOK_URL` y redeploy → vuelve a polling.

---

## 📚 Referencias

- [Telegram Bot API - Webhooks](https://core.telegram.org/bots/api#setwebhook)
- [python-telegram-bot - Webhooks](https://docs.python-telegram-bot.org/en/stable/examples.html#webhook-example)
- [Railway Docs - Web Services](https://docs.railway.app/deploy/deployments)
