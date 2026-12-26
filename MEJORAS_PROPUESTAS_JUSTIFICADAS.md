# 🎯 Mejoras Propuestas Justificadas

**Fecha:** 2025-01-23  
**Contexto:** Post-implementación Fases 1 y 2  
**Análisis:** Código + UX + Flujo de prompts

---

## 📊 Análisis realizado

He revisado:
1. ✅ Código completo de `pasos_inicio.py` (Paso 0, 1, 2)
2. ✅ Flujo de prompts en `llm/steps.py`
3. ✅ Lógica de sugerencia de partes en `pasos_llm.py`
4. ✅ Experiencia de usuario actual
5. ✅ Consistencia con reglas del proyecto (AGENTS.md)

---

## 🎯 Mejoras identificadas

### **MEJORA 1: Slider de duración personalizada (UX crítica)**

#### **Problema actual:**
Usuario solo tiene 2 opciones fijas:
- Largo: 72s
- Corto: 40s

**¿Qué pasa si quiere 60s? ¿O 90s?**
→ No puede elegir, está forzado a 72s o 40s

#### **Evidencia en código:**
```python
# pasos_inicio.py línea 740-780
if st.button("Elegir más de 1 min"):
    proyecto["duracion_s"] = 72  # ❌ Fijo, no personalizable

if st.button("Elegir menos de 10K"):
    proyecto["duracion_s"] = 40  # ❌ Fijo, no personalizable
```

#### **Impacto:**
- **UX:** Rigidez (usuario no puede ajustar según su contenido)
- **Negocio:** Videos de 60s o 90s son comunes en TikTok (rango 40-120s)
- **Producto:** Sistema de partes pierde valor (siempre sugiere 1 parte con 72s)

#### **Solución propuesta:**
Agregar **slider opcional** después de elegir modo:

```python
# Paso 3️⃣: Duración
duracion_modo = st.radio(
    "¿Qué duración objetivo?",
    options=["corto", "largo", "personalizada"],
    format_func=lambda x: {
        "corto": "Corto <10K (~40s)",
        "largo": "Largo 1+ min (~72s)",
        "personalizada": "Personalizada (ajustar manualmente)"
    }[x],
    horizontal=True,
)

if duracion_modo == "personalizada":
    duracion_s = st.slider(
        "Duración objetivo (segundos)",
        min_value=40,
        max_value=120,
        value=proyecto.get("duracion_s", 72),
        step=6,  # Múltiplos de 6s (típico de escenas)
        help="Rango óptimo: 40-90s por parte"
    )
elif duracion_modo == "largo":
    duracion_s = 72
else:
    duracion_s = 40

proyecto["duracion_s"] = duracion_s
proyecto["duracion_modo"] = duracion_modo
```

**Resultado:**
- Usuario ve sugerencia en tiempo real: "💡 Con 90s, recomendamos 2 partes"
- Flexibilidad sin complejidad (slider oculto hasta que elija "personalizada")
- Sistema de partes cobra sentido (90s→2 partes, 60s→1 parte)

#### **Justificación:**
- **Prioridad:** ALTA (bloqueador para videos medios 60-90s)
- **Esfuerzo:** 15 minutos (agregar radio + slider condicional)
- **Riesgo:** BAJO (no rompe flujo existente, solo agrega opción)

---

### **MEJORA 2: Validación proactiva de modo+video (UX menor)**

#### **Problema actual:**
Usuario puede hacer clic en "Elegir Remake" sin video:

```python
# pasos_inicio.py línea 620
if st.button("Elegir Remake"):
    if video_remake:
        # Guardar modo
    else:
        st.warning("Sube o selecciona un video...")  # ❌ Reactivo
```

**UX:** Usuario hace clic → error → frustración

#### **Solución propuesta:**
**Deshabilitar botón** si no hay video (proactivo):

```python
video_ok = video_remake is not None

if st.button(
    "Elegir Remake",
    key="btn_modo_remake",
    type="primary" if es_activo else "secondary",
    disabled=not video_ok,  # ✅ Proactivo
    use_container_width=True,
):
    # Ya no necesita if video_remake (siempre True aquí)
    if proyecto.get("video_referencia") != video_remake or proyecto.get("modo") != "remake":
        invalidar_desde(proyecto, "inicio")
    
    proyecto["modo"] = "remake"
    proyecto["video_referencia"] = video_remake
    guardar_sesion_proyecto(proyecto)
    st.rerun()

# Mostrar hint si disabled
if not video_ok:
    st.caption("⚠️ Sube un video para habilitar este modo")
```

