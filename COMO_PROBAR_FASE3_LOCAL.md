# 🧪 Cómo Probar FASE 3 en Local - Guía Rápida

## ✅ Estado Actual

- ✅ `.env` configurado con claves API (GROQ, GEMINI)
- ✅ Servidor FastAPI corriendo en `http://localhost:8000`
- ⏳ Probando endpoint `/generar-ideas` con LLM real

---

## 🚀 Opción 1: Swagger UI (Más Fácil)

### Paso 1: Abrir Navegador

```
http://localhost:8000/api/docs
```

### Paso 2: Probar Endpoint

1. **Expandir** `POST /api/historia/generar-ideas`
2. **Click** en "Try it out"
3. **Editar JSON** (o dejar el default):
   ```json
   {
     "estilo_nombre": "ciencia ficcion"
   }
   ```
4. **Click** en "Execute"
5. **Esperar 5-10 segundos** (el navegador mostrará un spinner)
6. **Ver respuesta** abajo en "Response body"

**Resultado esperado:**
```json
{
  "ideas": [
    "Un científico descubre que su laboratorio es una simulación",
    "Dos androides compiten por el último chip cuántico disponible",
    "Una IA debe elegir entre salvar a su creador o liberar a la humanidad"
  ]
}
```

---

## 🚀 Opción 2: PowerShell (Comando Directo)

### Abrir PowerShell y ejecutar:

```powershell
cd c:\ProyectoTikTok

# Test 1: Generar Ideas (rápido, ~5s)
$body = @{
    estilo_nombre = "terror"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/historia/generar-ideas" `
    -Method POST `
    -Body $body `
    -ContentType "application/json"
```

**Resultado esperado:**
```
ideas
-----
{Un psiquiatra descubre que todos sus pacientes son sus personalidades alternas, Un espejo antiguo...}
```

---

## 🧪 Opción 3: Script Python Local (Ya Creado)

```powershell
cd c:\ProyectoTikTok
.\.venv\Scripts\python test_endpoint_local.py
```

Este script:
- ✅ Verifica imports
- ✅ Verifica claves API
- ✅ Llama directamente a `_generar_3_ideas()`
- ✅ Muestra las ideas generadas

---

## 📊 Qué Esperar

### Latencias

| Endpoint | Tiempo Aprox. | Provider |
|----------|---------------|----------|
| `/generar-ideas` | 2-10s | Groq |
| `/expandir-idea` | 5-15s | Gemini |
| `/generar-versiones` | 15-40s | Groq + Gemini |

### Consumo de Tokens

- **Test 1 endpoint:** ~300-500 tokens (~$0.001 USD)
- **Test 3 endpoints:** ~3000-5000 tokens (~$0.015 USD)

---

## ⚠️ Troubleshooting

### Error 1: "Connection refused"
**Causa:** FastAPI no está corriendo  
**Solución:**
```powershell
cd c:\ProyectoTikTok
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --port 8000
```

### Error 2: HTTP 500 - "todos los providers fallaron"
**Causa:** Claves API inválidas o sin créditos  
**Solución:** Verificar `.env` tiene claves correctas:
```powershell
Get-Content .env | Select-String "GROQ_API_KEY|GEMINI_API_KEY"
```

### Error 3: Timeout / Sin respuesta después de 30s
**Causa:** Groq rate limit (30 req/min gratis)  
**Solución:** Esperar 1 minuto y reintentar

---

## 🎯 Criterios de Éxito FASE 3

Marca cada uno al completarlo:

- [ ] **Endpoint `/generar-ideas` funciona**
  - Retorna 3 ideas diferentes
  - Ideas tienen sentido narrativo (personaje + conflicto)
  - Latencia < 15 segundos

- [ ] **Endpoint `/expandir-idea` funciona**
  - Retorna ficha con `personajes[]` y `planos[]`
  - Personajes tienen `especie` y `descripcion_visual`
  - Total planos ≥ 10 (para 72s)

- [ ] **Endpoint `/generar-versiones` funciona**
  - Retorna 3 versiones distintas
  - Cada versión tiene `angulo`, `titulo`, `gancho` diferentes
  - Latencia < 50 segundos

---

## 📸 Evidencia (Opcional)

Puedes tomar capturas de pantalla de:

1. Swagger UI mostrando respuesta exitosa
2. PowerShell con JSON de respuesta
3. Logs del servidor FastAPI (ventana de Uvicorn)

Y guardarlas en `docs/testing_fase3/` para documentación.

---

## 🚀 Siguiente Paso

Una vez que al menos 1 endpoint funcione:

1. ✅ Confirmar: "FASE 3 OK" o reportar errores
2. 🎨 Continuar a **FASE 4**: Frontend Pasos 1-3 (Estilo, Versiones, Desglose)

---

**Estado:** ⏳ Servidor corriendo, listo para testing manual
