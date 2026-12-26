# 🎯 Análisis Completo de Mejoras - Versión 2

**Fecha:** 2025-01-23  
**Contexto:** Post-implementación completa  
**Análisis:** Código + UX + Lógica + Coherencia

---

## 🔍 Análisis profundo del sistema

He analizado:
1. ✅ Flujo completo Paso 0 → Paso 1 → Paso 2 → Paso 3
2. ✅ Lógica de sugerencia de partes (Paso 0 vs Paso 3)
3. ✅ Validaciones y flujo de errores
4. ✅ Consistencia de datos entre pasos
5. ✅ Experiencia de usuario punto por punto

---

## 🎯 MEJORAS IDENTIFICADAS (8 mejoras)

---

### **MEJORA 1: Slider de duración personalizada** ⭐⭐⭐

#### **Problema identificado:**
Actualmente solo hay **2 opciones fijas**:
- Botón "Largo >1 min" → 72s fijo
- Botón "Corto <10K" → 40s fijo

**¿Qué pasa si el usuario quiere:**
- 60s (1 minuto exacto)
- 90s (1:30, común en TikTok)
- 108s (1:48, duración óptima para algunas audiencias)

→ **NO PUEDE**, está forzado a elegir 72s o 40s

#### **Evidencia:**
```python
# pasos_inicio.py línea 760
if st.button("Elegir más de 1 min"):
    proyecto["duracion_s"] = 72  # ❌ FIJO, no ajustable
```

#### **Impacto en negocio:**
- TikTok permite videos de **15s a 10 minutos**
- Rango óptimo para viralidad: **40-120s**
- Usuario con contenido de 90s está forzado a elegir 72s (inexacto)
- Sistema de partes pierde utilidad (siempre 72s → 1 parte)

#### **Solución propuesta:**

**Reemplazar botones fijos por SLIDER ÚNICO:**

```python
st.markdown("### 3️⃣ ¿Qué duración objetivo para tu video?")

# Slider de 40 a 120 segundos (rango óptimo TikTok)
duracion_s = st.slider(
    "Duración en segundos",
    min_value=40,
    max_value=120,
    value=int(proyecto.get("duracion_s", 72)),
    step=6,  # Múltiplos de 6s (alinea con duración típica de escenas)
    help="📊 Rango óptimo: 40-90s por parte. TikTok permite hasta 10 min.",
    key="v2_slider_duracion",
)

# Mostrar equivalente en minutos
minutos = duracion_s // 60
segundos = duracion_s % 60
st.caption(f"⏱️ {minutos}:{segundos:02d} min" if minutos > 0 else f"⏱️ {segundos}s")

# Mostrar contexto según valor
if duracion_s <= 50:
    st.caption("📌 Ideal para cuentas <10K seguidores (contenido corto, directo)")
elif duracion_s <= 90:
    st.caption("📌 Formato clásico TikTok (narrativa completa en 1-1.5 min)")
else:
    st.caption("📌 Formato largo (requiere dividir en 2 partes para mantener engagement)")

# Guardar si cambió
if proyecto.get("duracion_s") != duracion_s:
    proyecto["duracion_s"] = duracion_s
    
    # Auto-detectar duracion_modo según valor
    if duracion_s <= 50:
        proyecto["duracion_modo"] = "corto"
    else:
        proyecto["duracion_modo"] = "largo"
    
    # Recalcular sugerencia de partes
    from pipeline_utils import sugerir_partes_paso_0
    proyecto["num_partes"] = sugerir_partes_paso_0(duracion_s)
    
    guardar_sesion_proyecto(proyecto)

# Sugerencia de partes (siempre visible)
from pipeline_utils import sugerir_partes_paso_0
partes_sug = sugerir_partes_paso_0(duracion_s)

if partes_sug == 1:
    st.success(f"💡 Con {duracion_s}s, recomendamos **{partes_sug} parte** (cabe todo en un solo video)")
else:
    st.warning(f"💡 Con {duracion_s}s, recomendamos **{partes_sug} partes** (dividir para mantener engagement)")
    st.caption(f"📊 Cada parte tendrá ~{duracion_s // partes_sug}s con 6-8 escenas")
```

