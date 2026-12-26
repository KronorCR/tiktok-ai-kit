# 🧪 FASE 1: Testing de Endpoints de Sesión

## ✅ Código Implementado

**Commit**: `cc7ea5c`  
**Endpoints**: 5 (create, get, update, list, delete)  
**Estado**: Listo para testing  

---

## 🚀 Iniciar FastAPI

```powershell
# En C:\ProyectoTikTok
.\.venv\Scripts\uvicorn backend.main:app --reload --port 8000
```

**Mantén esta terminal abierta** durante todo el testing.

---

## 📋 Testing con cURL (PowerShell)

### **1. Crear Sesión**

```powershell
curl -X POST http://localhost:8000/api/session/create `
  -H "Content-Type: application/json" `
  -d '{"modo": "nueva_historia", "idioma": "es", "duracion_s": 72}'
```

**Respuesta esperada**:
```json
{
  "session_id": "abc123def456",
  "proyecto": {
    "session_id": "abc123def456",
    "modo": "nueva_historia",
    "idioma": "es",
    "duracion_s": 72,
    "num_partes": 1,
    ...
  },
  "created_at": "2024-12-25T20:30:00",
  "updated_at": "2024-12-25T20:30:00"
}
```

**Guarda el `session_id`** para los siguientes tests.

---

### **2. Obtener Sesión**

```powershell
# Reemplaza SESSION_ID con el que obtuviste arriba
curl http://localhost:8000/api/session/SESSION_ID
```

**Respuesta esperada**: Mismo JSON que al crear.

---

### **3. Listar Sesiones**

```powershell
curl http://localhost:8000/api/sessions/list
```

**Respuesta esperada**:
```json
{
  "total": 1,
  "sesiones": [
    {
      "session_id": "abc123def456",
      "modo": "nueva_historia",
      "paso_actual": "inicio",
      "created_at": "2024-12-25T20:30:00",
      "updated_at": "2024-12-25T20:30:00"
    }
  ]
}
```

---

### **4. Actualizar Sesión**

```powershell
# Crear archivo JSON temporal con proyecto actualizado
# (En la práctica, el frontend enviará el proyecto completo)

# Ejemplo simple:
curl -X PUT http://localhost:8000/api/session/update `
  -H "Content-Type: application/json" `
  -d '{
    "session_id": "SESSION_ID",
    "proyecto": {
      "session_id": "SESSION_ID",
      "modo": "nueva_historia",
      "idioma": "es",
      "duracion_s": 90,
      "num_partes": 2,
      "paso_actual": "estilo"
    }
  }'
```

**Respuesta esperada**:
```json
{
  "status": "ok",
  "session_id": "SESSION_ID",
  "updated_at": "2024-12-25T20:35:00"
}
```

---

### **5. Eliminar Sesión**

```powershell
curl -X DELETE http://localhost:8000/api/session/SESSION_ID
```

**Respuesta esperada**: Sin contenido (204 No Content)

---

## 📸 Testing con Swagger UI (Recomendado)

Más fácil que cURL:

1. **Abre**: http://localhost:8000/api/docs

2. **Verás 6 endpoints**:
   - `GET /health`
   - `POST /api/session/create`
   - `GET /api/session/{session_id}`
   - `PUT /api/session/update`
   - `GET /api/sessions/list`
   - `DELETE /api/session/{session_id}`

3. **Testing paso a paso**:

#### **Paso 1: POST /api/session/create**
   - Clic en endpoint → "Try it out"
   - Dejar JSON por defecto o modificar
   - Clic "Execute"
   - **Copiar el `session_id` de la respuesta**

#### **Paso 2: GET /api/session/{session_id}**
   - Clic en endpoint → "Try it out"
   - Pegar `session_id` copiado
   - Clic "Execute"
   - Verificar que retorna el proyecto

#### **Paso 3: GET /api/sessions/list**
   - Clic en endpoint → "Try it out" → "Execute"
   - Verificar que lista la sesión creada

#### **Paso 4: PUT /api/session/update**
   - Clic en endpoint → "Try it out"
   - Modificar JSON (cambiar `duracion_s` a 90)
   - Clic "Execute"
   - Verificar respuesta "ok"

#### **Paso 5: DELETE /api/session/{session_id}**
   - Clic en endpoint → "Try it out"
   - Pegar `session_id`
   - Clic "Execute"
   - Verificar respuesta 204

---

## ✅ Checklist de Validación

```
[ ] FastAPI inicia sin errores
[ ] Swagger UI carga (http://localhost:8000/api/docs)
[ ] POST /api/session/create retorna session_id válido
[ ] GET /api/session/{id} retorna proyecto completo
[ ] GET /api/sessions/list muestra sesiones
[ ] PUT /api/session/update actualiza correctamente
[ ] DELETE /api/session/{id} elimina sesión
[ ] Archivo JSON se crea en data/sessions/
[ ] Archivo JSON se actualiza al hacer PUT
[ ] Archivo JSON se elimina al hacer DELETE
[ ] No hay errores en consola de uvicorn
```

---

## 🔍 Verificación Filesystem

```powershell
# Ver sesiones guardadas
Get-ChildItem data\sessions\

# Ver contenido de una sesión
Get-Content data\sessions\SESSION_ID.json | ConvertFrom-Json | ConvertTo-Json
```

---

## 🚨 Errores Comunes

### **Error 1: ModuleNotFoundError: No module named 'constants'**

**Causa**: `backend/services/session_store.py` no encuentra `src/constants.py`

**Solución**: Ya está manejado con `sys.path.insert(0, ...)` en el código

### **Error 2: 404 Not Found al hacer GET**

**Causa**: Session ID incorrecto o sesión no existe

**Solución**: Verificar que copiaste el `session_id` correctamente del POST

### **Error 3: Archivo no se crea en data/sessions/**

**Causa**: Permisos o carpeta no existe

**Solución**:
```powershell
# Crear carpeta manualmente
New-Item -ItemType Directory -Force -Path data\sessions
```

---

## 🎯 Criterios de Éxito FASE 1

**FASE 1 está al 100% si**:
- ✅ Todos los checks arriba marcados
- ✅ Puedes crear, leer, actualizar y eliminar sesiones
- ✅ Archivos JSON se crean/actualizan/eliminan correctamente
- ✅ No hay errores en consola
- ✅ Swagger UI muestra todos los endpoints

---

## 📊 Resultado Esperado

**Si todo funciona**:
```
✅ FASE 1 validada exitosamente
→ Proceder a FASE 2 (Frontend Paso 0)
```

**Si hay errores**:
```
❌ Reportar error específico
→ Corrección
→ Re-testing
```

---

**Comando principal**:
```powershell
.\.venv\Scripts\uvicorn backend.main:app --reload --port 8000
```

**URL Swagger**: http://localhost:8000/api/docs

---

**Próximo paso**: Usuario ejecuta testing y reporta resultado
