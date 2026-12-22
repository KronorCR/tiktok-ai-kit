# 🔧 Debug: Bot de Telegram No Responde

## Problema
Bot configurado pero no responde en Telegram.

## Diagnóstico Paso a Paso

### ✅ 1. Verificar Servicio Existe

Railway Dashboard → ¿Ves servicio llamado "bot-telegram" o "bot"?

- ✅ SÍ → Ve al Paso 2
- ❌ NO → Ve al Paso 1.1

#### Paso 1.1: Crear Servicio Bot

1. Railway → **"+ New"** → **"Empty Service"**
2. **Name:** `bot-telegram`
3. **Source:** Conectar al repo `tiktok-ai-kit`
4. **Branch:** `master`
5. **Deploy**

---

### ✅ 2. Verificar Start Command

Railway → bot-telegram → Settings → **Start Command:**

**Debe decir:**
```
python bot_telegram.py
```

**O estar vacío** (si el servicio se llama exactamente `bot` o `bot-telegram`, Railway usará `Procfile.bot`)

**Si dice otra cosa o está mal configurado:**
- Cambiar a: `python bot_telegram.py`
- Save → Esperar redespliegue

---

### ✅ 3. Verificar Variables Configuradas

Railway → bot-telegram → **Variables:**

**Debe tener estas 4 variables:**
```
TELEGRAM_BOT_TOKEN=<tu_token_de_@BotFather>
API_URL=https://comfortable-nurturing-production-0bcee443.up.railway.app/api
API_KEY=tiktok_ztNJ1WvzXpSadzB4LHriQsFrwJjjNEkysAdvy60FRBQ
LOG_LEVEL=INFO
```

**Falta alguna?**
- Click **"+ New Variable"**
- Pegar las que falten
- Save → Esperar redespliegue

---

### ✅ 4. Verificar Logs del Despliegue

Railway → bot-telegram → Deployments → Click en el deployment activo → **Logs**

**Debe mostrar:**
```
Bot iniciado en modo polling
Esperando comandos: /start, /generar
```

**Si muestra errores, busca:**

#### Error 1: "No module named 'telegram'"
```
ModuleNotFoundError: No module named 'telegram'
```
**Solución:** 
- Settings → Build Command: `pip install -r requirements.txt`
- Redesplegar

#### Error 2: "TELEGRAM_BOT_TOKEN no configurado"
```
❌ TELEGRAM_BOT_TOKEN no configurado
```
**Solución:**
- Verificar Variables (Paso 3)
- Asegurarse que la variable se llame exactamente `TELEGRAM_BOT_TOKEN`

#### Error 3: "Unauthorized"
```
telegram.error.Unauthorized: 401 Unauthorized
```
**Solución:**
- El token es inválido
- Ir a @BotFather → `/mybots` → Seleccionar bot → "API Token"
- Copiar el token nuevo
- Railway → Variables → Reemplazar `TELEGRAM_BOT_TOKEN`

#### Error 4: "Connection refused"
```
ConnectionError: Connection refused
```
**Solución:**
- El servicio API no está corriendo
- Verificar que el servicio "api" esté desplegado y healthy

---

### ✅ 5. Verificar Token es Válido

**En Telegram:**
1. Buscar `@BotFather`
2. Enviar: `/mybots`
3. Seleccionar tu bot
4. Debe aparecer como **activo**

**Si aparece "revoked" o "deleted":**
- Crear nuevo bot: `/newbot`
- Copiar el nuevo token
- Actualizar en Railway Variables

---

### ✅ 6. Probar el Bot

**En Telegram:**
1. Buscar tu bot (el nombre que pusiste en @BotFather)
2. Click "Start" o enviar: `/start`

**Resultado esperado:**
```
👋 ¡Hola [tu nombre]!

🎬 Soy el bot de TikTok AI Kit...

Comandos disponibles:
/generar - Generar nuevo guion viral
/help - Ver ayuda detallada
```

**Si NO responde:**
- Ver Logs de Railway (Paso 4)
- Verificar que el deployment dice "Success" (no "Failed" o "Building")

---

## 🔍 Checklist Completo

Marca cada item que hayas verificado:

- [ ] Servicio bot-telegram existe en Railway
- [ ] Start Command es `python bot_telegram.py` o está vacío
- [ ] Variable `TELEGRAM_BOT_TOKEN` configurada
- [ ] Variable `API_URL` configurada
- [ ] Variable `API_KEY` configurada  
- [ ] Variable `LOG_LEVEL` configurada
- [ ] Deployment dice "Success" (verde)
- [ ] Logs muestran "Bot iniciado en modo polling"
- [ ] Token es válido en @BotFather
- [ ] Bot responde en Telegram

---

## 🚨 Si Nada Funciona

**Opción nuclear: Recrear servicio desde cero**

1. Railway → bot-telegram → Settings → **Delete Service**
2. Confirmar eliminación
3. Railway → **"+ New"** → **"Empty Service"**
4. Name: `bot`
5. Source: Conectar repo
6. Settings → Start Command: `python bot_telegram.py`
7. Variables → Agregar las 4 variables
8. Deploy
9. Ver logs
10. Probar en Telegram

---

## 📞 Información de Debug

Para pedir ayuda, comparte:
1. Nombre exacto del servicio en Railway
2. Screenshot de Settings → Start Command
3. Screenshot de Variables (censurar valores)
4. Últimas 20 líneas de Logs
5. Resultado de enviar `/start` al bot

---

**Creado:** 22/12/2024  
**Archivo:** bot_telegram.py (correcto)  
**Procfile:** Procfile.bot (correcto)  
**Commit:** 73e8232 (en GitHub)
