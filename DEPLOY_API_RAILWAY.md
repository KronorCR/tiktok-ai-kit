# 🚂 Deploy de la API en Railway - Guía Rápida

## 📋 Situación Actual

```
✅ Streamlit desplegado: https://tiktok-ai-kit.railway.app
❌ API REST no desplegada (causa del error 404)
✅ Bot de Telegram funcionando localmente
```

---

## 🎯 Objetivo

Crear un **segundo servicio** en Railway solo para la API.

---

## 🚀 Pasos

### 1. Acceder a Railway

1. Ve a: https://railway.app
2. Entra a tu proyecto: **tiktok-ai-kit**

---

### 2. Crear Nuevo Servicio para la API

**Opción A: Desde el mismo repo (recomendado)**

1. Click en **+ New**
2. Selecciona **GitHub Repo**
3. Busca `KronorCR/tiktok-ai-kit` (el mismo repo)
4. Railway preguntará:
   ```
   ⚠️ Este repo ya está conectado a otro servicio.
      ¿Crear otro servicio desde el mismo repo?
   ```
5. Click **Yes, create new service**

**Opción B: Desde cero**

1. Click **+ New Service**
2. **GitHub Repo** → `tiktok-ai-kit`
3. Confirmar

---

### 3. Configurar el Servicio

#### 3.1 Renombrar Servicio

1. Click en el nombre del servicio (arriba izquierda)
2. Renombrar a: `tiktok-ai-kit-api`

#### 3.2 Configurar Start Command

Railway debe usar el Procfile correcto:

**Opción 1: Usar Procfile.api** (recomendado)

1. Ve a **Settings** → **Deploy**
2. En **Custom Start Command**, pegar:
   ```bash
   gunicorn src.api.app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 300
   ```

**Opción 2: Renombrar en el repo**

```bash
# Localmente
cd C:\ProyectoTikTok
cp Procfile.api Procfile
git add Procfile
git commit -m "chore: usar Procfile para API"
git push origin main
```

#### 3.3 Configurar Variables de Entorno

Ve a **Variables** y añade **TODAS** estas:

| Variable | Valor | Dónde Obtenerlo |
|----------|-------|-----------------|
| `GEMINI_API_KEY` | `AIza...` | Google AI Studio |
| `COHERE_API_KEY` | `...` | Cohere Dashboard |
| `DEEPSEEK_API_KEY` | `...` | DeepSeek |
| `GROQ_API_KEY` | `...` | Groq Console |
| `OPENROUTER_API_KEY` | `...` | OpenRouter |
| `R2_ACCOUNT_ID` | `...` | Cloudflare R2 |
| `R2_ACCESS_KEY_ID` | `...` | Cloudflare R2 |
| `R2_SECRET_ACCESS_KEY` | `...` | Cloudflare R2 |
| `R2_BUCKET_NAME` | `...` | Cloudflare R2 |
| `TURSO_DATABASE_URL` | `...` | Turso |
| `TURSO_AUTH_TOKEN` | `...` | Turso |

**Copiar desde el servicio Streamlit:**

1. Ve al servicio `tiktok-ai-kit` (Streamlit)
2. Pestaña **Variables**
3. Copia **todas** las variables
4. Pégalas en `tiktok-ai-kit-api`

**Variables adicionales solo para la API:**

```env
# API Key para autenticación del bot
API_KEY=tiktok_prod_key_$(date +%s)

# Flask environment
FLASK_ENV=production

# Rate limiting
RATE_LIMIT_ENABLED=true
```

---

### 4. Deploy

1. Railway desplegará automáticamente
2. Espera 2-3 minutos
3. Ve a **Logs** para ver el progreso

**Logs esperados:**
```
[INFO] Starting gunicorn
[INFO] Listening at: http://0.0.0.0:XXXX
[INFO] Using worker: sync
[INFO] Booting worker with pid: XXX
```

---

### 5. Verificar que Funciona

#### 5.1 Obtener URL del Servicio

