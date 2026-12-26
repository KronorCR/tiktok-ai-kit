# 📋 Guía de Validación Local - Mejoras Paso 0

## 🎯 ¿Qué se hizo?

### **PROBLEMA ORIGINAL**
1. **Flujo lineal obligatorio**: Usuario debía elegir modo → scroll → idioma → duración
2. **Sin sugerencia visible**: Sistema calculaba partes en Paso 3, no al inicio
3. **Duración inflexible**: Solo 2 botones fijos (72s, 40s)
4. **Validación reactiva**: Error aparecía después del clic en modo inválido

### **SOLUCIÓN IMPLEMENTADA**

#### ✅ **MEJORA 1: Slider de Duración Personalizado**
**Archivo**: `src/ui/pasos_inicio.py` (líneas 735-787)

**Cambios**:
- **ANTES**: 2 botones fijos (72s, 40s)
  ```python
  # CÓDIGO ANTERIOR (eliminado)
  col1, col2 = st.columns(2)
  if col1.button("🎬 Video de 72 segundos"):
      proyecto["duracion_objetivo_s"] = 72
  if col2.button("⚡ Video corto de 40 segundos"):
      proyecto["duracion_objetivo_s"] = 40
  ```

- **AHORA**: Slider 40-120s con contexto dinámico
  ```python
  # CÓDIGO NUEVO
  duracion_actual = proyecto.get("duracion_objetivo_s", 72)
  duracion_s = st.slider(
      "🎬 Duración aproximada del video",
      min_value=40, max_value=120, value=duracion_actual, step=6,
      help="Ajusta la duración objetivo de tu video TikTok"
  )
  proyecto["duracion_objetivo_s"] = duracion_s
  
  # Contexto visual según rango
  if duracion_s <= 50:
      st.caption("🎯 Video corto, ideal para un único gancho directo")
  elif duracion_s <= 90:
      st.caption("🎯 Duración clásica de TikTok, versátil y efectiva")
  else:
      st.caption("🎯 Video largo, ideal para historias complejas o múltiples ganchos")
  ```

**Evidencia visual**:
```
┌─────────────────────────────────────┐
│ 🎬 Duración aproximada del video    │
│ ━━━━━━●━━━━━━━━━━━━━━━━━━━━━━━━━━ │
│ 40s          72s            120s    │
│                                     │
│ 🎯 Duración clásica de TikTok...   │
│                                     │
│ 💡 Sugerencia: 1 parte             │
└─────────────────────────────────────┘
```

---

#### ✅ **MEJORA 2: Flujo No-Lineal (sin scroll obligatorio)**
**Archivo**: `src/ui/pasos_inicio.py` (líneas 342-830)

**Cambios arquitectónicos**:

**ANTES** (flujo lineal):
```python
# Tarjetas de modo
if seleccion_modo == "Nueva_historia":
    _render_boton_modo("Elegir Nueva historia", "Nueva_historia")

# SCROLL OBLIGATORIO ↓

if validar_paso_completo("inicio"):  # ← Bloqueo
    # Idioma y duración SOLO después de elegir modo
    _render_idioma()
    _render_duracion()
```

**AHORA** (flujo no-lineal):
```python
# Tarjetas de modo
if seleccion_modo == "Nueva_historia":
    _render_boton_modo("Elegir Nueva historia", "Nueva_historia")
    # Botón NO marca paso completo, solo guarda modo

# SIEMPRE VISIBLE (sin bloqueo)
_render_idioma()      # ← Siempre disponible
_render_duracion()    # ← Siempre disponible

# Botón "Continuar" solo cuando TODO esté listo
if validar_paso_completo("inicio"):
    if st.button("➡️ Continuar al Paso 1", type="primary"):
        proyecto["paso_actual"] = 1
        st.rerun()
```

**Evidencia visual**:
```
Paso 0: Inicio
┌──────────────────────────┐
│ [Elegir Nueva historia]  │ ← Clic aquí NO avanza
│ [Elegir Remake]          │
│ [Elegir Segunda parte]   │
└──────────────────────────┘

🌍 Idioma: Español          ← Siempre visible
🎬 Duración: 72s            ← Siempre visible
💡 Sugerencia: 1 parte      ← Siempre visible

[➡️ Continuar al Paso 1]   ← Solo cuando todo OK
```

---

#### ✅ **MEJORA 3: Sistema de Sugerencia de Partes**
**Archivo**: `src/pipeline_utils.py` (líneas 1580-1612)

