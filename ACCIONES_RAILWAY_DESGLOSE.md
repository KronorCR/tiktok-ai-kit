# ✅ Fix Aplicado - Acciones en Railway

## Cambios Realizados (commit 1edeb7e)

### 1. Validación robusta en `generar_desglose_ollama()`

**Antes**:
```python
if isinstance(_resp.parsed_json, dict) and _resp.parsed_json.get("scenes"):
    return _normalizar_desglose(...)
# Si no tiene scenes, la función retorna None implícitamente ❌
```

**Después**:
```python
if not isinstance(_resp.parsed_json, dict):
    raise ValueError("El LLM devolvió un resultado inválido...")

if not _resp.parsed_json.get("scenes"):
    raise ValueError(
        f"El LLM no devolvió escenas en el desglose. "
        f"Provider usado: {_resp.provider}. "
        f"Reintenta o cambia de modelo."
    )

return _normalizar_desglose(...)  ✅
```

**Resultado**: El error ahora es explícito y muestra qué provider falló.

---

### 2. Fallback en flujo multipart

**Antes**: Si todas las partes fallaban, retornaba parte vacía

**Después**: Lanza error descriptivo:
```python
if _primera_ok is None:
    raise ValueError(
        f"Ninguna de las {_num_partes} partes del desglose pudo generarse. "
        f"Verifica las API keys de los modelos LLM."
    )
```

---

### 3. Script de diagnóstico

**Creado**: `scripts/check_api_keys.py`

Verifica:
- API keys configuradas
- Feature flags activos
- Variables de Turso y R2
- Importación del orchestrator

**Uso local**:
```bash
.\.venv\Scripts\python scripts\check_api_keys.py
```

---

## 🚀 Acciones Requeridas en Railway

### A. Verificar Variables de Entorno

**En Railway → Proyecto → Servicio app-v2 (Streamlit) → Variables**:

#### ✅ Configurar (si no existen):

```env
# Providers rápidos y GRATUITOS (recomendado para Free tier)
GROQ_API_KEY=gsk_...
GEMINI_API_KEY=AIza...

# Feature flags
ENABLE_GROQ=true
ENABLE_GEMINI=true
ENABLE_OPENROUTER=false
ENABLE_DEEPSEEK=false       ← IMPORTANTE: Desactivar (muy lento)
ENABLE_COHERE=false         ← IMPORTANTE: Desactivar (muy lento)
```

#### ❌ Eliminar o desactivar (si existen):

```env
ENABLE_DEEPSEEK=false       # Muy lento, causa timeout en Railway Free
ENABLE_COHERE=false         # Muy lento, causa timeout en Railway Free
```

**Por qué**: Railway Free tiene timeout HTTP de 30s. DeepSeek y Cohere tardan 60-120s por request, lo que causa que la generación falle siempre.

---

### B. Obtener API Keys Gratuitas

#### Groq (recomendado - más rápido)

1. Ir a: https://console.groq.com
2. Sign up con Google/GitHub
3. API Keys → Create API Key
4. Copiar key: `gsk_...`
5. Límite: 30 requests/min gratis
6. Modelos: Llama 3, Mixtral

#### Gemini (recomendado - mejor calidad)

1. Ir a: https://aistudio.google.com/app/apikey
2. Sign up con Google
3. Get API Key
4. Copiar key: `AIza...`
5. Límite: 15 requests/min gratis
6. Modelos: Gemini 1.5 Pro, Flash

**AMBOS son gratuitos y suficientes para Railway Free**.

---

### C. Redeploy Servicios

Después de cambiar variables:

1. **Servicio Streamlit (app-v2)**:
   - Settings → Redeploy
   - Esperar que termine build
   - Verificar logs: no debe haber errores de import

2. **Servicio API** (comfortable-nurturing-production-0bcee443):
   - Settings → Redeploy (opcional, si también usas API REST)

---

### D. Probar Generación de Desglose

1. Ir a tu app Streamlit: https://app-v2-production-...railway.app
2. **Hard refresh** (Ctrl + Shift + R) para limpiar fragment error
3. Crear nueva historia:
   - Paso 0: Elegir "Nueva historia"
   - Paso 1: Elegir cualquier estilo (ej: "Animales marinos")
   - Paso 2: Escribir prompt: "Un astronauta perdido en marte"
   - Paso 3: Click "Siguiente"
   - Paso 4 (Desglose): Esperar generación (30-90s)