**Resultado:**
- Botón gris (disabled) hasta que suba video
- Caption explicativo: "⚠️ Sube un video para habilitar este modo"
- Usuario ve restricción ANTES de hacer clic (menos frustración)

#### **Justificación:**
- **Prioridad:** MEDIA (mejora UX pero no bloqueador)
- **Esfuerzo:** 10 minutos (agregar `disabled` + caption)
- **Riesgo:** BAJO (mejora UX sin cambiar lógica)

---

### **MEJORA 3: Consistencia en sugerencia de partes (coherencia)**

#### **Problema actual:**
Sugerencia de partes aparece **DESPUÉS** de elegir duración:

```python
# pasos_inicio.py línea 820
# Usuario elige duración (botones)
# ...
# Sugerencia aparece DESPUÉS (línea 825)
st.info(f"💡 Con {proyecto['duracion_s']}s, recomendamos {partes_sug} parte(s)")
```

**UX:** Usuario no ve sugerencia ANTES de elegir (información tardía)

#### **Solución propuesta:**
Mostrar sugerencia **DENTRO** de cada tarjeta de duración:

```python
with col_d1:
    st.markdown(f"""
        <div style="...">
            <span>MÁS DE 1 MIN</span>
            <div>Videos de más de 1 min</div>
            <div>66 a 90 segundos por parte, 8 a 12 escenas.</div>
            
            <!-- ✅ Agregar sugerencia aquí -->
            <div style="margin-top:8px; padding-top:8px; border-top:1px solid rgba(255,255,255,0.1);">
                <span style="font-size:12px;">💡 Recomendamos</span>
                <strong style="font-size:14px;">1 parte</strong>
            </div>
        </div>
    """)
    
    if st.button("Elegir más de 1 min", ...):
        ...
```

**Resultado:**
- Sugerencia visible ANTES de elegir (información anticipada)
- Usuario compara: "72s→1 parte" vs "40s→1 parte"
- Decisión informada (sin necesidad de hacer clic primero)

#### **Justificación:**
- **Prioridad:** BAJA (nice to have, no crítico)
- **Esfuerzo:** 20 minutos (modificar HTML de tarjetas)
- **Riesgo:** MEDIO (requiere ajustar CSS, puede afectar diseño)

---

### **MEJORA 4: Persistencia de sugerencia en desglose (lógica)**

#### **Problema potencial:**
Usuario elige duración en Paso 0 → `num_partes=1`  
Luego en Paso 3 (desglose) → `_calcular_partes()` recalcula y puede sobrescribir

**Evidencia en código:**
```python
# pasos_llm.py línea 899
partes_sugeridas = _calcular_partes(total_sec_original, _objetivo)
# ❌ No respeta proyecto["num_partes"] del Paso 0
```

#### **Solución propuesta:**
Respetar `num_partes` del Paso 0 si existe:

```python
# pasos_llm.py línea 894 (dentro de _normalizar_desglose)
partes_sugeridas: int = 1
aviso_multipart: Optional[str] = None

# ✅ Respetar elección del usuario en Paso 0
partes_previas = (preserve_from or {}).get("num_partes")
if partes_previas and partes_previas > 1:
    partes_sugeridas = partes_previas
    aviso_multipart = (
        f"Manteniendo {partes_previas} partes según tu configuración inicial. "
        f"El desglose tiene {len(scenes)} escenas ({total_sec_original}s)."
    )
elif duracion_objetivo_s:
    _objetivo = int(duracion_objetivo_s)
    if _objetivo > 0 and total_sec_original > _objetivo * 1.15:
        partes_sugeridas = _calcular_partes(total_sec_original, _objetivo)
        aviso_multipart = (
            f"Esta historia tiene {len(scenes)} escenas ({total_sec_original}s). "
            f"Tu objetivo es {_objetivo}s. "
            f"Se recomienda dividirla en {partes_sugeridas} partes..."
        )
```

**Resultado:**
- Si usuario ya eligió `num_partes=2` en Paso 0 → se respeta
- Si no eligió (sesiones viejas) → se calcula automáticamente
- Aviso explica origen de la decisión (manual vs automática)

#### **Justificación:**
- **Prioridad:** ALTA (coherencia entre pasos)
- **Esfuerzo:** 15 minutos (agregar guard en `_normalizar_desglose`)
- **Riesgo:** BAJO (mejora lógica sin romper flujo)

