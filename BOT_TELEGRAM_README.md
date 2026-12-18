# 🤖 Bot de Telegram - TikTok AI Kit

Bot que usa la API REST para generar guiones de videos desde Telegram.

## 🚀 Deploy en Railway

### 1. Crear Nuevo Servicio

En tu proyecto de Railway:
1. **New** → **Empty Service**
2. Nombre: `tiktok-bot-telegram`
3. **Settings** → **Source**
   - Connect: tu repo GitHub
   - Root Directory: `/`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: **Custom Procfile** → `Procfile.bot`

### 2. Variables de Entorno

En **Settings** → **Variables**:

```bash
TELEGRAM_BOT_TOKEN=9075636452:AAEVn1d2MDIYqeUXa__o-2pNU_48pREgbI0
API_URL=https://tu-api.railway.app/api
API_KEY=tiktok_tu_key_aqui
```

**Obtener valores:**
- `API_URL`: URL de tu servicio API en Railway (sin `/api` al final, el bot lo añade)
- `API_KEY`: Una de las keys de tu tabla `api_keys` con scope `videos:write`

### 3. Deploy

Railway detectará `Procfile.bot` y ejecutará:
```bash
worker: python bot_telegram.py
```

El bot estará **siempre activo** esperando mensajes.

---

## 📱 Usar el Bot

### Buscar el bot

1. Abre Telegram
2. Busca: `@tu_bot_username` (el que elegiste en BotFather)
3. `/start`

### Comandos Disponibles

#### `/generar <idea>`
Genera un guion completo.

**Ejemplo:**
```
/generar Receta rápida de brownies caseros
```

**Respuesta (15-30 seg después):**
```
✅ ¡Guion generado!

🎬 Título: Brownies en 3 minutos 🍫
📖 Escenas: 8
⏱️ Duración: 30s
🆔 Job ID: abc12345...

📄 Descargando JSON...
```

Te envía un archivo `guion_abc12345.json` con:
- Historia completa (escenas + diálogos)
- Prompts para cada frame
- Personajes
- Configuración

#### `/status <job_id>`
Consulta el estado de un trabajo.

**Ejemplo:**
```
/status abc12345-6789-...
```

**Respuesta:**
```
✅ Estado: completed

🆔 Job ID: abc12345...
📅 Creado: 2026-12-18T05:00:00Z
🔄 Actualizado: 2026-12-18T05:00:30Z
✅ Completado: 2026-12-18T05:00:30Z

¿Descargar el guion?
[📄 Descargar JSON] ← botón
```

#### `/metricas`
Ve estadísticas de la API.

**Respuesta:**
```
📊 Métricas (últimos 7 días)

📈 Total requests: 1,234
⏱️ Latencia promedio: 850 ms
✅ Tasa de éxito: 98.5%

🔌 Top provider: Gemini
📊 Requests: 500
```

#### `/ayuda`
Muestra la guía de uso.

---

## 🔧 Funcionalidades

### ✅ Implementadas

- **Generación de guiones** (15-30 seg)
- **Polling automático** de estado (máximo 2 min)
- **Envío de JSON** con el guion completo
- **Consulta de estado** por Job ID
- **Métricas** de la API
- **Botones inline** para descargar
- **Manejo de errores** (timeout, API caída, rate limit)
- **Logging** estructurado

### 🚫 NO incluidas (innecesarias)

- ❌ Traducción (la API no la soporta aún)
- ❌ Webhooks (polling es suficiente para este volumen)
- ❌ Grupos (funciona, pero sin lógica especial de cola)
- ❌ Generación de video real (el proyecto solo hace guiones)

---

## 🛠️ Desarrollo Local

### Requisitos

```bash
pip install python-telegram-bot==21.10
```

### Variables de entorno

Crea `.env`:
```bash
TELEGRAM_BOT_TOKEN=9075636452:AAEVn1d2MDIYqeUXa__o-2pNU_48pREgbI0
API_URL=http://localhost:8080/api
API_KEY=tiktok_tu_key_local
```

### Iniciar

```bash
# Terminal 1: API
gunicorn src.api.app:app --bind 0.0.0.0:8080

# Terminal 2: Bot
python bot_telegram.py
```

---

## 📊 Monitoreo

### Logs en Railway

**Dashboard** → **tiktok-bot-telegram** → **Deployments** → **View Logs**

