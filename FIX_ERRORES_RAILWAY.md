# Fix: Errores en Railway Free Tier

## 1. RuntimeError: Could not find fragment

**Síntoma**: Error en logs del browser (no en Railway)
```
RuntimeError: Could not find fragment with id 637b738e2a42a9d3b290335863d5427c
```

**Causa**: Desincronización frontend-backend después de un redeploy. El navegador tiene una sesión cacheada con fragmentos que ya no existen en el nuevo código.

**Solución**: **Hard refresh** en el navegador
- **Windows/Linux**: `Ctrl + Shift + R` o `Ctrl + F5`
- **Mac**: `Cmd + Shift + R`

**NO es un bug**: Es comportamiento normal de Streamlit en hot-reload. Desaparece al refrescar.

---

## 2. AttributeError: 'NoneType' object has no attribute 'get'

**Síntoma**: Error en Paso 4 (Desglose)
```
No se pudo generar el desglose: El desglose no pudo generarse: 
AttributeError: 'NoneType' object has no attribute 'get'. 
Revisa la conexión con el modelo y vuelve a intentarlo.
```

**Causa**: La función `generar_desglose_ollama()` llama al LLM pero recibe `None` o respuesta inválida. Esto ocurre por:

###  A. Timeout de Railway Free Tier

**Railway Free tiene límite de 30s por request HTTP**. La generación de desglose puede tomar 60-180s, especialmente con:
- Modelos lentos (DeepSeek, Cohere)
- Requests largos (videos >60s, múltiples partes)
- Circuit breaker intentando providers fallidos secuencialmente

**Solución temporal**: Usar **modelos rápidos**
1. Ir a paso "Estilo" → "Configuración avanzada"
2. Cambiar prioridad LLM:
   ```
   Prioridad: Gemini > Groq > OpenRouter
   ```
3. **Desactivar** DeepSeek y Cohere (muy lentos)

**Solución permanente**: Upgrade a **Railway Hobby plan** ($5/mes)
- Sin límite de timeout HTTP
- 500 horas de ejecución (vs 500 horas/mes Free compartidas entre 3 servicios)

### B. API Keys no configuradas

Verificar que **al menos 2 providers** estén configurados correctamente:

**En Railway → Variables de entorno**:
```env
GROQ_API_KEY=gsk_...           ✅ Recomendado (rápido, gratuito)
GEMINI_API_KEY=AIza...         ✅ Recomendado (gratuito, buena calidad)
OPENROUTER_API_KEY=sk-or-...  ⚠️ Opcional (de pago, fallback)
DEEPSEEK_API_KEY=sk-...        ❌ Desactivar (muy lento para Railway Free)
COHERE_API_KEY=...             ❌ Desactivar (muy lento)
```

**Verificar Feature Flags**:
```env
ENABLE_GROQ=true
ENABLE_GEMINI=true
ENABLE_OPENROUTER=false     # Si no tienes créditos
ENABLE_DEEPSEEK=false       # Muy lento
ENABLE_COHERE=false         # Muy lento
```

### C. Circuit Breaker bloqueando providers

Después de 3 fallos consecutivos, el orchestrator **bloquea un provider por 5 minutos**. Si todos los providers están bloqueados, no hay forma de generar el desglose.

**Síntomas**:
- Error: "All providers failed"
- Logs muestran `circuit_breaker: Provider X is OPEN (blocked)`

**Solución**:
1. **Click en "🔄 Reintentar generación"** (resetea circuit breakers automáticamente desde Fase 4-A3)
2. O esperar 5 minutos para que se reseteen automáticamente

### D. Response inválida del LLM

A veces el LLM devuelve JSON malformado o incompleto.

**Logs típicos**:
```
JSONDecodeError: Expecting ',' delimiter
KeyError: 'scenes'
```

**Solución**: Click en "🔄 Regenerar"
- El UI ahora tiene **reintentos automáticos** (hasta 3 intentos)
- Si falla 3 veces, cambiar a otro provider en Configuración avanzada

---

## 3. Límites de Railway Free Tier

Railway Free tiene restricciones estrictas:

| Límite | Free Tier | Hobby ($5/mes) |
|--------|-----------|----------------|
| **Servicios simultáneos** | 3 | Ilimitados |
| **Timeout HTTP** | 30s | Sin límite |
| **Horas ejecución** | 500h/mes compartidas | 500h/servicio |
| **RAM** | 512MB | 8GB |
| **CPU** | Compartido | Dedicado |