#### **Resultado:**
- ✅ Usuario ajusta duración exacta (40s, 60s, 72s, 90s, 108s...)
- ✅ Sugerencia de partes **en tiempo real** (slider cambia → sugerencia actualiza)
- ✅ Contexto visual: "Formato clásico TikTok" vs "Requiere dividir"
- ✅ Sistema de partes cobra sentido (90s→2 partes, 60s→1 parte)

#### **Justificación:**
- **Prioridad:** 🔴 CRÍTICA (bloqueador para contenido medio 60-90s)
- **Esfuerzo:** 20 minutos
- **Riesgo:** BAJO (elimina botones, agrega slider)
- **Impacto:** 🎯 Alto (flexibilidad real para usuario)

---

### **MEJORA 2: Persistencia de `num_partes` en desglose** ⭐⭐⭐

#### **Problema identificado:**
Usuario elige duración en **Paso 0** → se calcula `num_partes=2` (con 90s)  
Luego en **Paso 3 (desglose)** → `_calcular_partes()` recalcula y **sobrescribe** a `num_partes=1`

**Resultado:** Usuario ve sugerencia inconsistente entre pasos

#### **Evidencia:**
```python
# pasos_llm.py línea 899 (_normalizar_desglose)
partes_sugeridas = _calcular_partes(total_sec_original, _objetivo)
# ❌ No respeta proyecto["num_partes"] del Paso 0
```

#### **Escenario real:**
1. Usuario elige 90s en Paso 0 → ve "recomendamos 2 partes"
2. Genera desglose en Paso 3 → `_calcular_partes()` recalcula según escenas
3. Si escenas suman 85s → sistema dice "1 parte" (contradice Paso 0)

#### **Solución propuesta:**

```python
# pasos_llm.py línea ~894 (dentro de _normalizar_desglose)

partes_sugeridas: int = 1
aviso_multipart: Optional[str] = None

# ✅ FASE 1: Respetar elección del usuario en Paso 0 (prioridad máxima)
partes_previas = (preserve_from or {}).get("num_partes")

if partes_previas and partes_previas > 1:
    # Usuario ya eligió en Paso 0 basándose en duración objetivo
    partes_sugeridas = partes_previas
    aviso_multipart = (
        f"✅ Manteniendo {partes_previas} partes según tu configuración inicial "
        f"({duracion_objetivo_s or '?'}s objetivo). "
        f"Esta historia tiene {len(scenes)} escenas ({total_sec_original}s material real)."
    )

# ✅ FASE 2: Calcular automáticamente solo si NO hay elección previa
elif duracion_objetivo_s:
    _objetivo = int(duracion_objetivo_s)
    if _objetivo > 0 and total_sec_original > _objetivo * 1.15:
        partes_sugeridas = _calcular_partes(total_sec_original, _objetivo)
        aviso_multipart = (
            f"ℹ️ Esta historia tiene {len(scenes)} escenas ({total_sec_original}s duración total). "
            f"Tu objetivo es {_objetivo}s. "
            f"Se recomienda dividirla en {partes_sugeridas} partes con continuidad "
            f"para mantener escenas de 6-8s."
        )
```

#### **Resultado:**
- ✅ Coherencia entre Paso 0 y Paso 3 (manual override > automático)
- ✅ Usuario no ve cambio inesperado
- ✅ Aviso explica origen: "según tu configuración inicial" vs "calculado automáticamente"

#### **Justificación:**
- **Prioridad:** 🔴 CRÍTICA (coherencia del sistema)
- **Esfuerzo:** 15 minutos
- **Riesgo:** BAJO (mejora lógica existente)
- **Impacto:** 🎯 Alto (evita confusión)