---

### **MEJORA 5: Tooltip explicativo en sugerencia (educación)**

#### **Problema actual:**
Sugerencia dice "recomendamos X partes" pero no explica **por qué**:

```python
st.info(f"💡 Con {proyecto['duracion_s']}s, recomendamos {partes_sug} parte(s)")
```

**UX:** Usuario no entiende criterio (¿por qué 2 partes con 90s?)

#### **Solución propuesta:**
Agregar tooltip educativo:

```python
partes_sug = sugerir_partes_paso_0(int(proyecto["duracion_s"]))

if partes_sug == 1:
    explicacion = "El rango óptimo por parte es 60-83s. Tu duración cabe en una sola parte."
else:
    explicacion = f"Tu duración supera 83s (umbral 72s × 1.15). Dividir en {partes_sug} partes mantiene escenas de 6-8s cada una."

st.info(f"💡 Con {proyecto['duracion_s']}s, recomendamos **{partes_sug} parte{'s' if partes_sug > 1 else ''}**")
st.caption(explicacion)
```

**Resultado:**
- Usuario entiende criterio (educación)
- Transparencia (no es magia, es lógica)
- Confianza en sugerencias del sistema

#### **Justificación:**
- **Prioridad:** BAJA (nice to have, no crítico)
- **Esfuerzo:** 10 minutos (agregar caption)
- **Riesgo:** BAJO (solo agrega texto)

---

## 📊 Resumen de prioridades

| Mejora | Prioridad | Esfuerzo | Riesgo | Impacto | Recomendación |
|--------|-----------|----------|--------|---------|---------------|
| **1. Slider personalizado** | 🔴 ALTA | 15 min | BAJO | 🎯 Crítico | ✅ **IMPLEMENTAR** |
| **2. Validación proactiva** | 🟡 MEDIA | 10 min | BAJO | 👍 Bueno | ✅ Implementar |
| **3. Sugerencia en tarjetas** | 🟢 BAJA | 20 min | MEDIO | 👌 Menor | ⏭️ Opcional |
| **4. Persistencia num_partes** | 🔴 ALTA | 15 min | BAJO | 🎯 Crítico | ✅ **IMPLEMENTAR** |
| **5. Tooltip explicativo** | 🟢 BAJA | 10 min | BAJO | 👌 Menor | ⏭️ Opcional |

---

## 🎯 Recomendación final

### **Implementar AHORA (Fase 2.5):**
1. ✅ **MEJORA 1:** Slider de duración personalizada (crítico para UX)
2. ✅ **MEJORA 4:** Persistencia de `num_partes` en desglose (crítico para coherencia)

**Razón:** Ambas son críticas y de bajo riesgo (30 min total)

### **Implementar DESPUÉS (Fase 3):**
3. ⏭️ **MEJORA 2:** Validación proactiva (mejora UX menor)
4. ⏭️ **MEJORA 5:** Tooltip explicativo (educación)

**Razón:** Son mejoras menores que pueden esperar

### **Evaluar luego (backlog):**
5. ⏭️ **MEJORA 3:** Sugerencia en tarjetas (requiere ajuste CSS, riesgo medio)

**Razón:** Requiere más esfuerzo y puede afectar diseño visual

---

## 🔧 Implementación propuesta (Mejora 1 + 4)

### **Código Mejora 1 (Slider personalizado):**

