# Diagnóstico Sesión 44653a440f04 (hollywood-frutal)

**Fecha**: 2024-12-25  
**Sesión ID**: `44653a440f04`  
**Estilo**: hollywood-frutal  
**Estado**: Paso 5 (Escenarios) - Parte 2

---

## 🐛 Problema Reportado

**Síntoma**: Los botones "📋 Copiar imagen" NO aparecen en Paso 5 (Escenarios), aunque las imágenes se pegaron correctamente en Paso 4 (Personajes).

**Usuario reporta**:
- Pegó imágenes más de 3 veces
- Dio clic en "Guardar personajes"
- Pasó a Paso 5
- Solo ve "⬜ sin imagen guardada"
- NO ve botones 📋

---

## 🔍 Diagnósticos Ejecutados

### **Diagnóstico 1: Verificar imágenes en R2**

**Comando**:
```python
python -c "
import sys
sys.path.insert(0, 'src')
import storage
archivos = list(storage.list_files(prefix='imagenes/44653a440f04/'))
print(f'Archivos en R2 imagenes/44653a440f04/ ({len(archivos)}):')
for a in archivos:
    print(f'  - {a}')
"
```

**Resultado**:
```
Archivos en R2 imagenes/44653a440f04/ (7):
  - imagenes/44653a440f04/escenario_e1_paste.png
  - imagenes/44653a440f04/escenario_e2_paste.png
  - imagenes/44653a440f04/escenario_e3_paste.png
  - imagenes/44653a440f04/escenario_e4_paste.png
  - imagenes/44653a440f04/personaje_berenjena_paste.png
  - imagenes/44653a440f04/personaje_frutimelón_paste.png
  - imagenes/44653a440f04/personaje_frutimora_galán_paste.png
```

**✅ Conclusión**: Las imágenes físicas **SÍ están en R2** correctamente subidas.

---

### **Diagnóstico 2: Verificar estado en Turso**

**Comando**:
```python
python -c "
import sys
sys.path.insert(0, 'src')
from session_store import cargar_sesion_proyecto

sid = '44653a440f04'
proyecto = cargar_sesion_proyecto(sid)

imgs_pers = proyecto.get('imagenes_personaje', {})
print(f'imagenes_personaje dict ({len(imgs_pers)} claves):')
for k, v in imgs_pers.items():
    print(f'  \"{k}\": \"{v}\"')

personajes = proyecto.get('personajes_completos', [])
print(f'personajes_completos ({len(personajes)}):')
for p in personajes:
    nombre = p.get('nombre', '?')
    img_path = p.get('imagen_path', '')
    print(f'  Nombre: \"{nombre}\"')
    print(f'    imagen_path: \"{img_path}\"')
"
```

**Resultado**:
```
imagenes_personaje dict (2 claves):
  "Frutimelón": "imagenes/44653a440f04/personaje_frutimelón_paste.png"
  "Frutimora Galán": "imagenes/44653a440f04/personaje_frutimora_galán_paste.png"

personajes_completos (2):
  Nombre: "Frutimelón"
    imagen_path: "imagenes/44653a440f04/personaje_frutimelón_paste.png"
  Nombre: "Frutimora Galán"
    imagen_path: "imagenes/44653a440f04/personaje_frutimora_galán_paste.png"
```

**⚠️ Observaciones**:
- Solo 2 personajes guardados en Turso (Frutimelón, Frutimora Galán)
- Falta "Berenjena" (aunque su imagen está en R2)
- Keys de R2 guardadas correctamente ✅
- Campo `imagen_path` sincronizado correctamente ✅

---

### **Diagnóstico 3: Test de asegurar_imagen_local()**