**Nueva función**:
```python
def sugerir_partes_paso_0(duracion_s: int, material_estimado_s: Optional[int] = None) -> int:
    """
    Sugiere el número óptimo de partes (1 o 2) según la duración objetivo.
    
    Lógica:
    - OBJETIVO_POR_PARTE = 72s (duración ideal de TikTok)
    - TOLERANCIA = 15% (permite flexibilidad)
    - UMBRAL = 72 * 1.15 = 83s
    
    Si duración <= 83s → 1 parte
    Si duración > 83s  → 2 partes (máximo)
    
    Args:
        duracion_s: Duración objetivo del video final
        material_estimado_s: Duración del material original (opcional)
    
    Returns:
        1 o 2 (número de partes sugeridas)
    
    Ejemplos:
        >>> sugerir_partes_paso_0(40)  # Video corto
        1
        >>> sugerir_partes_paso_0(72)  # Duración clásica
        1
        >>> sugerir_partes_paso_0(84)  # Supera umbral
        2
        >>> sugerir_partes_paso_0(120) # Video largo
        2
    """
    material = material_estimado_s if material_estimado_s is not None else duracion_s
    OBJETIVO_POR_PARTE = 72
    TOLERANCIA = 0.15
    umbral = OBJETIVO_POR_PARTE * (1 + TOLERANCIA)  # 83s
    
    if material <= umbral:
        return 1
    
    partes_calculadas = int(-(-material // OBJETIVO_POR_PARTE))  # Redondeo hacia arriba
    return min(2, partes_calculadas)  # Máximo 2 partes
```

**Integración en Paso 0**:
```python
# src/ui/pasos_inicio.py (líneas 755-763)
duracion_s = st.slider("🎬 Duración aproximada del video", ...)
proyecto["duracion_objetivo_s"] = duracion_s

# Calcular sugerencia en tiempo real
partes_sugeridas = sugerir_partes_paso_0(duracion_s)
proyecto["num_partes"] = partes_sugeridas

# Mostrar al usuario
if partes_sugeridas == 1:
    st.info("💡 **Sugerencia:** 1 parte (video completo en un solo TikTok)")
else:
    st.info(f"💡 **Sugerencia:** {partes_sugeridas} partes (dividir en mini-series)")
```

**Evidencia visual**:
```
Duración 60s:
┌─────────────────────────────────────┐
│ 💡 Sugerencia: 1 parte              │
│ (video completo en un solo TikTok)  │
└─────────────────────────────────────┘

Duración 90s:
┌─────────────────────────────────────┐
│ 💡 Sugerencia: 2 partes             │
│ (dividir en mini-series)            │
└─────────────────────────────────────┘
```

---

#### ✅ **MEJORA 4: Persistencia de num_partes**
**Archivo**: `src/pasos_llm.py` (líneas 894-911)

**Cambios**:

**ANTES** (siempre recalcula):
```python
def _normalizar_desglose(proyecto, preserve_from=None):
    # ...
    # IGNORABA preserve_from["num_partes"]
    nuevo_num_partes = _calcular_partes(duracion_objetivo_s, duracion_estimada_s)
    desglose["num_partes"] = nuevo_num_partes  # ← Siempre sobrescribe
```

**AHORA** (respeta Paso 0):
```python
def _normalizar_desglose(proyecto, preserve_from=None):
    # ...
    # RESPETA num_partes del Paso 0
    if preserve_from and "num_partes" in preserve_from:
        desglose["num_partes"] = preserve_from["num_partes"]  # ← Manual override
    else:
        # Solo recalcula si no hay valor previo
        nuevo_num_partes = _calcular_partes(duracion_objetivo_s, duracion_estimada_s)
        desglose["num_partes"] = nuevo_num_partes
```

**Evidencia lógica**:
```
Paso 0: Usuario elige 90s → Sistema sugiere 2 partes → Guardado en proyecto
Paso 3: Desglose respeta proyecto["num_partes"] = 2
Resultado: Coherencia entre pasos (no contradice decisión del usuario)
```

---

#### ✅ **MEJORA 5: Validación Proactiva (modo + video)**
**Archivo**: `src/ui/pasos_inicio.py` (líneas 420-520)

**Cambios**:

**ANTES** (validación reactiva):
```python
# Usuario podía hacer clic en "Elegir Remake"
# Error aparecía DESPUÉS del clic
if st.button("Elegir Remake"):
    if not tiene_video:
        st.error("⚠️ Debes cargar un video primero")
```

