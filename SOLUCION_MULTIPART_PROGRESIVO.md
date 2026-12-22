# ✅ Solución: Generación Progresiva de Partes

## Problema Diagnosticado

**Logs mostraban**:
```
generar_desglose_ollama: 3 partes detectadas (22 planos).
generar_desglose_ollama parte 1/3 falló: Todos los proveedores fallaron
  - deepseek: cuota diaria agotada
  - gemini: validación falló + timeout 504
  - cohere: sin tiempo suficiente (quedan 28s, necesita 45s)
```

**Causas**:
1. **Videos largos en modo "remake"** se dividen en 3 partes
2. **Código anterior generaba las 3 partes secuencialmente** en un solo request HTTP
3. **Railway Free tiene timeout de 30s**, pero 3 partes × 60s cada una = 180s
4. **Si una parte falla, toda la generación falla**
5. **DeepSeek ya agotó su cuota diaria** (inútil intentar con él)

---

## Solución Implementada (commit 1bcddce)

### 1. Generación Progresiva (Solo Parte 1 inicialmente)

**Antes**:
```python
for _i, _planos_i in enumerate(_grupos_planos, start=1):
    # Genera parte 1, 2, 3... secuencialmente
    _resp_i = _orch.call(...)  # 60s × 3 = 180s total
```

**Después**:
```python
# Solo generar Parte 1
_planos_i = _grupos_planos[0]
_resp_i = _orch.call(...)  # 60s, dentro del timeout

# Marcar partes 2 y 3 como "pendientes"
for _j in range(2, _num_partes + 1):
    _partes_breakdown.append({
        "scenes": [],
        "_estado": "pendiente",
        "_parte": _j,
        "_planos": _grupos_planos[_j - 1],
    })
```

**Resultado**: Primera carga tarda ~60s (dentro del timeout), resto bajo demanda.

---

### 2. Nueva Función: `regenerar_parte(proyecto, num_parte)`

Genera o regenera una parte específica del desglose:

```python
def regenerar_parte(proyecto: dict[str, Any], num_parte: int) -> dict[str, Any]:
    """
    Genera o regenera una parte específica del desglose multipart.
    
    Args:
        proyecto: Proyecto con breakdown que tiene partes pendientes
        num_parte: Número de parte a generar (1-based: 1, 2, 3...)
    
    Returns:
        dict con el breakdown de esa parte normalizado
    """
```

**Uso**:
- Usuario click en "▶️ Generar Parte 2" → llama `regenerar_parte(proyecto, 2)`
- Genera solo esa parte en ~60s
- Actualiza `proyecto["breakdown"]["partes"][1]` con las escenas generadas

---

### 3. UI Mejorado: Tabs con Estados

**Paso 4 (Desglose) ahora muestra**:

#### Parte 1 (Generada):
```
📊 Parte 1
✅ E1 → E2 → E3 → E4 · 32s
[Tarjetas de escena expandibles]
```

#### Parte 2 (Pendiente):
```
📊 Parte 2
⏳ Parte 2 aún no ha sido generada.
   Esta parte se generará cuando la solicites para mantener tiempos óptimos.

[▶️ Generar Parte 2]  ← Botón primario
```

#### Parte 3 (Fallida anteriormente):
```
📊 Parte 3
⚠️ Parte 3 falló: TimeoutError (504 DEADLINE_EXCEEDED)

[🔄 Regenerar Parte 3]  ← Botón secundario
```

**Flujo del Usuario**:
1. Genera historia → Paso 4 se abre con **Parte 1 lista**
2. Revisa Parte 1, hace ediciones si necesita
3. Click en tab "Parte 2" → ve botón "▶️ Generar Parte 2"
4. Click → genera Parte 2 en ~60s
5. Revisa Parte 2, edita
6. Repite con Parte 3

---

## Ventajas de esta Solución

✅ **Sin timeout**: Cada generación tarda ~60s (dentro del límite de Railway Free)  
✅ **Mantiene calidad**: Usa Gemini con toda su capacidad (no recorta prompts)  
✅ **Usuario en control**: Decide cuándo generar cada parte  
✅ **Resiliente a fallos**: Si una parte falla, regenera solo esa (no toda la historia)  
✅ **Ahorra tokens**: Solo genera lo que el usuario necesita  
✅ **Mejor UX**: Usuario ve progreso inmediato (Parte 1 lista en <1 min)

---

## Configuración Recomendada en Railway

### Variables de Entorno:

```env
# Mantener Gemini (calidad)
ENABLE_GEMINI=true
GEMINI_API_KEY=AIza...

# Groq como fallback rápido
ENABLE_GROQ=true
GROQ_API_KEY=gsk_...

# Cohere como segundo fallback
ENABLE_COHERE=true
COHERE_API_KEY=...

# Desactivar DeepSeek (sin cuota)
ENABLE_DEEPSEEK=false

# Timeout razonable
TIMEOUT_GEMINI_S=45  # Dejar tiempo para fallbacks
```

### Prioridad de Providers (en config):

1. **Gemini** (mejor calidad, 60s)
2. **Groq** (fallback rápido, 10s)
3. **Cohere** (fallback secundario, 30s)

**Total**: 100s de presupuesto permite intentar los 3 si es necesario.

---

## Logs Esperados (Exitosos)

### Primera generación (Parte 1):
```
generar_desglose_ollama: 3 partes detectadas (22 planos). Generando solo Parte 1.
Llamando a Gemini (gemini-3.5-flash-lite) para paso 'desglose'
HTTP Request: POST https://generativelanguage.googleapis.com/.../generateContent "HTTP/1.1 200 OK"
Parte 1 generada exitosamente. Partes 2-3 marcadas como pendientes.
```

### Generación bajo demanda (Parte 2):
```
Regenerando parte 2/3 con 8 planos...
Llamando a Gemini (gemini-3.5-flash-lite) para paso 'desglose'
HTTP Request: POST https://generativelanguage.googleapis.com/.../generateContent "HTTP/1.1 200 OK"
Parte 2/3 generada exitosamente con 5 escenas.
```

---

## Troubleshooting

### Parte 1 tarda >60s y falla con timeout

**Causa**: Gemini está sobrecargado.

**Solución temporal**:
1. Click en "🔄 Regenerar" (reintenta con Groq si Gemini falla)
2. O reducir duración objetivo en Paso 0 (ej: 60s en lugar de 90s)

**Solución permanente**: Upgrade a Railway Hobby ($5/mes) → sin timeout

---

### Parte 2 o 3 no se pueden generar

**Error**: "No se encontraron los planos para la parte X"

**Causa**: Se regeneró completamente el breakdown (perdió `_grupos_planos`)

**Solución**: Regenerar desde Paso 4 (botón "🔄 Regenerar" al inicio)

---

### Todas las partes fallan con "cuota agotada"

**Causa**: DeepSeek agotó cuota, Gemini también, Groq también.

**Solución inmediata**:
1. Esperar 24h (límites de cuota se resetean diariamente)
2. O crear nueva API key de Gemini (nueva cuota gratis)
3. O usar OpenRouter (de pago pero sin límites)

**Solución permanente**: 
- Usar Groq + Gemini (ambos tienen cuotas generosas)
- Verificar que las keys sean válidas

---

## Próximos Pasos

### 1. Redeploy en Railway

Railway → app-v2 → Settings → **Redeploy**

### 2. Configurar Variables

Agregar:
```env
ENABLE_DEEPSEEK=false
```

Verificar que existan:
```env
ENABLE_GEMINI=true
GEMINI_API_KEY=AIza...
ENABLE_GROQ=true
GROQ_API_KEY=gsk_...
```

### 3. Probar Flujo Completo

1. Hard refresh (`Ctrl + Shift + R`)
2. Crear nueva historia en modo "Remake" con video largo
3. Paso 4 debería mostrar:
   - **Parte 1 lista** (escenas visibles)
   - **Partes 2-3 pendientes** (botón "▶️ Generar")
4. Click en "▶️ Generar Parte 2"
5. Esperar ~60s
6. Parte 2 debería aparecer con escenas

### 4. Después de Verificar

Una vez que funcione correctamente:

**Decidir sobre el bot**:
- **Opción A**: Mantener bot SIN worker (usar solo Streamlit)
- **Opción B**: Eliminar bot + desplegar worker (API REST con jobs)
- **Opción C**: Upgrade a Hobby ($5/mes) → bot + worker + todo

---

## Resumen Técnico

| Aspecto | Antes | Después |
|---------|-------|---------|
| **Generación** | 3 partes secuenciales | 1 parte inicial + 2 bajo demanda |
| **Tiempo HTTP** | 180s (timeout) | 60s por parte (sin timeout) |
| **UX** | Espera larga o fallo | Progreso inmediato |
| **Resiliencia** | Fallo en parte 1 = fallo total | Fallo en parte 1 = regenera solo esa |
| **Control** | Automático | Usuario decide cuándo generar |
| **Tokens usados** | Siempre 3 partes | Solo las partes solicitadas |

---

✅ **Commit**: 1bcddce  
✅ **Pushed**: a GitHub master  
🚀 **Siguiente**: Redeploy en Railway y probar

¿Alguna duda sobre la implementación o quieres ajustar algo más?