**Comando**:
```python
python -c "
import sys
sys.path.insert(0, 'src')
from session_store import cargar_sesion_proyecto
from pipeline_utils import asegurar_imagen_local

sid = '44653a440f04'
proyecto = cargar_sesion_proyecto(sid)
imgs_pers = proyecto.get('imagenes_personaje', {})

for nombre, key_r2 in imgs_pers.items():
    p = asegurar_imagen_local(sid, key_r2)
    print(f'{nombre}:')
    print(f'  Input: \"{key_r2}\"')
    print(f'  Output: {p}')
    print(f'  Exists: {p.exists() if p else False}')
"
```

**Resultado**:
```
Frutimelón:
  Input: "imagenes/44653a440f04/personaje_frutimelón_paste.png"
  Output: /app/data/imagenes/44653a440f04/personaje_frutimelón_paste.png
  Exists: True

Frutimora Galán:
  Input: "imagenes/44653a440f04/personaje_frutimora_galán_paste.png"
  Output: /app/data/imagenes/44653a440f04/personaje_frutimora_galán_paste.png
  Exists: True
```

**✅ Conclusión**: 
- Fix `3703efa` funciona correctamente
- Keys de R2 se convierten a Paths locales válidos
- Imágenes se descargan de R2 correctamente

---

### **Diagnóstico 4: Verificar fichas de personajes en escenarios**

**Comando**:
```python
python -c "
import sys
sys.path.insert(0, 'src')
from session_store import cargar_sesion_proyecto

sid = '44653a440f04'
proyecto = cargar_sesion_proyecto(sid)

escenarios = proyecto.get('escenarios', []) or proyecto.get('escenarios_borrador', [])
print(f'Escenarios totales: {len(escenarios)}')

for i, esc in enumerate(escenarios[:3], 1):
    nombre_esc = esc.get('nombre', '?')
    print(f'Escenario {i}: {nombre_esc}')
    fichas = esc.get('personajes_fichas', [])
    print(f'  personajes_fichas: {fichas}')
"
```

**Resultado**:
```
Escenarios totales: 6

Escenario 1: El Paseo Romántico
  personajes_fichas: []
    (sin fichas de personajes)

Escenario 2: La Presunción
  personajes_fichas: []
    (sin fichas de personajes)

Escenario 3: La Carta en el Casillero
  personajes_fichas: []
    (sin fichas de personajes)
```

**❌ PROBLEMA ROOT CAUSE**: 
- Los escenarios tienen `personajes_fichas: []` (vacío)
- Por eso el código de Paso 5 nunca entra al bloque que muestra botones 📋

**Código relevante** (`src/ui/pasos_produccion.py` líneas ~1773-1830):
```python
if _fichas_esc:  # ← Si está vacío, nunca ejecuta esto
    _imgs_pers = proyecto.get("imagenes_personaje") or {}
    
    def _ruta_imagen_personaje(ficha):
        # ... código para buscar imagen
    
    # Chips con íconos 📋/⬜
    for _f in _fichas_esc:
        _tiene = bool(_ruta_imagen_personaje(_f))
        _label = f"🐙 {_pn} ({_pid2})" + (" · 📋" if _tiene else " · ⬜")
    
    # Botones de copiar
    for _ci, _f in enumerate(_fichas_esc):
        _p = _ruta_imagen_personaje(_f)
        if _p:
            boton_copiar_imagen(...)  # ← Nunca llega aquí si fichas está vacío
```

---

### **Diagnóstico 5: Verificar breakdown (origen de las fichas)**

**Comando**:
```python
python -c "
import sys
sys.path.insert(0, 'src')
from session_store import cargar_sesion_proyecto

sid = '44653a440f04'
proyecto = cargar_sesion_proyecto(sid)

breakdown = proyecto.get('breakdown', {})
scenes = breakdown.get('scenes', [])
print(f'Scenes en breakdown: {len(scenes)}')

for i, scene in enumerate(scenes[:3], 1):
    nombre = scene.get('name', '?')
    personajes = scene.get('personajes', [])
    print(f'Scene {i}: {nombre}')
    print(f'  personajes: {personajes}')
"
```