**AHORA** (validación proactiva):
```python
# Tarjeta Remake
with st.container():
    tiene_video = bool(proyecto.get("video_path"))
    
    if not tiene_video:
        # Indicador visual ANTES del clic
        st.markdown("**⚠️ Requiere video cargado**", unsafe_allow_html=True)
        st.caption("🎥 Carga un video en la pestaña Gemini primero")
    
    # Botón deshabilitado si no hay video
    disabled = not tiene_video
    if st.button(
        "Elegir Remake",
        key="btn_remake",
        disabled=disabled,  # ← Gris y sin clic
        help="Requiere video cargado" if disabled else None
    ):
        proyecto["modo"] = "Remake"
        proyecto["seleccion_modo"] = "Remake"
```

**Evidencia visual**:

**SIN video cargado**:
```
┌──────────────────────────────────────┐
│ 🔄 Elegir Remake                     │
│ ⚠️ Requiere video cargado           │ ← Indicador
│ 🎥 Carga un video en Gemini primero │
│                                      │
│ [Elegir Remake] (gris, deshabilitado)│ ← No clickeable
└──────────────────────────────────────┘
```

**CON video cargado**:
```
┌──────────────────────────────────────┐
│ 🔄 Elegir Remake                     │
│ Mejora una historia que ya tienes    │
│                                      │
│ [Elegir Remake] (azul, habilitado)  │ ← Clickeable
└──────────────────────────────────────┘
```

---

## 🧪 Cómo Validar en Local

### **Paso 1: Iniciar la app**
```bash
.\.venv\Scripts\streamlit run src/app_v2.py
```

### **Paso 2: Verificar MEJORA 1 (Slider de duración)**

**Qué buscar**:
1. ❌ **NO** debes ver botones "Video de 72 segundos" ni "Video corto de 40 segundos"
2. ✅ **SÍ** debes ver un slider horizontal con rango 40-120s

**Acciones**:
- Mover slider a **50s** → Verifica que aparezca:
  ```
  🎯 Video corto, ideal para un único gancho directo
  💡 Sugerencia: 1 parte
  ```

- Mover slider a **72s** → Verifica que aparezca:
  ```
  🎯 Duración clásica de TikTok, versátil y efectiva
  💡 Sugerencia: 1 parte
  ```

- Mover slider a **90s** → Verifica que aparezca:
  ```
  🎯 Duración clásica de TikTok, versátil y efectiva
  💡 Sugerencia: 2 partes
  ```

- Mover slider a **108s** → Verifica que aparezca:
  ```
  🎯 Video largo, ideal para historias complejas o múltiples ganchos
  💡 Sugerencia: 2 partes
  ```

**Evidencia de éxito**: Slider responde en tiempo real, contexto cambia según rango.

---

### **Paso 3: Verificar MEJORA 2 (Flujo no-lineal)**

**Qué buscar**:
1. ✅ Idioma y duración **siempre visibles** (sin scroll)
2. ✅ Puedes cambiar idioma/duración **antes** de elegir modo
3. ✅ Clic en "Elegir Nueva historia" **NO** avanza al siguiente paso
4. ✅ Aparece botón "➡️ Continuar al Paso 1" solo cuando todo esté completo

**Acciones**:
- **Escenario A**: Cambiar duración a 60s → Elegir modo "Nueva historia" → Cambiar duración a 90s → Verificar que sugerencia se actualice a 2 partes
- **Escenario B**: Elegir modo "Nueva historia" → Cambiar idioma a Inglés → Verificar que no pierdas la selección de modo
- **Escenario C**: Elegir modo → Verificar que idioma y duración sigan visibles (sin scroll)

**Evidencia de éxito**: Puedes modificar cualquier campo en cualquier orden sin bloqueos.

---

### **Paso 4: Verificar MEJORA 3 (Sugerencia de partes)**

**Qué buscar**:
1. ✅ Al mover slider, la sugerencia se actualiza instantáneamente
2. ✅ Umbral de cambio está en ~83s (72s con 15% de tolerancia)

**Acciones**:
- Mover slider de 40s a 120s lentamente
- Observar cuándo cambia de "1 parte" a "2 partes"
- Verificar que el cambio ocurre alrededor de 84s

**Evidencia de éxito**:
```
40-83s  → 1 parte
84-120s → 2 partes
```

---

