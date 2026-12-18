# 🚂 Deploy del Bot de Telegram en Railway

Guía paso a paso para desplegar el bot en Railway junto con la API.

## 📋 Pre-requisitos

- ✅ API REST ya desplegada en Railway
- ✅ Token del bot obtenido de [@BotFather](https://t.me/BotFather)
- ✅ Código del bot en el repo (`telegram_bot.py`)

---

## 🏗️ Arquitectura en Railway

Tendrás **3 servicios** en un proyecto:

```
Proyecto: tiktok-ai-kit
├── tiktok-ai-kit-api (web)      # API REST
├── tiktok-ai-kit-dash (web)     # Streamlit Dashboard
└── telegram-bot (worker)         # Bot de Telegram ← NUEVO
```

---

## 🚀 Paso a Paso

### 1. Crear el Bot en Telegram

Si no lo has hecho:

1. Abre Telegram y busca [@BotFather](https://t.me/BotFather)
2. Envía `/newbot`
3. Nombre: `TikTok AI Kit Bot`
4. Username: `tiktok_aikit_bot` (debe terminar en `bot`)
5. Copia el token: `9075636452:AAEVn1d2MDIYqeUXa__o-2pNU_48pREgbI0`

---

### 2. Configurar el Proyecto en Railway

#### Opción A: Desde el mismo repo (recomendado)

1. Ve a tu proyecto en Railway
2. Click en **+ New**
3. Selecciona **GitHub Repo**
4. Elige `KronorCR/tiktok-ai-kit`
5. Railway detectará el repo (ya lo tienes conectado)

Railway mostrará:
```
⚠️ Este repo ya está conectado a otro servicio.
   ¿Crear otro servicio desde el mismo repo?
```

✅ Click en **Yes, create new service**

#### Opción B: Desde el dashboard

1. En tu proyecto Railway, click **+ New Service**
2. Selecciona **GitHub Repo**
3. Busca `tiktok-ai-kit`
4. Confirma crear otro servicio

---

### 3. Configurar el Servicio del Bot

Una vez creado el servicio:

#### 3.1 Renombrar servicio

- Click en el nombre del servicio (arriba a la izquierda)
- Renombrar a: `telegram-bot`

#### 3.2 Configurar Variables de Entorno

Ve a **Variables** y añade:

| Variable | Valor | Dónde obtenerlo |
|----------|-------|-----------------|
| `TELEGRAM_BOT_TOKEN` | `9075636452:AAE...` | @BotFather en Telegram |
| `API_URL` | `https://tiktok-ai-kit.railway.app/api` | URL del servicio API (sin `/`) |
| `API_KEY` | `tiktok_...` | Variables del servicio `tiktok-ai-kit-api` |

**Obtener API_URL:**
1. Ve al servicio `tiktok-ai-kit-api`
2. Pestaña **Settings** → **Domains**
3. Copia la URL (ej: `https://tiktok-ai-kit.up.railway.app`)
4. Añade `/api` al final: `https://tiktok-ai-kit.up.railway.app/api`

**Obtener API_KEY:**
1. Ve al servicio `tiktok-ai-kit-api`
2. Pestaña **Variables**
3. Copia el valor de `API_KEY`

#### 3.3 Configurar el Start Command

Railway debe ejecutar el bot como worker, no como web:

**Opción 1: Crear Procfile** (recomendado)

Renombrar `Procfile.bot` a `Procfile`:

```bash
# En tu máquina local
cd C:\ProyectoTikTok
mv Procfile.bot Procfile

git add Procfile
git commit -m "chore: configurar Procfile para bot"
git push origin main
```

**Opción 2: Start Command manual**

1. Ve a **Settings** → **Deploy**
2. En **Start Command**, escribe:
   ```bash
   python telegram_bot.py
   ```
3. Click **Save**

#### 3.4 Configurar Health Check

El bot es un worker, no un servidor web:

1. **Settings** → **Deploy**
2. **Health Check**: desactiva (el bot no expone puerto HTTP)
3. **Restart Policy**: `always` (para que se reinicie si falla)

---

### 4. Deploy

Una vez configurado:

1. Railway desplegará automáticamente
2. Ve a **Logs** para ver el progreso
3. Espera el mensaje:
   ```
   ✅ Bot iniciado. Presiona Ctrl+C para detener.
   ```

Si ves errores, revisa la sección **Troubleshooting** abajo.

---

## ✅ Verificar que Funciona

### 1. Test desde Telegram

1. Busca tu bot: `@tiktok_aikit_bot`
2. Envía `/start`
3. Deberías recibir:
   ```
   🎬 TikTok AI Kit Bot
   
   Genera guiones de video TikTok con IA.
   
   Comandos:
   /generar <idea> - Generar guion
   ...
   ```

### 2. Test de generación

Envía:
```
/generar Receta rápida de brownies
```

El bot debe:
1. Responder "🎬 Generando..." (inmediato)
2. Después de 15-30s, enviar el resultado
3. Adjuntar un JSON descargable

---

## 🔧 Troubleshooting

### Bot no responde en Telegram

**Causa:** Variables mal configuradas.

**Solución:**

1. Ve a Railway → `telegram-bot` → **Logs**
2. Busca:
   ```
   ❌ TELEGRAM_BOT_TOKEN no está configurado
   ```
3. Ve a **Variables** y verifica que:
   - `TELEGRAM_BOT_TOKEN` existe
   - No tiene espacios al inicio/final
   - Es el token completo de @BotFather

### Error "Timeout al comunicarse con la API"

**Causa:** `API_URL` incorrecta o API caída.

**Solución:**

1. Verifica la API:
   ```bash
   curl https://tiktok-ai-kit.railway.app/api/health
   ```
   
   Debe devolver:
   ```json
   {"status": "healthy", "timestamp": "..."}
   ```

2. Verifica `API_URL` en Railway:
   - ✅ Correcto: `https://tiktok-ai-kit.railway.app/api`
   - ❌ Incorrecto: `https://tiktok-ai-kit.railway.app/api/`
   - ❌ Incorrecto: `https://tiktok-ai-kit.railway.app`

### Error "Invalid API Key"

**Causa:** `API_KEY` no coincide entre bot y API.

**Solución:**

1. Ve a `tiktok-ai-kit-api` → **Variables** → Copia `API_KEY`
2. Ve a `telegram-bot` → **Variables** → Pega el mismo valor
3. Railway redesplegará automáticamente

### Bot se reinicia constantemente

**Causa 1:** Health check activado (no debe estarlo para workers).

**Solución:**
1. `telegram-bot` → **Settings** → **Deploy**
2. Desactiva **Health Check**

**Causa 2:** Procfile incorrecto.

**Solución:**
```bash
# Verificar contenido del Procfile
cat Procfile

# Debe ser:
worker: python telegram_bot.py

# NO debe ser:
web: python telegram_bot.py
```

### Logs muestran "No module named 'telegram'"

**Causa:** `python-telegram-bot` no instalado.

**Solución:**

Verifica `requirements.txt`:
```txt
python-telegram-bot==21.10
```

Si falta, añádelo:
```bash
echo "python-telegram-bot==21.10" >> requirements.txt
git add requirements.txt
git commit -m "chore: añadir python-telegram-bot"
git push origin main
```

---

## 🌐 Configuración de Dominio (Opcional)

Si quieres un dominio custom para la API:

1. `tiktok-ai-kit-api` → **Settings** → **Domains**
2. Click **+ Add Custom Domain**
3. Ingresa tu dominio: `api.tudominio.com`
4. Añade el CNAME en tu DNS:
   ```
   CNAME api.tudominio.com -> <railway-url>
   ```
5. Espera propagación (5-30 min)
6. Actualiza `API_URL` en el bot:
   ```
   API_URL=https://api.tudominio.com/api
   ```

---

## 📊 Monitoreo

### Ver logs del bot

```bash
# Opción 1: Railway Dashboard
telegram-bot → Logs

# Opción 2: Railway CLI
railway logs --service telegram-bot --follow
```

### Métricas útiles

Desde Telegram, envía:
```
/metricas
```

Verás:
- Total de requests
- Tasa de éxito
- Tiempo promedio
- Cache hit rate

---

## 💰 Costos

El bot consume **muy pocos recursos**:

| Recurso | Uso | Costo |
|---------|-----|-------|
| RAM | ~100 MB | Gratis (Railway: 512MB/servicio) |
| CPU | <5% | Gratis |
| Red | Polling ligero | Gratis |

**Total:** Gratis dentro del tier de Railway.

---

## 🔄 Actualizar el Bot

```bash
# 1. Hacer cambios en telegram_bot.py

# 2. Commit y push
git add telegram_bot.py
git commit -m "feat: nueva función X"
git push origin main

# 3. Railway redesplegará automáticamente
# Ver progreso en: telegram-bot → Logs
```

---

## 🚀 Siguiente Paso: Webhooks

Para producción, considera usar **webhooks** en lugar de **polling**:

**Ventajas:**
- ✅ Más eficiente (no polling constante)
- ✅ Respuesta instantánea
- ✅ Menor uso de CPU

**Cómo:**

1. El bot expone un endpoint: `POST /webhook`
2. Telegram envía updates a ese endpoint
3. Railway expone el bot como `web` en lugar de `worker`

Guía: `docs/TELEGRAM_WEBHOOKS.md` (crear si es necesario)

---

## 📝 Checklist de Deploy

- [ ] Token de @BotFather obtenido
- [ ] API REST funcionando en Railway
- [ ] `telegram_bot.py` en el repo
- [ ] `Procfile` configurado
- [ ] Variables de entorno añadidas
- [ ] Health check desactivado
- [ ] Logs muestran "✅ Bot iniciado"
- [ ] `/start` responde en Telegram
- [ ] `/generar` funciona correctamente

✅ Si todos los items están marcados, el bot está listo.