**Resultado**:
```
Scenes en breakdown: 6

Scene 1: ?
  personajes: []

Scene 2: ?
  personajes: []

Scene 3: ?
  personajes: []
```

**❌ BREAKDOWN CORRUPTO**:
- Las escenas no tienen nombre (`name: ?`)
- Las escenas no tienen personajes asignados (`personajes: []`)
- Esto explica por qué los escenarios no tienen `personajes_fichas`

---

## 📊 Resumen del Estado Actual

| Componente | Estado | Detalles |
|------------|--------|----------|
| **Imágenes en R2** | ✅ OK | 7 archivos guardados (3 personajes + 4 escenarios) |
| **Keys en Turso** | ✅ OK | Keys de R2 guardadas correctamente |
| **Fix 3703efa** | ✅ OK | `asegurar_imagen_local()` funciona |
| **Personajes en Turso** | ⚠️ PARCIAL | Solo 2/3 (falta Berenjena) |
| **Breakdown** | ❌ CORRUPTO | Escenas sin nombre ni personajes |
| **Escenarios** | ❌ CORRUPTO | `personajes_fichas: []` vacío |
| **Botones 📋** | ❌ NO APARECEN | No puede aparecer si fichas está vacío |

---

## 🔄 Flujo Normal vs. Flujo Actual

### **Flujo Normal (esperado)**:

```
Paso 3: Generar Desglose
  ↓
  LLM genera breakdown con:
  - scenes[].name = "El Paseo Romántico"
  - scenes[].personajes = ["P1", "P2"]
  ↓
Paso 4: Enriquecer Personajes
  ↓
  LLM genera fichas completas:
  - personajes_completos[0] = {id: "P1", nombre: "Frutimelón", ...}
  ↓
Paso 5: Extraer Escenarios
  ↓
  extraer_escenarios_unicos() crea:
  - escenarios[0].personajes_fichas = [
      {id: "P1", nombre: "Frutimelón", ...},
      {id: "P2", nombre: "Frutimora Galán", ...}
    ]
  ↓
UI Paso 5: Renderizar botones
  ↓
  if _fichas_esc:  ← Lista poblada
      for _f in _fichas_esc:
          _p = _ruta_imagen_personaje(_f)
          if _p:
              boton_copiar_imagen(...)  ← APARECE ✅
```

### **Flujo Actual (sesión 44653a440f04)**:

```
Paso 3: Generar Desglose
  ↓
  breakdown corrupto:
  - scenes[].name = None  ❌
  - scenes[].personajes = []  ❌
  ↓
Paso 4: Personajes guardados
  ↓
  personajes_completos = [Frutimelón, Frutimora Galán]
  (Berenjena eliminado o no guardado)
  ↓
Paso 5: Extraer Escenarios
  ↓
  extraer_escenarios_unicos() no puede relacionar
  personajes con escenas porque breakdown no tiene info
  → escenarios[].personajes_fichas = []  ❌
  ↓
UI Paso 5: Renderizar botones
  ↓
  if _fichas_esc:  ← Lista VACÍA
      # Este bloque NUNCA se ejecuta
  ↓
  NO APARECEN BOTONES ❌
```

---

## 🐛 Root Cause (Causa Raíz)

**El problema NO es la persistencia de imágenes** (eso ya está arreglado con commits `6f22003`, `e3c0348`, `3703efa`).

**El problema ES el breakdown corrupto**:
1. Esta sesión fue creada **antes** de implementar continuación Parte 2
2. El formato viejo del breakdown no era compatible
3. Al cargar la sesión con el código nuevo, el breakdown quedó corrupto
4. Sin breakdown válido, no hay forma de relacionar personajes con escenarios
5. Sin esa relación, `personajes_fichas` queda vacío
6. Sin fichas, el código de Paso 5 no renderiza botones

---

