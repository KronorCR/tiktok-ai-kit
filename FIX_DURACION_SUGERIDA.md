# Fix: Validación de Duración Sugerida

**Commit:** `4e2993d`  
**Fecha:** 2026-12-26

---

## Problema Reportado

Usuario observa que el video dura **1:28 (88s)** y eligió objetivo **72s**, pero la IA sugiere **35s**.

Screenshot muestra:
```
⏱️ Ajuste de duración sugerido: Tu objetivo actual es 72s, pero al armar los 
diálogos reales la IA recomienda 35s (Distribución equilibrada para cubrir 
la tensión dramática inicial y el conflicto de la apuesta grabada.).
```

**Pregunta del usuario:** "como es posible esto si el video como tal dura 1:28 revisa bien"

---

## Root Cause Identificado

### 1. Validación faltante en backend

**Streamlit (correcto):**
```python
# src/ui/pasos_produccion.py línea 447
_sug_dur_p3 = calcular_sugerencia_duracion(_obj_dur_p3, breakdown.get("duracion_sugerida_s"))
if _sug_dur_p3 is not None and not breakdown.get("_duracion_sugerida_resuelta"):
    # Muestra sugerencia solo si pasa validación
```

**FastAPI (incorrecto antes del fix):**
```python
# backend/routers/historia.py línea 340 (ANTES)
breakdown_dict = generar_desglose_ollama(proyecto)
return {"breakdown": breakdown_dict}  # ❌ Sin validar duracion_sugerida_s
```

**Resultado:** Backend retornaba `duracion_sugerida_s=35` sin validar → Frontend mostraba sugerencia absurda.

---

### 2. ¿Por qué el LLM devuelve 35s?

**Teoría 1: Suma incorrecta de escenas**

El LLM puede generar escenas que sumen ~35s y creer que eso es "lo ideal", sin respetar que el video original dura 88s.

Ejemplo hipotético:
```json
{
  "scenes": [
    {"id": 1, "duration_sec": 7},
    {"id": 2, "duration_sec": 6},
    {"id": 3, "duration_sec": 8},
    {"id": 4, "duration_sec": 7},
    {"id": 5, "duration_sec": 7}
  ],
  "duracion_sugerida_s": 35,  // Suma de las 5 escenas
  "duracion_motivo": "Distribución equilibrada..."
}
```

**Teoría 2: Interpretación errónea del prompt**

El prompt dice:
```
SUGERENCIA DE DURACIÓN REAL: además de cumplir la suma objetivo (72s), 
si al escribir los diálogos reales notas que el guion respiraría mucho 
mejor con un ajuste moderado (entre 62s y 87s), devuelve opcionalmente 
'duracion_sugerida_s' (entero) y 'duracion_motivo' (máx 15 palabras).
```

El LLM puede ignorar el rango `[62s, 87s]` y sugerir cualquier valor que "crea mejor".

**Teoría 3: Modo remake con planos mal calculados**

Si el modo es `remake` y `_calcular_partes()` dividió mal el material, el LLM puede recibir instrucciones conflictivas y sugerir una duración basada solo en las escenas que generó (ignorando el contexto del video original).

---

## Solución Implementada

### Validación en backend (misma lógica que Streamlit)

```python
# backend/routers/historia.py línea 346 (DESPUÉS)
from pipeline_utils import calcular_sugerencia_duracion

breakdown_dict = generar_desglose_ollama(proyecto)

# Validar duracion_sugerida_s antes de retornar
objetivo_s = int(proyecto.get("duracion_s") or 60)
sugerida_raw = breakdown_dict.get("duracion_sugerida_s")

# Aplicar validación (rango [-10s, +15s], diferencia mínima 4s)
sugerida_validada = calcular_sugerencia_duracion(objetivo_s, sugerida_raw)

if sugerida_raw and not sugerida_validada:
    logger.warning(
        f"Sugerencia LLM rechazada: {sugerida_raw}s fuera de rango "
        f"[{max(20, objetivo_s - 10)}s, {objetivo_s + 15}s] para objetivo {objetivo_s}s"
    )

# Sobrescribir con valor validado (puede ser None si rechazada)
breakdown_dict["duracion_sugerida_s"] = sugerida_validada

return {"breakdown": breakdown_dict}
```

### Lógica de validación (src/pipeline_utils.py línea 1563)