---

### **MEJORA 3: Validación visual de requisitos (modo+video)** ⭐⭐

#### **Problema identificado:**
Tarjetas "Remake" y "Segunda parte" **requieren video obligatorio**, pero:
- Botón "Elegir" NO está deshabilitado sin video
- Usuario hace clic → error reactivo: "Sube un video..."
- Experiencia: **clic → error → frustración**

#### **Evidencia:**
```python
# pasos_inicio.py línea 620
if st.button("Elegir Remake"):
    if video_remake:
        # Guardar...
    else:
        st.warning("Sube o selecciona un video...")  # ❌ Error REACTIVO
```

#### **Solución propuesta:**

**Deshabilitar botón proactivamente + indicador visual:**

```python
# Tarjeta Remake
video_remake = _seleccionar_video_en_tarjeta("remake", "paso0_remake", proyecto)

# Verificar si cumple requisito
video_ok = video_remake is not None

# Indicador visual de requisito
if video_ok:
    st.success("✅ Video listo")
else:
    st.error("⚠️ Falta video (obligatorio para Remake)")

# Botón deshabilitado si no cumple
if st.button(
    "Elegir Remake",
    key="btn_modo_remake",
    type="primary" if es_activo else "secondary",
    disabled=not video_ok,  # ✅ PROACTIVO
    use_container_width=True,
    help="Sube un video primero" if not video_ok else "Haz clic para elegir este modo",
):
    # Ya no necesita if video_remake (siempre True aquí)
    if proyecto.get("video_referencia") != video_remake or proyecto.get("modo") != "remake":
        invalidar_desde(proyecto, "inicio")
    
    proyecto["modo"] = "remake"
    proyecto["video_referencia"] = video_remake
    guardar_sesion_proyecto(proyecto)
    st.rerun()
```

#### **Resultado:**
- ✅ Botón gris (disabled) hasta que suba video
- ✅ Indicador visual: "⚠️ Falta video" vs "✅ Video listo"
- ✅ Tooltip: "Sube un video primero"
- ✅ Usuario ve restricción ANTES de hacer clic (menos frustración)

#### **Justificación:**
- **Prioridad:** 🟡 MEDIA (mejora UX pero no bloqueador)
- **Esfuerzo:** 15 minutos (3 tarjetas: remake, segunda_parte, nueva_historia)
- **Riesgo:** BAJO (mejora UX sin cambiar lógica)
- **Impacto:** 👍 Bueno (reduce errores)

---

### **MEJORA 4: Auto-guardado en Paso 0 (menos clics)** ⭐⭐

#### **Problema identificado:**
Usuario debe hacer **3 clics separados**:
1. Clic "Elegir [modo]"
2. Clic "Elegir" idioma
3. Clic "Elegir" duración
4. Clic "Continuar"

**Total: 4 clics** para configuración inicial

#### **Solución propuesta:**

**Auto-guardado al cambiar selector** (sin botones intermedios):

```python
# Idioma: radio en lugar de chips con botones
idioma_actual = proyecto.get("idioma", "es-419")
idioma_elegido = st.radio(
    "Idioma del video:",
    options=["es-419", "en-US", "fr-FR", "de-DE"],
    index=["es-419", "en-US", "fr-FR", "de-DE"].index(idioma_actual),
    format_func=lambda x: {
        "es-419": "🇲🇽 Español",
        "en-US": "🇺🇸 Inglés",
        "fr-FR": "🇫🇷 Francés",
        "de-DE": "🇩🇪 Alemán",
    }[x],
    horizontal=True,
    key="v2_radio_idioma",
)

# Auto-guardar si cambió
if proyecto.get("idioma") != idioma_elegido:
    proyecto["idioma"] = idioma_elegido
    guardar_sesion_proyecto(proyecto)
```

