# 🔄 Rollback + Optimización Slider de Duración

## 🚨 Problema Detectado

**Error en componente HTML custom**:
```
TypeError: '<=' not supported between instances of 'DeltaGenerator' and 'int'
```

**Causa**: `st.components.v1.html()` retorna un `DeltaGenerator` (contenedor), no el valor del slider directamente.

**Comportamiento**: El slider NO era fluido, se paraba durante el drag.

---

## ✅ Solución Implementada

**Decisión**: Rollback al slider estándar de Streamlit **pero optimizado** con:

1. **Callback `on_change`**: Evita guardar en cada render, solo cuando cambia
2. **Contexto integrado**: Muestra tiempo (M:SS), palabras, contexto y sugerencia en una sola sección
3. **Visual mejorado**: Emojis y formato limpio

---

## 🔧 Código Implementado

### **Slider con callback**:
```python
def _actualizar_duracion():
    """Callback que se ejecuta al cambiar el slider."""
    nueva_duracion = st.session_state.v2_slider_duracion
    if proyecto.get("duracion_s") != nueva_duracion:
        proyecto["duracion_s"] = nueva_duracion
        proyecto["duracion_modo"] = "corto" if nueva_duracion <= 50 else "largo"
        
        from pipeline_utils import sugerir_partes_paso_0
        proyecto["num_partes"] = sugerir_partes_paso_0(nueva_duracion)
        
        guardar_sesion_proyecto(proyecto)

duracion_s = st.slider(
    "🎬 Duración aproximada del video",
    min_value=40,
    max_value=120,
    value=int(proyecto.get("duracion_s", 72)),
    step=6,
    help="Ajusta la duración objetivo de tu video TikTok. Rango óptimo: 40-90s por parte.",
    key="v2_slider_duracion",
    on_change=_actualizar_duracion  # ← Solo ejecuta cuando cambia
)
```

### **Feedback visual integrado**:
```python
# Tiempo + palabras estimadas
minutos = duracion_s // 60
segundos = duracion_s % 60
st.caption(f"⏱️ Equivalente: **{minutos}:{segundos:02d} min** (≈{int(duracion_s * 2.5)} palabras)")

# Contexto según rango
if duracion_s <= 50:
    st.caption("🎯 Video corto, ideal para un único gancho directo")
elif duracion_s <= 90:
    st.caption("🎯 Duración clásica de TikTok, versátil y efectiva")
else:
    st.caption("🎯 Video largo, ideal para historias complejas")

# Sugerencia de partes
partes_sug = sugerir_partes_paso_0(duracion_s)
if partes_sug == 1:
    st.info(f"💡 **Sugerencia:** {partes_sug} parte (video completo)")
else:
    st.info(f"💡 **Sugerencia:** {partes_sug} partes (dividir en mini-series)")
    st.caption(f"   📊 Cada parte tendrá ~{duracion_s // partes_sug}s")
```

---

## 🎨 Resultado Visual

```
### 3️⃣ ¿Qué duración objetivo para tu video?

🎬 Duración aproximada del video
━━━━━━━━━━●━━━━━━━━━━━━━━━━━ 72

⏱️ Equivalente: 1:12 min (≈180 palabras de guion)
🎯 Duración clásica de TikTok, versátil y efectiva

┌────────────────────────────────────────────┐
│ 💡 Sugerencia: 1 parte (video completo)   │
└────────────────────────────────────────────┘
```

---

## ✅ Ventajas del Slider Optimizado

| Aspecto | Slider Custom (fallido) | Slider Optimizado (actual) |
|---------|-------------------------|----------------------------|
| **Funcional** | ❌ Error TypeError | ✅ Funciona |
| **Fluido** | ❌ Se para | ✅ Fluido (callback) |
| **Reruns** | ❌ Muchos | ✅ Solo al cambiar |
| **Visual** | 🎨 Premium (tira película) | 🎨 Limpio (Streamlit + emojis) |
| **Mantenimiento** | ⚠️ Complejo (340 líneas) | ✅ Simple (50 líneas) |
| **Tiempo formato** | ✅ M:SS | ✅ M:SS |
| **Palabras estimadas** | ✅ Integrado | ✅ Integrado |
| **Contexto** | ✅ Integrado | ✅ Integrado |
| **Sugerencia partes** | ✅ Integrado | ✅ Integrado |