```
2026-12-18 05:00:00 - __main__ - INFO - 🤖 Iniciando bot...
2026-12-18 05:00:00 - __main__ - INFO - 📡 API: https://tu-api.railway.app/api
2026-12-18 05:00:01 - __main__ - INFO - ✅ Bot iniciado. Polling...
2026-12-18 05:01:23 - __main__ - INFO - Usuario 123456 ejecutó /generar
2026-12-18 05:01:45 - __main__ - INFO - Job abc123 completado
```

### Verificar que está vivo

Envía `/start` al bot. Si responde, está corriendo.

---

## 🔒 Seguridad

### API Key

- Guarda tu `API_KEY` **solo en variables de entorno**
- Nunca la compartas en el código
- Usa una key con scope `videos:write` y `videos:read`

### Rate Limits

El bot respeta los límites de la API:
- 50 generaciones/hora por key
- 200 consultas/hora

Si se excede:
```
❌ Error al crear job:
Rate limit: 50 req/h para 'videos:generate'
```

### Telegram

- El bot **NO guarda mensajes** ni datos de usuarios
- Usa el `user_id` de Telegram para logging
- No acepta comandos de usuarios no autorizados (opcional: puedes añadir whitelist)

---

## 🐛 Troubleshooting

### Bot no responde

1. **Verificar logs en Railway:**
   ```
   Error: ConnectionError
   ```
   → La API está caída o la URL es incorrecta

2. **Verificar variables:**
   ```bash
   TELEGRAM_BOT_TOKEN=9075636452:AAE...  # ✅ Correcto
   API_URL=https://api.railway.app/api   # ✅ Con /api
   API_KEY=tiktok_abc123...              # ✅ Key válida
   ```

3. **Probar la API manualmente:**
   ```bash
   curl -H "X-API-Key: tu_key" \
     https://tu-api.railway.app/api/health
   ```

### Timeout en generación

```
⏱️ Timeout: el video tardó más de 2 minutos
```

**Causas:**
- LLM lento (Gemini caído, cambió a fallback)
- Request muy complejo

**Solución:** Aumentar `max_attempts` en `poll_job_status()`:
```python
result, error = await poll_job_status(job_id, max_attempts=36)  # 3 min
```

### Error "API key inválida"

```
❌ Error al crear job:
API key inválida
```

**Solución:**
1. Verifica que `API_KEY` en Railway coincide con una key en tu BD
2. Verifica que la key tiene `is_active = 1`
3. Verifica que tiene scope `videos:write`

```sql
SELECT key, is_active, scopes FROM api_keys WHERE key LIKE 'tiktok_%';
```

---

## 🔄 Actualizar el Bot

### Código

1. Edita `bot_telegram.py`
2. Commit y push
3. Railway detecta el cambio y redeploya automáticamente

### Dependencias

1. Edita `requirements.txt`
2. Commit y push
3. Railway reinstala las dependencias

---

## 📈 Próximas Mejoras (Opcionales)

### 1. Whitelist de Usuarios

```python
ALLOWED_USERS = [123456789, 987654321]  # IDs de Telegram

async def generar(update: Update, context):
    if update.effective_user.id not in ALLOWED_USERS:
        await update.message.reply_text("❌ No autorizado")
        return
    # ...
```

### 2. Webhooks en lugar de Polling

Más eficiente para bots con mucho tráfico:

```python
app.run_webhook(
    listen="0.0.0.0",
    port=8443,
    url_path=TELEGRAM_BOT_TOKEN,
    webhook_url=f"https://tu-bot.railway.app/{TELEGRAM_BOT_TOKEN}"
)
```

### 3. Base de Datos de Jobs

Guardar jobs por usuario:

```sql
CREATE TABLE bot_jobs (
    telegram_user_id INTEGER,
    job_id TEXT,
    prompt TEXT,
    created_at TEXT
);
```

### 4. Notificaciones Push

Cuando el job termina, notificar al usuario (sin polling):

```python
# API envía webhook al bot cuando completa
@app.route("/webhook/job_completed", methods=["POST"])
def job_completed():
    data = request.json
    bot.send_message(chat_id=data["user_id"], text="✅ ¡Tu video está listo!")
```

---

## 📄 Licencia

MIT License - mismo que el proyecto principal.

---

**Versión:** 1.0.0  
**Última actualización:** 2026-12-18  
**Autor:** Kiro AI