#### **Resultado:**
- ✅ Usuario elige opciones → se guardan automáticamente
- ✅ Solo 1 clic final: "Continuar"
- ✅ Menos fricción (4 clics → 1 clic)

#### **Justificación:**
- **Prioridad:** 🟡 MEDIA (mejora UX pero no crítico)
- **Esfuerzo:** 25 minutos (refactor idioma + modo)
- **Riesgo:** MEDIO (cambia interacción, requiere validar que no rompa tests)
- **Impacto:** 👍 Bueno (menos clics, más fluido)

---

### **MEJORA 5: Tooltip explicativo en sugerencia de partes** ⭐

#### **Problema identificado:**
Sugerencia dice "recomendamos X partes" pero no explica **por qué**

Usuario no entiende:
- ¿Por qué 2 partes con 90s?
- ¿Qué criterio usa el sistema?
- ¿Puedo ignorar la sugerencia?

#### **Solución propuesta:**

```python
partes_sug = sugerir_partes_paso_0(duracion_s)

# Explicación según resultado
if partes_sug == 1:
    explicacion = (
        "El rango óptimo por parte es 60-83s. "
        "Tu duración cabe perfectamente en una sola parte."
    )
    icono = "💡"
    color = "info"
else:
    explicacion = (
        f"Tu duración supera 83s (umbral: 72s × 1.15). "
        f"Dividir en {partes_sug} partes mantiene escenas de 6-8s cada una "
        f"y mejora el engagement (videos cortos retienen mejor)."
    )
    icono = "⚠️"
    color = "warning"

# Mostrar con expandable
with st.expander(f"{icono} ¿Por qué {partes_sug} parte(s)?", expanded=False):
    st.caption(explicacion)
    st.caption("📊 Puedes ignorar esta sugerencia, es solo una recomendación basada en datos de TikTok.")
```

#### **Resultado:**
- ✅ Usuario entiende criterio (educación)
- ✅ Transparencia (no es magia, es matemática)
- ✅ Confianza en sugerencias del sistema

#### **Justificación:**
- **Prioridad:** 🟢 BAJA (nice to have)
- **Esfuerzo:** 10 minutos
- **Riesgo:** BAJO (solo agrega texto)
- **Impacto:** 👌 Menor (educación)

---

### **MEJORA 6: Indicador de progreso en Paso 0** ⭐

#### **Problema identificado:**
Usuario no ve claramente **cuánto falta** para poder continuar

Validación actual:
```python
todo_ok = modo_ok and idioma_ok and duracion_ok and idea_ok
if not todo_ok:
    st.caption("⚠️ Completa los 3 campos...")
```

**Problema:** Caption genérico, no dice QUÉ falta específicamente

#### **Solución propuesta:**

**Progress bar visual + checklist:**

```python
# Calcular completitud
campos_completos = []
if proyecto.get("modo"):
    campos_completos.append("✅ Modo elegido")
else:
    campos_completos.append("⬜ Modo pendiente")

if proyecto.get("idioma"):
    campos_completos.append("✅ Idioma elegido")
else:
    campos_completos.append("⬜ Idioma pendiente")

if proyecto.get("duracion_s"):
    campos_completos.append("✅ Duración elegida")
else:
    campos_completos.append("⬜ Duración pendiente")

if proyecto.get("modo") == "nueva_historia":
    if proyecto.get("idea_inicial") and proyecto["idea_inicial"].strip():
        campos_completos.append("✅ Idea escrita")
    else:
        campos_completos.append("⬜ Idea pendiente")

# Progress bar
total_campos = 4 if proyecto.get("modo") == "nueva_historia" else 3
completos = sum(1 for c in campos_completos if c.startswith("✅"))
progreso = completos / total_campos

st.progress(progreso)
st.caption(f"Completitud: {completos}/{total_campos} campos")

# Checklist
with st.expander("📋 Checklist de configuración", expanded=(progreso < 1.0)):
    for campo in campos_completos:
        st.caption(campo)
```