**Resultado esperado**:
```
✅ Desglose generado
```

**Si falla**:
```
❌ Error al generar desglose

El LLM no devolvió escenas en el desglose.
Provider usado: groq
Reintenta o cambia de modelo en Configuración avanzada.

[Ver detalle técnico] ← Click aquí
```

**Acciones si falla**:
1. Click en "🔄 Reintentar generación" (resetea circuit breakers)
2. Si falla 3 veces seguidas:
   - Ir a Paso 1 → "Configuración avanzada"
   - Cambiar prioridad LLM
   - Verificar que Groq y Gemini estén habilitados
3. Revisar logs de Railway para ver errores de API key

---

## 📊 Logs a Revisar

### Logs de Streamlit (Railway)

**Buscar**:
```
generar_desglose_ollama
```

**Esperado (éxito)**:
```
Generating desglose with orchestrator...
LLM response received from groq
Desglose normalized successfully
```

**Error (API key inválida)**:
```
AllProvidersFailedError: All providers failed
Provider groq failed: AuthenticationError: Invalid API key
Provider gemini failed: AuthenticationError: API_KEY_INVALID
```

**Error (timeout)**:
```
TimeoutError: Request exceeded 30s timeout
```

---

## 🔍 Troubleshooting

### Error: "AllProvidersFailedError"

**Causa**: Todos los providers intentados fallaron.

**Solución**:
1. Verificar que al menos 1 API key esté configurada correctamente
2. Click en "Ver detalle técnico" para ver qué provider intentó y por qué falló
3. Si dice "AuthenticationError", regenerar API key
4. Si dice "RateLimitError", esperar 1 minuto y reintentar

---

### Error: "El LLM no devolvió escenas"

**Causa**: El LLM generó respuesta pero sin campo `scenes`.

**Solución**:
1. Click en "🔄 Reintentar generación"
2. El error ahora muestra qué provider falló
3. Cambiar a otro provider en Configuración avanzada

---

### Error: "Timeout" o request tarda >30s

**Causa**: Railway Free tiene límite de 30s por request HTTP.

**Solución inmediata**:
1. Desactivar `ENABLE_DEEPSEEK` y `ENABLE_COHERE`
2. Usar solo Groq (más rápido: 5-15s)
3. Reducir duración objetivo (ej: 45s en lugar de 90s)

**Solución permanente**:
- Upgrade a Railway Hobby ($5/mes) → sin timeout

---

### Fragment Error después de redeploy

**Síntoma**:
```
RuntimeError: Could not find fragment with id ...
```

**Solución**: Hard refresh
- Windows/Linux: `Ctrl + Shift + R`
- Mac: `Cmd + Shift + R`

**NO es un bug** - Comportamiento normal de Streamlit.

---

## ✅ Checklist Final

Antes de probar:

- [ ] Variables configuradas en Railway (GROQ_API_KEY, GEMINI_API_KEY)
- [ ] Feature flags ajustados (ENABLE_DEEPSEEK=false, ENABLE_COHERE=false)
- [ ] Redeployado servicio Streamlit
- [ ] Hard refresh en navegador
- [ ] Probado generación de desglose con prompt simple

---

## 📚 Documentos Relacionados

- **FIX_ERRORES_RAILWAY.md** - Diagnóstico completo de errores
- **scripts/check_api_keys.py** - Script de diagnóstico local

---

## Siguiente Paso

Una vez que el desglose funcione correctamente:

**Decidir qué hacer con el bot**:

**Opción A**: Mantener bot SIN worker
- Bot solo para consultas (`/start`, `/help`, `/status`)
- Generación de historias solo desde Streamlit UI
- NO desplegar worker (límite de 3 servicios en Free)

**Opción B**: Eliminar bot + desplegar worker
- Libera 1 espacio para worker
- API REST funciona con jobs background
- Pierdes interfaz de Telegram

**Opción C**: Upgrade a Hobby ($5/mes)
- Mantener bot + API + Streamlit + worker (4 servicios)
- Sin timeout HTTP
- Recomendado si usas el bot frecuentemente

---

¿Tienes dudas sobre algún paso o quieres que continue con el siguiente?