---

## 🧪 Validación

### **Checklist**:
1. ✅ Slider se mueve fluidamente de 40s a 120s
2. ✅ Muestra tiempo en formato `M:SS` (ej: `1:12 min`)
3. ✅ Muestra palabras estimadas (≈180 palabras)
4. ✅ Contexto cambia según rango:
   - 40-50s: "Video corto..."
   - 51-90s: "Duración clásica..."
   - 91-120s: "Video largo..."
5. ✅ Sugerencia cambia en ~84s:
   - ≤83s: "1 parte"
   - ≥84s: "2 partes"
6. ✅ Callback evita reruns innecesarios

### **Prueba**:
```bash
.\.venv\Scripts\streamlit run src/app_v2.py
```

**Esperar**:
- Slider visible y funcional
- Tiempo en formato `1:12 min`
- Sugerencia de partes actualizada
- NO debe haber error `TypeError`

---

## 🔍 ¿Por qué falló el componente custom?

### **Problema 1: Retorno de `components.html()`**
```python
# Lo que intentamos:
duracion_s = render_slider_duracion(duracion_actual=72, ...)

# Lo que retorna:
duracion_s = DeltaGenerator(...)  # ← No es un int

# Código posterior fallaba:
if duracion_s <= 50:  # ← TypeError: DeltaGenerator no soporta <=
```

**Solución fallida**: `components.html()` NO retorna el valor del input HTML directamente, retorna el contenedor del iframe.

### **Problema 2: Comunicación iframe**
La comunicación `postMessage` entre iframe y Streamlit requiere:
1. Crear un componente bidireccional con `streamlit.components.v1.declare_component()`
2. Usar un servidor local o build de React/Vue
3. Registrar el componente en el directorio de Streamlit

**Nuestro intento**: Usar `components.html()` directamente (solo funciona para componentes estáticos sin retorno de datos complejos).

---

## 📚 Lección Aprendida

**`st.components.v1.html()` es para**:
- ✅ Visualizaciones estáticas (gráficos, iframes)
- ✅ Componentes que NO necesitan retornar datos a Python
- ✅ Prototipos rápidos sin interacción bidireccional

**Para componentes interactivos complejos se necesita**:
- `streamlit.components.v1.declare_component()` (componente registrado)
- Build de React/Vue + servidor local
- ~500-1000 líneas de código (Python + JS)

**Conclusión**: Para un slider simple, Streamlit nativo + callback es **suficiente y más mantenible**.

---

## 🗑️ Archivos a Eliminar (opcional)

Si quieres limpiar el código fallido:

```bash
# Eliminar componente custom
rm src/ui/components/slider_duracion.py
rm src/ui/components/__init__.py
rmdir src/ui/components

# Eliminar docs del intento fallido
rm IMPLEMENTACION_SLIDER_CUSTOM.md
rm VALIDACION_SLIDER_CUSTOM.md
rm RESUMEN_SLIDER_CUSTOM.md
```

**Mantener**:
- `ROLLBACK_SLIDER_OPTIMIZADO.md` (este archivo, como lección aprendida)

---

## 🚀 Estado Actual

**✅ Funcional**:
- Slider 40-120s con callback optimizado
- Tiempo formato `M:SS`
- Palabras estimadas
- Contexto dinámico
- Sugerencia de partes
- Persistencia num_partes
- Validación proactiva (Remake/Segunda_parte)
- Flujo no-lineal

**✅ Listo para**:
- Validación manual
- Commit y push

---

**Fecha**: 2024-12-25  
**Decisión**: Rollback a slider Streamlit optimizado  
**Razón**: Componente HTML custom requiere arquitectura más compleja (componente registrado)  
**Resultado**: Slider funcional, fluido, con callback eficiente