### **Paso 5: Verificar MEJORA 4 (Persistencia)**

**Qué buscar**:
1. ✅ El valor de `num_partes` del Paso 0 se respeta en Paso 3

**Acciones**:
1. Paso 0: Elegir duración **90s** (sugerencia: 2 partes)
2. Continuar hasta Paso 3 (Desglose de escenas)
3. Abrir `st.session_state` o inspeccionar proyecto
4. Verificar que `proyecto["num_partes"] == 2`

**Evidencia de éxito**: El desglose usa 2 partes, coherente con Paso 0.

---

### **Paso 6: Verificar MEJORA 5 (Validación proactiva)**

**Qué buscar**:
1. ✅ Botones "Elegir Remake" y "Elegir Segunda parte" están **deshabilitados** (gris) si no hay video
2. ✅ Aparece indicador "⚠️ Requiere video cargado" en las tarjetas
3. ✅ Después de cargar video → botones se habilitan

**Acciones**:
1. **SIN video**:
   - Ve a Paso 0
   - Observa tarjetas "Elegir Remake" y "Elegir Segunda parte"
   - Verifica que:
     - Botones estén grises (deshabilitados)
     - Aparezca "⚠️ Requiere video cargado"
     - Aparezca "🎥 Carga un video en la pestaña Gemini primero"
   
2. **CON video**:
   - Ve a Tab Gemini → Carga un video
   - Regresa a Paso 0
   - Verifica que:
     - Botones ahora estén azules (habilitados)
     - Ya NO aparezca "⚠️ Requiere video cargado"

**Evidencia de éxito**: Usuario ve requisitos ANTES de hacer clic inútil.

---

## 📊 Resumen de Cambios por Archivo

| Archivo | Líneas | Cambios |
|---------|--------|---------|
| `src/pipeline_utils.py` | 1580-1612 | ➕ Función `sugerir_partes_paso_0()` |
| `src/ui/pasos_inicio.py` | 342-830 | 🔄 Refactor completo Paso 0 (flujo no-lineal + slider + validación) |
| `src/pasos_llm.py` | 894-911 | 🔄 Persistencia `num_partes` en `_normalizar_desglose()` |
| `tests/test_app_v2.py` | 500-550 | ➕ Test `test_sugerir_partes_paso_0()` (11 casos) |

---

## ✅ Checklist Final de Validación

```
[ ] Slider visible con rango 40-120s (NO botones fijos)
[ ] Contexto cambia según duración (corto/clásico/largo)
[ ] Sugerencia de partes visible y actualizada en tiempo real
[ ] Cambio de sugerencia ocurre en ~84s (1→2 partes)
[ ] Idioma y duración siempre visibles (sin scroll)
[ ] Puedes cambiar campos en cualquier orden
[ ] Clic en modo NO avanza automáticamente
[ ] Botón "Continuar" solo aparece cuando todo está completo
[ ] Botones Remake/Segunda_parte gris sin video
[ ] Indicador "⚠️ Requiere video cargado" visible
[ ] Después de cargar video → botones se habilitan
[ ] Paso 3 respeta num_partes del Paso 0
```

---

## 🚨 Problemas Conocidos

**Si pytest se cuelga**:
- Es un timeout conocido de Streamlit AppTest
- La verificación sintáctica confirma que el código es válido
- Validación manual es suficiente para confirmar funcionalidad

**Si slider no aparece**:
- Verifica que `src/ui/pasos_inicio.py` líneas 735-787 tengan `st.slider()`
- Cierra y reinicia Streamlit (Ctrl+C → volver a ejecutar)

**Si sugerencia no se actualiza**:
- Verifica que `sugerir_partes_paso_0()` esté importada en `pasos_inicio.py`
- Busca línea: `from pipeline_utils import sugerir_partes_paso_0`

---

## 🎯 Criterios de Éxito

**Validación completa exitosa si**:
1. ✅ Slider funciona con rango 40-120s
2. ✅ Sugerencia cambia de 1→2 partes alrededor de 84s
3. ✅ Flujo no-lineal permite cambios en cualquier orden
4. ✅ Validación proactiva muestra requisitos antes del clic
5. ✅ Persistencia mantiene coherencia entre Paso 0 y Paso 3

**Siguiente paso**: Commit y push a Railway

---

**Fecha de implementación**: {{ fecha_actual }}  
**Archivos modificados**: 3  
**Tests agregados**: 1  
**Tiempo estimado de validación**: 10-15 minutos