```python
# pasos_inicio.py línea ~735 (reemplazar sección duración)

st.markdown("### 3️⃣ ¿Qué duración quieres para tus videos?")

# Radio para elegir modo de duración
duracion_modo_actual = proyecto.get("duracion_modo", "largo")
duracion_modo = st.radio(
    "Elige tu rango de duración:",
    options=["largo", "corto", "personalizada"],
    index=["largo", "corto", "personalizada"].index(duracion_modo_actual) if duracion_modo_actual in ["largo", "corto", "personalizada"] else 0,
    format_func=lambda x: {
        "largo": "📹 Largo: >1 min (66-90s)",
        "corto": "🎬 Corto: <10K (~40s)",
        "personalizada": "⚙️ Personalizada (ajustar manualmente)"
    }[x],
    horizontal=True,
    key="v2_radio_duracion_modo",
)

# Según modo elegido, mostrar valor o slider
if duracion_modo == "personalizada":
    duracion_s = st.slider(
        "Duración objetivo (segundos)",
        min_value=40,
        max_value=120,
        value=int(proyecto.get("duracion_s", 72)),
        step=6,
        help="Rango óptimo: 40-90s por parte. Múltiplos de 6s alinean con escenas típicas.",
        key="v2_slider_duracion_personalizada",
    )
elif duracion_modo == "largo":
    duracion_s = 72
    st.caption("Duración fija: **72 segundos** (formato clásico TikTok >1 min)")
else:  # corto
    duracion_s = 40
    st.caption("Duración fija: **40 segundos** (óptimo para cuentas <10K seguidores)")

# Guardar si cambió
if proyecto.get("duracion_s") != duracion_s or proyecto.get("duracion_modo") != duracion_modo:
    proyecto["duracion_s"] = duracion_s
    proyecto["duracion_modo"] = duracion_modo
    
    # Recalcular sugerencia de partes
    from pipeline_utils import sugerir_partes_paso_0
    proyecto["num_partes"] = sugerir_partes_paso_0(duracion_s)
    
    guardar_sesion_proyecto(proyecto)

# Mostrar sugerencia (siempre visible)
if proyecto.get("duracion_s"):
    from pipeline_utils import sugerir_partes_paso_0
    partes_sug = sugerir_partes_paso_0(int(proyecto["duracion_s"]))
    st.info(f"💡 Con {proyecto['duracion_s']}s, recomendamos **{partes_sug} parte{'s' if partes_sug > 1 else ''}**")
```

### **Código Mejora 4 (Persistencia en desglose):**

```python
# pasos_llm.py línea ~894 (dentro de _normalizar_desglose)

# Advertencia de multipart: si el total ORIGINAL supera el objetivo en más del 15%.
partes_sugeridas: int = 1
aviso_multipart: Optional[str] = None

# ✅ MEJORA 4: Respetar elección del usuario en Paso 0
partes_previas = (preserve_from or {}).get("num_partes")

if partes_previas and partes_previas > 1:
    # Usuario ya eligió en Paso 0, respetar su decisión
    partes_sugeridas = partes_previas
    aviso_multipart = (
        f"Manteniendo {partes_previas} partes según tu configuración inicial. "
        f"Esta historia tiene {len(scenes)} escenas ({total_sec_original}s). "
        f"Tu objetivo es {duracion_objetivo_s or 'no especificado'}s."
    )
elif duracion_objetivo_s:
    # Calcular automáticamente si no hay elección previa
    _objetivo = int(duracion_objetivo_s)
    if _objetivo > 0 and total_sec_original > _objetivo * 1.15:
        partes_sugeridas = _calcular_partes(total_sec_original, _objetivo)
        aviso_multipart = (
            f"Esta historia tiene {len(scenes)} escenas ({total_sec_original}s duración total). "
            f"Tu objetivo es {_objetivo}s. "
            f"Se recomienda dividirla en {partes_sugeridas} partes con continuidad "
            f"para mantener escenas de 6-8s."
        )
```

---

## ✅ Beneficios de implementar Mejora 1 + 4

### **UX:**
- ✅ Usuario puede elegir 60s, 90s, 108s (cualquier múltiplo de 6s)
- ✅ Sugerencia de partes cobra sentido real (90s→2 partes, 60s→1 parte)
- ✅ Coherencia entre Paso 0 y Paso 3 (desglose respeta elección)

### **Producto:**
- ✅ Flexibilidad sin complejidad (slider oculto hasta "personalizada")
- ✅ Sistema de partes útil (no siempre 1 parte con 72s fijo)
- ✅ Mejor alineación con duraciones reales de TikTok (40-120s)

### **Código:**
- ✅ Lógica clara (radio + slider condicional)
- ✅ Persistencia correcta (`num_partes` respetado en desglose)
- ✅ Sin duplicación (reutiliza `sugerir_partes_paso_0`)

---

## 🚀 Plan de acción

### **Fase 2.5 (ahora - 30 min):**
1. Implementar MEJORA 1 (slider personalizado)
2. Implementar MEJORA 4 (persistencia num_partes)
3. Ejecutar tests funcionales
4. Validar UI manualmente

### **Fase 3 (después - 20 min):**
5. Implementar MEJORA 2 (validación proactiva)
6. Implementar MEJORA 5 (tooltip explicativo)

### **Backlog:**
7. Evaluar MEJORA 3 (sugerencia en tarjetas) - requiere diseño

---

¿Quieres que implemente las Mejoras 1 y 4 ahora (30 minutos)?
