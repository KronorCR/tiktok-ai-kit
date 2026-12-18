# 🪟 Testing en Windows (sin Python global)

Tu máquina no tiene Python en el PATH, pero puedes usar el Python de Kiro Crew.

---

## ✅ Estado Actual

```
✅ Token de Telegram válido
✅ Bot: @tiktok_aikit_bot
✅ Sin webhook configurado (polling disponible)
⚠️  API no corriendo localmente (normal)
```

---

## 🚀 Iniciar el Bot

### Opción 1: Script PowerShell (recomendado)

```powershell
# En PowerShell:
cd C:\ProyectoTikTok
.\iniciar_bot.ps1
```

### Opción 2: Comando directo

```powershell
$env:PYTHON = "C:\Users\danie\AppData\Local\Programs\KiroCrew\resources\backend-dist\kirocrew-backend\python.exe"
& $env:PYTHON telegram_bot.py
```

---

## 🧪 Testing

**Test completo (con API):**
```powershell
$env:PYTHON = "C:\Users\danie\AppData\Local\Programs\KiroCrew\resources\backend-dist\kirocrew-backend\python.exe"
& $env:PYTHON test_telegram_bot.py
```

**Test solo bot (sin API):**
```powershell
$env:PYTHON = "C:\Users\danie\AppData\Local\Programs\KiroCrew\resources\backend-dist\kirocrew-backend\python.exe"
& $env:PYTHON test_bot_only.py
```

---

## ⚙️ Configuración

**Variables necesarias** (ya configuradas en `.env`):

- `TELEGRAM_BOT_TOKEN` ✅ - Token de @BotFather
- `API_URL` ✅ - URL de la API (Railway)
- `API_KEY` ⚠️ - Key de desarrollo (cambiar en Railway)

---

## 🎯 Usar el Bot

1. **Abrir Telegram**
2. **Buscar:** `@tiktok_aikit_bot`
3. **Enviar:** `/start`
4. **Probar:** `/generar Receta de brownies`

**Comportamiento esperado:**

Si la API de Railway está corriendo:
- ✅ Genera el guion en 15-30s
- ✅ Envía JSON descargable

Si la API NO está corriendo:
- ❌ Error "Timeout al comunicarse con la API"
- 💡 Normal si Railway duerme el servicio

---

## 🔧 Solucionar "API no responde"

**Causa:** Railway durmió el servicio (Hobby plan).

**Solución:**

1. **Despertar la API:**
   ```powershell
   curl https://tiktok-ai-kit.railway.app/api/health
   ```

2. **Esperar 5-10 segundos** (cold start)

3. **Reintentar en Telegram:**
   ```
   /generar Receta de brownies
   ```

---

## 📊 Logs del Bot

Mientras corre, verás:

```
🚀 Iniciando bot...
📡 API URL: https://tiktok-ai-kit.railway.app/api
🔄 Modo: POLLING
   (Para webhooks, configura WEBHOOK_URL)
✅ Bot iniciado. Presiona Ctrl+C para detener.
```

Cada mensaje aparecerá:
```
INFO - Update 123456789 received
INFO - User 12345 sent: /generar Receta de pizza
```

---

## 🛑 Detener el Bot

Presiona **Ctrl+C** en la terminal.

---

## 🚀 Deploy a Railway

Cuando esté listo:

```powershell
# 1. Commit
git add telegram_bot.py Procfile.bot .env.example test_bot_only.py
git commit -m "feat: bot de Telegram funcional"
git push origin main

# 2. En Railway:
#    - Crear servicio "telegram-bot"
#    - Añadir variables (copiar desde .env)
#    - Deploy automático
```

Ver: `docs/RAILWAY_BOT_DEPLOY.md`

---

## 💡 Notas

- Python de Kiro: `C:\Users\danie\AppData\Local\Programs\KiroCrew\resources\backend-dist\kirocrew-backend\python.exe`
- Dependencias instaladas: `python-telegram-bot`, `requests`, `python-dotenv`
- El bot usa **polling** (consulta cada 0.5s)
- Para **webhooks**, deploy en Railway primero

---

## ✅ Checklist

- [x] Token de Telegram válido
- [x] Variables en `.env`
- [x] Dependencias instaladas
- [x] Test del bot pasa
- [ ] API corriendo (opcional para testing local)
- [ ] Bot iniciado en terminal
- [ ] Probado en Telegram

**¿Todo listo?** Ejecuta `.\iniciar_bot.ps1`