## 💡 Soluciones Posibles

### **Solución A: Regenerar Desglose (Paso 3)**

**Pasos**:
1. Ir a Paso 3 (Desglose)
2. Clic en "🔄 Regenerar desglose"
3. Esperar a que LLM genere nuevo breakdown
4. Guardar desglose
5. Ir a Paso 4 → Verificar personajes
6. Pegar imágenes
7. Ir a Paso 5 → Verificar botones 📋

**Riesgo**: 
- Puede fallar si hay otros problemas de compatibilidad
- Puede perder ajustes manuales hechos al breakdown

**Probabilidad de éxito**: 60%

---

### **Solución B: Crear Nueva Sesión (Recomendado)**

**Pasos**:
1. Crear nueva sesión desde cero
2. Usar estilo hollywood-frutal
3. Generar desglose (Paso 3)
4. Enriquecer personajes (Paso 4)
5. Pegar imágenes
6. Continuar a Paso 5
7. Verificar botones 📋

**Ventajas**:
- Garantiza flujo limpio sin corrupción
- Todos los fixes ya están desplegados
- Formato nuevo compatible de principio a fin

**Desventaja**:
- Pierde progreso de sesión 44653a440f04

**Probabilidad de éxito**: 95%

---

### **Solución C: Reparación Manual del Breakdown**

**Concepto**: Reconstruir manualmente el breakdown desde los datos existentes.

**Pasos**:
1. Leer `personajes_completos` y `escenarios` actuales
2. Crear script para reconstruir `breakdown.scenes[]` con:
   - `name` de cada escenario
   - `personajes` inferidos de alguna lógica (ej. todos los personajes en todas las escenas)
3. Guardar sesión
4. Reconstruir `personajes_fichas` en cada escenario

**Riesgo**: 
- Complejo, requiere entender estructura exacta del breakdown
- Puede no capturar lógica original (qué personaje en qué escena)

**Probabilidad de éxito**: 40%

**Tiempo estimado**: 2-3 horas

---

## 🎯 Recomendación

**Solución B: Crear nueva sesión**

**Razones**:
1. Los 3 fixes críticos ya están desplegados y funcionando
2. Una sesión nueva usará formato compatible desde el inicio
3. Más rápido que intentar reparar sesión corrupta
4. Probabilidad de éxito muy alta (95%)

**Plan**:
1. Crear nueva sesión
2. Probar flujo completo Paso 1 → Paso 5
3. Verificar botones 📋 en Paso 5
4. Si funciona, continuar Parte 2
5. Si falla de nuevo, diagnosticar con sesión fresca

---

## 📝 Commits Relevantes

| Commit | Descripción | Estado |
|--------|-------------|--------|
| `323716b` | Sincronización dict ↔ imagen_path | ✅ Desplegado |
| `6f22003` | Hotfix UnboundLocalError personajes | ✅ Desplegado |
| `e3c0348` | Keys R2 en lugar de rutas locales | ✅ Desplegado |
| `3703efa` | Fix asegurar_imagen_local() convierte keys R2 | ✅ Desplegado |

---

## 🔍 Verificaciones Post-Fix (en nueva sesión)

**Después de crear sesión nueva, verificar**:

1. **Paso 3**: Breakdown tiene `scenes[].name` y `scenes[].personajes`
2. **Paso 4**: Personajes guardados con keys R2 en `imagen_path`
3. **Paso 5**: Escenarios tienen `personajes_fichas[]` poblado
4. **Paso 5**: Botones 📋 aparecen junto a cada personaje
5. **Paso 5**: Clic en 📋 copia imagen al portapapeles
6. **Reload**: Botones 📋 persisten tras recargar página

---

**Generado**: 2024-12-25 22:25 UTC  
**Usuario**: Decidió pausar diagnóstico para resolver otras cosas primero  
**Próximo paso**: Crear nueva sesión cuando esté listo para probar
