# 🧪 FASE 0: Instrucciones de Validación

## ✅ Estado Actual

**FASE 0 COMPLETADA** - Código implementado y commiteado  
**Rama**: `feature/fastapi-v2`  
**Commits**: 
- `991b868` - Setup inicial
- `3776efb` - Documentación

**Pendiente**: Validación manual local (usuario)

---

## 🚀 Cómo Validar (5 minutos)

### **Paso 1: Iniciar FastAPI**

Abre una terminal PowerShell en `C:\ProyectoTikTok` y ejecuta:

```powershell
# Activar entorno virtual (si no está activo)
.\.venv\Scripts\Activate.ps1

# Iniciar FastAPI
uvicorn backend.main:app --reload --port 8000
```

**Debes ver**:
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

**Si hay error**: Reporta el mensaje exacto y NO continues a FASE 1.

---

### **Paso 2: Verificar Frontend**

Abre tu navegador en: **http://localhost:8000**

**Debes ver**:
```
🎬 TikTok Historia Generator V2
FastAPI + HTML/CSS/JS - Versión en desarrollo

[Test API Connection]
```

**Si NO aparece**: 
- Abre F12 → Console
- Reporta errores
- NO continues a FASE 1

---

### **Paso 3: Probar API**

#### **3a. Health Check**

Abre: **http://localhost:8000/health**

**Debes ver**:
```json
{
  "status": "ok",
  "version": "2.0.0"
}
```

#### **3b. Swagger UI**

Abre: **http://localhost:8000/api/docs**

**Debes ver**:
- Interfaz Swagger UI
- Endpoint `GET /health`
- Puedes hacer clic en "Try it out" → "Execute"
- Response body: `{"status": "ok", "version": "2.0.0"}`

#### **3c. Test desde Frontend**

Vuelve a: **http://localhost:8000**

Haz clic en el botón **"Test API Connection"**

**Debes ver** (debajo del botón):
```json
{
  "status": "ok",
  "version": "2.0.0"
}
```

---

## ✅ Checklist de Validación

Marca cada item:

```
[ ] uvicorn inicia sin errores
[ ] http://localhost:8000 muestra frontend
[ ] http://localhost:8000/health retorna {"status": "ok"}
[ ] http://localhost:8000/api/docs muestra Swagger UI
[ ] Botón "Test API Connection" funciona
[ ] Consola navegador (F12) sin errores rojos
[ ] Consola uvicorn sin errores
```

---

## 🎯 Criterio de Éxito

**FASE 0 está al 100% si**:
- ✅ Todos los checks arriba marcados
- ✅ No hay errores en ninguna consola
- ✅ Frontend carga en <1 segundo
- ✅ API responde correctamente

---

## 🚨 Si Encuentras Errores

### **Error común 1: ModuleNotFoundError**
```
ModuleNotFoundError: No module named 'fastapi'
```

**Solución**:
```powershell
.\.venv\Scripts\pip install fastapi uvicorn[standard] python-multipart aiosqlite
```

### **Error común 2: Puerto en uso**
```
Error: [Errno 10048] address already in use
```

**Solución**:
```powershell
# Usar puerto diferente
uvicorn backend.main:app --reload --port 8001
# Luego abre http://localhost:8001
```

### **Error común 3: FileNotFoundError frontend**
```
FileNotFoundError: [Errno 2] No such file or directory: 'frontend/index.html'
```

**Solución**:
```powershell
# Verificar que estás en la raíz del proyecto
pwd
# Debe mostrar: C:\ProyectoTikTok

# Si no, cambia:
cd C:\ProyectoTikTok

# Reintentar
uvicorn backend.main:app --reload --port 8000
```

---

## 📸 Capturas Esperadas

### **Consola uvicorn (correcto)**:
```
INFO:     Will watch for changes in these directories: ['C:\\ProyectoTikTok']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [12345] using WatchFiles
INFO:     Started server process [12346]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### **Frontend (correcto)**:
```
🎬 TikTok Historia Generator V2

FastAPI + HTML/CSS/JS - Versión en desarrollo

[Test API Connection]  ← Botón azul clickeable

```

### **Swagger UI (correcto)**:
```
TikTok Historia Generator API    2.0.0

REST API para generación de historias TikTok con LLMs

Servers
▼ default
  GET /health  ← Endpoint visible
```

---

## 🎉 ¿Qué Hacer Después?

### **Si TODO funciona (todos los checks ✅)**:

1. **Detén uvicorn** (Ctrl+C en la terminal)

2. **Confirma que FASE 0 está completa**:
   ```
   "FASE 0 OK, proceder a FASE 1"
   ```

3. **Yo inicio FASE 1**:
   - Migrar schemas_v2.py a Pydantic
   - Crear endpoints de sesión
   - Testing con Postman/curl

### **Si HAY errores**:

1. **Reporta el error exacto**:
   - Copia/pega el mensaje de error completo
   - Indica en qué paso falló
   - Captura de pantalla si es posible

2. **YO corrijo el error**:
   - Fix en rama `feature/fastapi-v2`
   - Commit con `fix(fase0): descripción`
   - Push a GitHub

3. **Vuelves a validar**:
   - Después del fix, repites la validación
   - Cuando funcione, procedemos a FASE 1

---

## 📊 Tiempo Estimado

- **Setup inicial**: 1 minuto
- **Verificación endpoints**: 2 minutos
- **Testing manual**: 2 minutos
- **Total**: ~5 minutos

---

## 🎓 Qué Estás Validando

**FASE 0 verifica que**:
1. ✅ FastAPI se instaló correctamente
2. ✅ La estructura de carpetas es correcta
3. ✅ El servidor puede iniciar sin errores
4. ✅ Los archivos estáticos se sirven bien
5. ✅ CORS está configurado (frontend puede llamar API)
6. ✅ Health check funciona (base para próximos endpoints)

**NO estás validando todavía**:
- ❌ Endpoints de sesión (FASE 1)
- ❌ Lógica de negocio (FASE 1-6)
- ❌ Slider fluido (FASE 2)
- ❌ Integración LLM (FASE 3+)

**FASE 0 es solo el "hello world" funcional.**

---

## 🔄 Resumen Visual

```
┌─────────────────────────────────────────┐
│  FASE 0: Setup                          │
│  ✅ Código implementado                 │
│  ⏳ Validación manual PENDIENTE         │
└─────────────────────────────────────────┘
              │
              ↓ Usuario valida (5 min)
              │
         ✅ ¿Todo OK?
              │
              ├─ SÍ → Iniciar FASE 1
              │
              └─ NO → Reportar error → Fix → Re-validar
```

---

**Comando principal**:
```powershell
uvicorn backend.main:app --reload --port 8000
```

**URL principal**:
```
http://localhost:8000
```

**Documentación completa**: Ver `FASE_0_COMPLETADA.md`

---

**Estado**: ⏳ Esperando validación manual del usuario  
**Próximo paso**: Usuario ejecuta validación y reporta resultado