1. Ve a **Settings** → **Networking** → **Public Networking**
2. Copia la URL generada:
   ```
   https://tiktok-ai-kit-api-production-abc.up.railway.app
   ```

#### 5.2 Probar Health Check

```powershell
# En tu terminal
curl https://tiktok-ai-kit-api-production-abc.up.railway.app/api/health
```

**Respuesta esperada:**
```json
{
  "status": "healthy",
  "timestamp": "2026-12-18T06:45:30Z"
}
```

#### 5.3 Probar Autenticación

```powershell
# Sin API Key (debe fallar)
curl https://tiktok-ai-kit-api-production-abc.up.railway.app/api/videos

# Con API Key (debe funcionar)
curl -H "X-API-Key: <TU_API_KEY>" https://tiktok-ai-kit-api-production-abc.up.railway.app/api/videos
```

---

### 6. Actualizar el Bot de Telegram

Una vez que la API funcione, actualiza el bot:

#### 6.1 Actualizar `.env` Local

```env
# C:\ProyectoTikTok\.env
API_URL=https://tiktok-ai-kit-api-production-abc.up.railway.app/api
API_KEY=<copiar desde Railway>
```

#### 6.2 Reiniciar Bot Local

```powershell
# Detener bot actual
Stop-Process -Name python -Force

# Iniciar con nueva config
.\iniciar_bot.ps1
```

#### 6.3 Probar en Telegram

```
/generar Receta de brownies
```

**Debe funcionar ahora** (15-30s de espera).

---

## 🔧 Troubleshooting

### Error "Module not found"

**Causa:** Faltan dependencias en Railway.

**Solución:** Verifica `requirements.txt`:

```bash
# Debe incluir:
flask==3.1.0
gunicorn==23.0.0
google-genai==3.7.0
# ... etc
```

### Error "Application failed to start"

**Causa:** Variables de entorno faltantes.

**Solución:** Verifica que copiaste TODAS las variables del servicio Streamlit.

### API responde 500

**Causa:** Error en la app Flask.

**Solución:** Ve a **Logs** y busca el traceback.

Comunes:
- Base de datos no conecta (revisar `TURSO_*`)
- LLM API key inválida (revisar `GEMINI_API_KEY`)

### Bot sigue dando 404

**Causa 1:** URL incorrecta en `.env`

**Solución:** Debe terminar en `/api`:
```
✅ https://...railway.app/api
❌ https://...railway.app
❌ https://...railway.app/api/
```

**Causa 2:** API no expuesta públicamente.

**Solución:** Ve a Railway → `tiktok-ai-kit-api` → **Settings** → **Networking** → Activar **Public Networking**.

---

## 📊 Arquitectura Final

Después del deploy:

```
Usuario en Telegram
       |
       v
  [Bot Local] ← puede deploparse después
       |
       | HTTPS + X-API-Key
       v
  [API Railway] ← tiktok-ai-kit-api-production-abc.railway.app/api
       |
       v
  [Orquestador LLM]
       |
       v
  [Gemini / Groq / etc.]
```

**Dos servicios separados en Railway:**
1. `tiktok-ai-kit` → Streamlit Dashboard
2. `tiktok-ai-kit-api` → API REST (nuevo)

---

## ✅ Checklist

- [ ] Servicio `tiktok-ai-kit-api` creado
- [ ] Renombrado correctamente
- [ ] Start command configurado (`gunicorn src.api.app:app...`)
- [ ] Variables de entorno copiadas (11+ variables)
- [ ] Deploy completado sin errores
- [ ] Health check funciona (`/api/health`)
- [ ] Autenticación funciona (`X-API-Key` requerido)
- [ ] `.env` local actualizado con nueva URL
- [ ] Bot reiniciado
- [ ] `/generar` funciona en Telegram

---

## 🚀 Siguiente Paso: Deploy del Bot en Railway

Una vez que la API funcione, puedes desplegar el bot también:

Ver: `docs/RAILWAY_BOT_DEPLOY.md`
