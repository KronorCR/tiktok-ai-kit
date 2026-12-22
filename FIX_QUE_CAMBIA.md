# Fix: que_cambia no se pasaba al prompt de desglose

**Fecha:** 2025-01-XX  
**Commit:** 0625646  
**Problema:** El desglose generado ignoraba el campo `que_cambia` de la versión elegida

---

## Problema Detectado

Usuario reportó que al elegir "Versión 2: El jugo milagroso de Nico" con:
```
que_cambia: "Mecanismo: ahora Nico produce un jugo curativo en lugar de alitas"
```

El desglose generado seguía mencionando "alitas" en múltiples escenas:
- "Beto prueba un ala de Nico"
- "¿te salieron aletas?"
- "compran las alitas"

Solo mencionaba "frascos" una vez, pero no reflejaba el cambio crítico de mecanismo.

---

## Causa Raíz

En `src/llm/steps.py`, función `build_desglose_request()` (líneas 480-730):

**El campo `que_cambia` se guardaba en `version_elegida` pero NUNCA se pasaba al LLM.**

El prompt de desglose incluía:
- ✅ `tesis_central`
- ✅ `sinopsis`
- ✅ `tono`
- ✅ `personajes`
- ✅ `hook_apertura`
- ❌ **`que_cambia`** (FALTABA)
- ❌ **`angulo`** (FALTABA)

---

## Solución Implementada

### 1. Extraer los campos faltantes (líneas 507-509)
```python
angulo_ver = str(version.get("angulo") or "").strip()
que_cambia = str(version.get("que_cambia") or "").strip()
```

### 2. Agregar al system prompt (líneas 668-672)
```python
+ (f"⚠️ CAMBIO CRÍTICO EN ESTA VERSIÓN (obligatorio en TODAS las escenas): {que_cambia}\n"
   f"Ángulo narrativo: {angulo_ver}\n"
   f"Este cambio debe verse en CADA escena: acciones, diálogos y descripciones deben reflejarlo consistentemente. "
   f"NO uses el mecanismo/regla original que fue reemplazado.\n" if que_cambia else "")
```

### 3. Agregar al user prompt (líneas 715-717)
```python
usuario = (
    f"Tesis central: {tesis}\n"
    + (f"⚠️ CAMBIO CRÍTICO: {que_cambia}\n"
       f"Ángulo de esta versión: {angulo_ver}\n\n" if que_cambia else "")
    + f"Sinopsis de la versión elegida: {sinopsis}\n\n"
    ...
```

---

## Resultado Esperado

Ahora el LLM recibirá:

**System prompt:**
```
⚠️ CAMBIO CRÍTICO EN ESTA VERSIÓN (obligatorio en TODAS las escenas): Mecanismo: ahora Nico produce un jugo curativo en lugar de alitas
Ángulo narrativo: Giro del mecanismo
Este cambio debe verse en CADA escena: acciones, diálogos y descripciones deben reflejarlo consistentemente.
NO uses el mecanismo/regla original que fue reemplazado.
```

**User prompt:**
```
Tesis central: El juego sigue hasta que pierdas
⚠️ CAMBIO CRÍTICO: Mecanismo: ahora Nico produce un jugo curativo en lugar de alitas
Ángulo de esta versión: Giro del mecanismo

Sinopsis de la versión elegida: ...
```

El desglose ahora debe mencionar **jugo curativo** en todas las escenas relevantes, NO alitas.

---

## Testing

Para verificar el fix en Railway:

1. Crear nuevo proyecto multipart (3 partes de 40s)
2. En Paso 2, elegir una versión con `que_cambia` que modifique el mecanismo (ej. V2 o V3)
3. Verificar en Paso 3 que el desglose refleja el cambio en TODAS las escenas
4. Los diálogos deben mencionar el nuevo mecanismo, NO el original

---

## Archivos Modificados

- `src/llm/steps.py`: líneas 507-509 (extracción), 668-672 (system), 715-717 (user)

---

## Próximos Pasos

1. ✅ Commit del fix (0625646)
2. 🔄 Push a Railway para testing
3. ⏳ Generar desglose con que_cambia real (caso usuario)
4. ⏳ Validar que las escenas reflejan el cambio
5. ⏳ Continuar con Fase 5 (SOLID refactoring) después de confirmar fix
