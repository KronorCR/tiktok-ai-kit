# 🤖 Bot de Telegram - TikTok AI Kit

Bot de Telegram que usa la API REST para generar guiones de videos TikTok.

## 🎯 Funciones

- ✅ Generar guion de video desde Telegram
- ✅ Consultar estado de trabajos
- ✅ Traducir guiones (es ↔ en)
- ✅ Ver métricas de la API
- ✅ Cambiar idioma de generación
- ✅ Recibir JSON descargable con el resultado

## 🚀 Deploy en Railway

### Modo: Polling vs Webhook

| Modo | Cuándo | Archivo |
|------|--------|---------|
| **Polling** | Desarrollo, <100 msg/día | `telegram_bot.py` + `Procfile.bot` |
| **Webhook** | Producción, >100 msg/día | `telegram_bot_webhook.py` + `Procfile.webhook` |

**Recomendación:** Empieza con polling (más simple), migra a webhook después.

Ver guía completa: `docs/WEBHOOK_GUIDE.md`

---

### 1. Crear el servicio del bot

En tu proyecto Railway:

```bash
# Añadir nuevo servicio desde GitHub
# Seleccionar: KronorCR/tiktok-ai-kit
# Nombre: "telegram-bot"
```

### 2. Configurar variables de entorno

En el servicio `telegram-bot`:

```env
TELEGRAM_BOT_TOKEN=9075636452:AAEVn1d2MDIYqeUXa__o-2pNU_48pREgbI0
API_URL=https://tiktok-ai-kit.railway.app/api
API_KEY=<tu_api_key>
```

**Obtener API_KEY:**
- Busca en las variables del servicio `tiktok-ai-kit-api`
- Copia el valor de `API_KEY`

### 3. Configurar el Procfile

Railway debe usar `Procfile.bot`:

```bash
# En Settings -> Deploy
# Build Command: (vacío)
# Start Command: worker: python telegram_bot.py
```

O renombrar `Procfile.bot` a `Procfile` para que Railway lo detecte automáticamente.

### 4. Deploy

```bash
git add telegram_bot.py Procfile.bot TELEGRAM_BOT_README.md
git commit -m "feat: bot de Telegram completo"
git push origin main
```

Railway desplegará automáticamente.

---

## 📱 Uso del Bot

### Comandos

| Comando | Descripción | Ejemplo |
|---------|-------------|---------|
| `/start` | Iniciar el bot | `/start` |
| `/generar <idea>` | Generar guion de video | `/generar Receta de brownies` |
| `/status <job_id>` | Ver estado de un trabajo | `/status abc12345` |
| `/idioma <es\|en>` | Cambiar idioma | `/idioma en` |
| `/metricas` | Ver estadísticas de la API | `/metricas` |
| `/ayuda` | Ver ayuda detallada | `/ayuda` |

### Flujo típico

```
1. Usuario: /generar Receta de pizza casera

2. Bot: 🎬 Generando tu guion...
        ⏱️ 15-30 segundos

3. Bot: ✅ ¡Listo!
        🎬 Título: "Pizza en 60 segundos 🍕"
        📖 Escenas: 8
        ⏱️ Duración: 45s
        🆔 Job ID: abc12345
        
        [Adjunta JSON descargable]
        
        [Botones: 🌍 Traducir | 🔄 Regenerar]
```

---

## 🛠️ Testing Local

```bash
# 1. Crear .env
cat > .env << EOF
TELEGRAM_BOT_TOKEN=9075636452:AAEVn1d2MDIYqeUXa__o-2pNU_48pREgbI0
API_URL=http://localhost:8000/api
API_KEY=tiktok_dev_key_local
EOF

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Iniciar API local (terminal 1)
python -m src.api.app

# 4. Iniciar bot (terminal 2)
python telegram_bot.py
```

Ahora habla con tu bot en Telegram: [@tu_bot](https://t.me/tu_bot_username)

---

## 🔧 Troubleshooting

### Bot no responde

**Causa:** Variables mal configuradas.

**Solución:**
```bash
# En Railway, verificar logs:
# Settings -> Logs

# Buscar:
# "❌ TELEGRAM_BOT_TOKEN no está configurado"
# "❌ API_KEY no está configurado"
```

### Error "Timeout al comunicarse con la API"

**Causa:** API_URL incorrecta o API caída.

**Solución:**
```bash
# 1. Verificar que la API funciona:
curl https://tiktok-ai-kit.railway.app/api/health

# 2. Verificar API_URL en Railway (sin trailing slash):
# ✅ Correcto: https://tiktok-ai-kit.railway.app/api
# ❌ Incorrecto: https://tiktok-ai-kit.railway.app/api/
```

### Bot se reinicia constantemente

**Causa:** Railway detecta el Procfile incorrecto.

**Solución:**
```bash
# Renombrar Procfile.bot a Procfile
mv Procfile.bot Procfile

# O configurar manualmente en Railway:
# Settings -> Deploy -> Start Command
# worker: python telegram_bot.py
```

### Error "Invalid API Key"

**Causa:** API_KEY no coincide con la de la API.

**Solución:**
1. Ve al servicio `tiktok-ai-kit-api` en Railway
2. Copia el valor de `API_KEY`
3. Pégalo en el servicio `telegram-bot`
4. Redeploy

---

## 🏗️ Arquitectura

```
Usuario en Telegram
       |
       v
  [Bot de Telegram]
       |
       | (HTTP + X-API-Key)
       v
  [API REST]
       |
       v
  [Orquestador LLM]
       |
       v
  [Gemini / Groq / OpenRouter]
```

**Flujo detallado:**

1. Usuario envía `/generar <prompt>` en Telegram
2. Bot llama `POST /api/videos/generate` con el prompt
3. API devuelve `202 Accepted` con `job_id`
4. Bot hace polling cada 5s a `GET /api/videos/{job_id}`
5. Cuando status == "completed", bot envía resultado al usuario
6. Usuario descarga JSON o solicita traducción

---

## 📊 Métricas

El bot usa el endpoint `/metrics/overview` para mostrar:

- Total de requests
- Tasa de éxito
- Tiempo promedio de generación
- Cache hit rate

Ver con `/metricas` en Telegram.

---

## 🔐 Seguridad

- ✅ API Key requerida para todas las llamadas
- ✅ Rate limiting heredado de la API (100 req/día por IP)
- ✅ Timeouts para evitar esperas infinitas
- ✅ Validación de inputs antes de enviar a la API

---

## 🚀 Mejoras Futuras

- [ ] Webhooks en lugar de polling (más eficiente)
- [ ] Soporte para grupos de Telegram
- [ ] Cola de trabajos para múltiples usuarios
- [ ] Notificaciones push cuando el video esté listo
- [ ] Comandos de admin (limpiar cache, rotar keys)

---

## 📝 Notas

- El bot NO genera el video final MP4
- Solo produce el guion/plan (JSON)
- Luego usas ese JSON para producir el video con otro servicio
- Generación toma 15-30 segundos con LLM
- Si se añade generación de imágenes/audio, necesitarás un worker asíncrono (Celery/RQ)