```python
def calcular_sugerencia_duracion(objetivo_s: int, sugerida_s: Any) -> Optional[int]:
    """Valida una duración sugerida por la IA dentro del margen [-10s, +15s].
    Solo devuelve el entero sugerido si difiere en al menos 4s del objetivo.
    """
    try:
        sug = int(sugerida_s)
    except (TypeError, ValueError):
        return None
    
    if sug <= 0:
        return None
    
    # Rango válido: [objetivo-10s, objetivo+15s], mínimo 20s
    min_ok = max(20, int(objetivo_s) - 10)
    max_ok = int(objetivo_s) + 15
    
    if not (min_ok <= sug <= max_ok):
        return None  # ← 35s con objetivo 72s RECHAZADA aquí
    
    # Diferencia mínima 4s (no vale la pena cambiar si es <4s)
    if abs(sug - int(objetivo_s)) < 4:
        return None
    
    return sug
```

---

## Resultado Esperado

### Caso 88s / 72s / 35s

1. **LLM genera:** `duracion_sugerida_s=35`
2. **Backend valida:** Rango [62s, 87s] → 35s RECHAZADA
3. **Backend retorna:** `duracion_sugerida_s=null`
4. **Frontend recibe:** `breakdown.duracion_sugerida_s === null`
5. **Frontend muestra:** Caption normal "⏱️ Duración evaluada: 72s objetivo · suma real: 72s (ritmo adecuado)"
6. **Usuario NO ve:** Sugerencia absurda de 35s

### Logs del servidor

```
WARNING: Sugerencia LLM rechazada: 35s fuera de rango [62s, 87s] para objetivo 72s
```

---

## Prueba Manual Requerida

Para verificar que el fix funciona:

1. ✅ Iniciar servidor FastAPI (`uvicorn backend.main:app --port 8000 --reload`)
2. ✅ Navegar a Paso 3 con un proyecto que tenga video de 88s y objetivo 72s
3. ✅ Generar desglose
4. ✅ **Verificar en logs del servidor:** Warning "Sugerencia LLM rechazada: 35s..."
5. ✅ **Verificar en frontend:** Caption muestra "72s objetivo · suma real X s" (NO muestra botón de sugerencia)
6. ✅ **Verificar en DevTools Network:** Response de `/api/historia/generar-desglose` tiene `duracion_sugerida_s: null`

---

## Notas Técnicas

### ¿Por qué no corregir el prompt del LLM?

**Respuesta:** El prompt ya tiene la instrucción correcta (`[62s, 87s]`), pero los LLMs pueden ignorarla o malinterpretarla. La validación en backend es la **única defensa confiable** contra sugerencias absurdas.

**Analogía:** Es como validar input del usuario. Aunque le pidas "ingresa un número entre 1 y 100", siempre debes validar en el backend porque el usuario puede enviar `-50` o `"abc"`.

### ¿Por qué Streamlit no tenía este problema?

**Respuesta:** Streamlit **SÍ valida** con `calcular_sugerencia_duracion()` antes de mostrar la sugerencia (línea 447 de `src/ui/pasos_produccion.py`). El bug solo existía en la implementación FastAPI que omitió esta validación.

### ¿Frontend debe validar también?

**Respuesta:** No es necesario si el backend valida correctamente. La validación frontend sería redundante y viola el principio "endpoints solo reciben/llaman src/responden". Toda lógica de negocio (incluida validación de sugerencias del LLM) debe estar en `src/`.

---

## Archivo Modificado

```
backend/routers/historia.py (+20 líneas, -2 líneas)
```

**Cambios:**
- Importar `calcular_sugerencia_duracion` de `pipeline_utils`
- Validar `duracion_sugerida_s` antes de retornar
- Sobrescribir con `None` si rechazada
- Log warning cuando rechaza

---

## Commits Relacionados

- **`4e2993d`** — fix: Validar duracion_sugerida_s en backend antes de retornar
- **`1681c3d`** — fix: Corregir importaciones session_store para Turso
- **`e971f56`** — fix: Corregir schema mismatch Paso 3 y agregar loading indicators

---

**Conclusión:** La sugerencia de 35s era absurda y ahora se rechaza automáticamente en el backend. El usuario solo verá sugerencias dentro del rango razonable `[objetivo-10s, objetivo+15s]`.