### Tu configuración actual:

Tienes **3 servicios** (máximo en Free):
1. **API** (Gunicorn) - comfortable-nurturing-production-0bcee443
2. **Streamlit UI** (app-v2)
3. **Bot Telegram** (bot-telegram)

**NO PUEDES agregar el 4º servicio (worker)** sin upgrade o eliminar uno existente.

### Opciones:

#### Opción A: Upgrade a Hobby ($5/mes)
✅ Recomendado si quieres usar el worker para jobs background
- Hasta 20 servicios
- Worker puede procesar jobs sin timeout
- API puede responder más rápido (delega a worker)

#### Opción B: Eliminar servicio existente
⚠️ Pierdes funcionalidad

**Eliminar bot-telegram**:
- Pierdes: Bot de Telegram
- Ganas: Espacio para worker (procesa jobs desde API REST)

**Eliminar app-v2 (Streamlit UI)**:
- Pierdes: Interfaz visual web
- Ganas: Espacio para worker
- Alternativa: Usar solo bot de Telegram o API REST

#### Opción C: Mantener Free sin worker
✅ Funcional pero con limitaciones

**Bot de Telegram SIN worker**:
- `/generar` crea jobs pero quedan en "pending" indefinidamente
- Solución: Usar **interfaz Streamlit** en lugar del bot
  - Streamlit genera historias **síncronamente** (sin jobs)
  - Funciona dentro del timeout de 30s si usas Groq/Gemini

**API REST SIN worker**:
- `POST /videos/generate` crea jobs pero no se procesan
- Solución: Implementar **generación síncrona** en el endpoint
  - Cambiar endpoint para llamar directamente a `generar_ficha_desde_idea()`
  - Riesgo: Timeout si tarda >30s

---

## Resumen de Recomendaciones

### Para Railway Free (sin upgrade):

1. **Desactivar DeepSeek y Cohere** (muy lentos):
   ```env
   ENABLE_DEEPSEEK=false
   ENABLE_COHERE=false
   ```

2. **Priorizar Groq y Gemini**:
   - Ambos son **gratuitos y rápidos**
   - Groq: 30 requests/min gratis
   - Gemini: 15 requests/min gratis

3. **NO desplegar worker** (límite de 3 servicios):
   - Usar **Streamlit UI** para generar historias
   - O eliminar bot-telegram si necesitas worker

4. **Hard refresh** después de cada redeploy:
   - `Ctrl + Shift + R` (Windows/Linux)
   - `Cmd + Shift + R` (Mac)

5. **Si aparece "All providers failed"**:
   - Click en "🔄 Reintentar generación"
   - O esperar 5 minutos (circuit breaker se resetea)

### Para Railway Hobby ($5/mes):

1. **Desplegar worker** como 4º servicio
2. **Sin timeout HTTP** (jobs pueden tomar 5+ minutos)
3. **Usar todos los providers** (incluso DeepSeek y Cohere)
4. **Mejor performance** (CPU dedicada, 8GB RAM)

---

## Debugging

### Ver logs en Railway

**Servicio API**:
```
Logs → Buscar "circuit_breaker" o "AllProvidersFailedError"
```

**Servicio Streamlit**:
```
Logs → Buscar "generar_desglose_ollama" o "AttributeError"
```

### Ver estado de circuit breakers

Agregar logging en `src/llm/orchestrator.py`:
```python
logger.info("Circuit breaker status", extra={
    "provider": provider,
    "state": circuit.current_state,  # CLOSED (ok) o OPEN (blocked)
    "fail_count": circuit.fail_counter
})
```

### Verificar API keys

```python
import os
print("GROQ_API_KEY:", "✅" if os.getenv("GROQ_API_KEY") else "❌")
print("GEMINI_API_KEY:", "✅" if os.getenv("GEMINI_API_KEY") else "❌")
```

---

## Próximos Pasos

1. **Verificar variables de entorno** en Railway (sección B arriba)
2. **Hard refresh** en navegador para limpiar fragment error
3. **Reintentar generación** de desglose (resetea circuit breakers)
4. **Decidir si upgrade a Hobby** o eliminar servicio para agregar worker