#### **Resultado:**
- ✅ Usuario ve progreso visual (barra 0-100%)
- ✅ Checklist muestra QUÉ falta específicamente
- ✅ Motivación para completar (gamificación)

#### **Justificación:**
- **Prioridad:** 🟢 BAJA (mejora UX menor)
- **Esfuerzo:** 15 minutos
- **Riesgo:** BAJO
- **Impacto:** 👌 Menor (claridad visual)

---

### **MEJORA 7: Shortcuts de teclado (power users)** ⭐

#### **Problema identificado:**
Usuario debe usar mouse para todo (no hay atajos de teclado)

**Power users** esperan:
- `Enter` para continuar
- `Tab` para navegar entre campos
- `Esc` para cancelar

#### **Solución propuesta:**

```python
# Al final de Paso 0
if todo_ok:
    # Listener de teclado
    if st.session_state.get("continuar_shortcut"):
        marcar_paso_completo(proyecto, "inicio")
        proyecto["paso_actual"] = "estilo"
        guardar_sesion_proyecto(proyecto)
        st.rerun()
    
    col_btn, col_hint = st.columns([3, 1])
    with col_btn:
        if st.button("Continuar a Paso 1: Estilo →", type="primary", key="paso0_continuar"):
            marcar_paso_completo(proyecto, "inicio")
            proyecto["paso_actual"] = "estilo"
            guardar_sesion_proyecto(proyecto)
            st.rerun()
    
    with col_hint:
        st.caption("💡 Presiona Enter")
```

**Nota:** Streamlit tiene limitaciones con keyboard events, alternativa:
- Usar `st.form` con `submit_on_enter=True`

#### **Justificación:**
- **Prioridad:** 🟢 BAJA (nice to have para power users)
- **Esfuerzo:** 30 minutos (limitaciones de Streamlit)
- **Riesgo:** MEDIO (compatibilidad navegadores)
- **Impacto:** 👌 Menor (solo power users)

---

### **MEJORA 8: Guardar configuración como preset** ⭐

#### **Problema identificado:**
Usuario que crea **múltiples videos similares** debe reconfigurar cada vez:
- Mismo idioma (es-419)
- Misma duración (72s)
- Mismo estilo visual

**NO hay forma de guardar preferencias**

#### **Solución propuesta:**

**Agregar botón "Guardar como preset" al final de Paso 0:**

```python
# Al final de Paso 0, después de validación
if todo_ok:
    with st.expander("⚙️ Configuración avanzada", expanded=False):
        st.caption("Guarda esta configuración como preset para reutilizarla en futuros videos.")
        
        nombre_preset = st.text_input(
            "Nombre del preset",
            placeholder="Ej: Videos cortos en español",
            key="nombre_preset",
        )
        
        if st.button("💾 Guardar como preset", key="btn_guardar_preset", disabled=not nombre_preset.strip()):
            preset_data = {
                "nombre": nombre_preset.strip(),
                "modo": proyecto.get("modo"),
                "idioma": proyecto.get("idioma"),
                "duracion_s": proyecto.get("duracion_s"),
                "duracion_modo": proyecto.get("duracion_modo"),
                "num_partes": proyecto.get("num_partes"),
                "created_at": datetime.now().isoformat(),
            }
            
            # Guardar en archivo JSON o DB
            presets_path = get_sessions_dir() / "presets" / f"{proyecto['session_id']}_presets.json"
            presets_path.parent.mkdir(exist_ok=True)
            
            presets_existentes = []
            if presets_path.exists():
                with open(presets_path) as f:
                    presets_existentes = json.load(f)
            
            presets_existentes.append(preset_data)
            
            with open(presets_path, "w") as f:
                json.dump(presets_existentes, f, indent=2)
            
            st.success(f"✅ Preset '{nombre_preset}' guardado")
        
        # Cargar preset existente
        presets_path = get_sessions_dir() / "presets" / f"{proyecto['session_id']}_presets.json"
        if presets_path.exists():
            with open(presets_path) as f:
                presets = json.load(f)
            
            if presets:
                st.markdown("**Presets guardados:**")
                for preset in presets:
                    if st.button(f"📂 {preset['nombre']}", key=f"load_preset_{preset['nombre']}"):
                        proyecto["modo"] = preset["modo"]
                        proyecto["idioma"] = preset["idioma"]
                        proyecto["duracion_s"] = preset["duracion_s"]
                        proyecto["duracion_modo"] = preset["duracion_modo"]
                        proyecto["num_partes"] = preset["num_partes"]
                        guardar_sesion_proyecto(proyecto)
                        st.success(f"✅ Preset '{preset['nombre']}' cargado")
                        st.rerun()
```

#### **Resultado:**
- ✅ Usuario guarda configuración favorita
- ✅ Reutiliza en próximos videos (1 clic)
- ✅ Ahorra tiempo (no reconfigurar cada vez)

#### **Justificación:**
- **Prioridad:** 🟢 BAJA (mejora para usuarios recurrentes)
- **Esfuerzo:** 40 minutos (persistencia + UI)
- **Riesgo:** MEDIO (requiere manejo de archivos)
- **Impacto:** 👌 Menor (solo usuarios recurrentes)

---

## 📊 Resumen de prioridades (8 mejoras)

| # | Mejora | Prioridad | Esfuerzo | Riesgo | Impacto | Recomendación |
|---|--------|-----------|----------|--------|---------|---------------|
| **1** | **Slider duración 40-120s** | 🔴 CRÍTICA | 20 min | BAJO | 🎯 Alto | ✅ **IMPLEMENTAR YA** |
| **2** | **Persistencia num_partes** | 🔴 CRÍTICA | 15 min | BAJO | 🎯 Alto | ✅ **IMPLEMENTAR YA** |
| **3** | **Validación visual (modo+video)** | 🟡 Media | 15 min | BAJO | 👍 Bueno | ✅ Implementar |
| **4** | **Auto-guardado (menos clics)** | 🟡 Media | 25 min | MEDIO | 👍 Bueno | ⏭️ Fase 3 |
| **5** | **Tooltip explicativo** | 🟢 Baja | 10 min | BAJO | 👌 Menor | ⏭️ Backlog |
| **6** | **Indicador de progreso** | 🟢 Baja | 15 min | BAJO | 👌 Menor | ⏭️ Backlog |
| **7** | **Shortcuts de teclado** | 🟢 Baja | 30 min | MEDIO | 👌 Menor | ⏭️ Backlog |
| **8** | **Guardar como preset** | 🟢 Baja | 40 min | MEDIO | 👌 Menor | ⏭️ Backlog |

---

## 🎯 Recomendación final

### **Implementar AHORA (Fase 2.5 - 50 minutos):**
1. ✅ **MEJORA 1:** Slider duración 40-120s (crítico para flexibilidad)
2. ✅ **MEJORA 2:** Persistencia num_partes (crítico para coherencia)
3. ✅ **MEJORA 3:** Validación visual modo+video (mejora UX)

**Razón:**
- Las 3 son **de bajo riesgo** y **alto impacto**
- Resuelven problemas críticos de UX y lógica
- 50 minutos total (esfuerzo justificado)

### **Implementar DESPUÉS (Fase 3 - 35 minutos):**
4. ⏭️ **MEJORA 4:** Auto-guardado (reduce clics)
5. ⏭️ **MEJORA 5:** Tooltip explicativo (educación)

### **Evaluar para backlog:**
6-8. Indicador progreso, Shortcuts, Presets (nice to have)

---

¿Quieres que implemente las **3 mejoras críticas ahora** (Mejoras 1, 2 y 3)?
