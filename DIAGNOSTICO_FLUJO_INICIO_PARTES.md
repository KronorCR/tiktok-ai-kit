# DIAGNÓSTICO: Flujo Inicio (Paso 0) + Sistema de Partes

**Fecha:** 2025-01-23  
**Sesión:** sess_bf579c81-3e4e-44f9-9710-fd6f84941bc0  
**Ticket:** Usuario reporta 2 problemas en el flujo inicial

---

## 📋 Problemas reportados

### 1. **Flujo de configuración inicial (Paso 0)**
> "mira el flujo de los primero s pasaso el elige si quiere nueva historia remake segunda patrte sigue y toca devovlerse para seleccionar idicoma y cuanto quiere que dure aproximanada mente el video"

**Problema detectado:** Flujo lineal obligatorio donde usuario debe:
1. Elegir modo (nueva_historia / remake / segunda_parte)
2. Hacer scroll down
3. Elegir idioma
4. Hacer scroll down
5. Elegir duración
6. No puede cambiar modo después de elegir idioma sin "devolverse"

### 2. **Sistema de sugerencia de partes**
> "quiero que revises como esta funcionando lo de las partes por que se supone que debe sugerir partes sea 1 o 2 segun lo que el usuario escoge al principio que dure el video"

**Problema detectado:** La sugerencia de partes se calcula **DESPUÉS** del desglose, no **DURANTE** el Paso 0.

---

## 🔍 Análisis técnico

### **A. Flujo actual Paso 0** (`src/ui/pasos_inicio.py` líneas 324-603)

```
Usuario entra → 3 tarjetas (nueva_historia / remake / segunda_parte)
  ↓
Hace clic en "Elegir [modo]" para guardar
  ↓
validar_paso_completo("inicio") → muestra sección idioma
  ↓
Usuario elige idioma (es-419 / en-US / fr-FR / de-DE)
  ↓
Hace clic en "Elegir" → guarda idioma
  ↓
Usuario elige duración (largo >1min → 72s / corto <10K → 40s)
  ↓
Hace clic en "Elegir" → guarda duracion_s + duracion_modo
  ↓
"Continuar a Paso 1: Estilo →"
```

**Problemas:**
1. **Scroll vertical obligatorio:** idioma/duración solo aparecen tras `validar_paso_completo("inicio")`
2. **No hay vuelta atrás visual:** cambiar modo después de elegir idioma requiere scroll up
3. **Configuración dispersa:** modo arriba, idioma/duración abajo
4. **No hay sugerencia de partes:** campo `proyecto["num_partes"]` no se calcula en Paso 0

### **B. Sistema de partes actual** (`src/pasos_llm.py` líneas 201-236)

**Función existente:**
```python
def _calcular_partes(material_s: float, objetivo_s: float, tolerancia: float = 0.15) -> int:
    """
    Calcula cuántas partes necesita un desglose.
    
    - material_s=60, objetivo_s=60 → 1 parte
    - material_s=69, objetivo_s=60 → 1 parte (tolerancia 15%)
    - material_s=70, objetivo_s=60 → 2 partes
    - material_s=180, objetivo_s=60 → 3 partes
    """
```

**Uso actual:**
1. `revisar_desglose_ollama()` línea 1005: calcula `_num_partes` DESPUÉS de que el LLM genera escenas
2. `_normalizar_desglose()` línea 899: calcula `partes_sugeridas` DESPUÉS del breakdown
3. **NO se calcula en Paso 0** cuando usuario elige duración

**Problema:**
- Usuario elige `duracion_s=72` (largo) o `duracion_s=40` (corto) en Paso 0
- Sistema NO le dice "recomendamos 1 parte" o "recomendamos 2 partes"
- Solo descubre eso DESPUÉS del desglose (Paso 3), cuando ya invirtió tiempo

### **C. Variables de proyecto relevantes**

```python
proyecto["modo"]             # "nueva_historia" | "remake" | "segunda_parte"
proyecto["idioma"]           # "es-419" | "en-US" | "pt-BR" | "fr-FR" | "de-DE"
proyecto["duracion_modo"]    # "corto" | "largo"
proyecto["duracion_s"]       # int (40 o 72)
proyecto["num_partes"]       # ⚠️ NO EXISTE - debe agregarse
```

---

## 🎯 Propuesta de mejora

### **OBJETIVO 1: Flujo no-lineal en Paso 0**

Permitir cambiar modo/idioma/duración en cualquier orden sin scroll obligatorio.

**Diseño propuesto:**
```
┌──────────────────────────────────────────────────┐
│  🎬 Configuración inicial                        │
├──────────────────────────────────────────────────┤
│                                                  │
│  ┌─────────────┬─────────────┬──────────────┐  │
│  │ Nueva       │ Remake      │ Segunda      │  │
│  │ historia    │             │ parte        │  │
│  │ [Elegir]    │ [Elegir]    │ [Elegir]     │  │
│  └─────────────┴─────────────┴──────────────┘  │
│                                                  │
│  🌐 Idioma (siempre visible)                    │
│  [🇲🇽 ES] [🇺🇸 EN] [🇫🇷 FR] [🇩🇪 DE]           │
│                                                  │
│  ⏱️ Duración (siempre visible)                  │
│  [Largo >1min] [Corto <10K]                     │
│                                                  │
│  💡 Sugerencia:                                  │
│  "Con 72s, recomendamos 1 parte"                │
│  o                                               │
│  "Con 138s de material, recomendamos 2 partes"  │
│                                                  │
│  [Continuar a Paso 1: Estilo →]                 │
└──────────────────────────────────────────────────┘
```

### **OBJETIVO 2: Sugerencia de partes en Paso 0**

Calcular y mostrar `num_partes` según duración elegida ANTES del desglose.

**Reglas de sugerencia:**

| Duración usuario | Material esperado | Partes sugeridas |
|------------------|-------------------|------------------|
| 40s (corto)      | ~40s              | **1 parte**      |
| 72s (largo)      | ~72s              | **1 parte**      |
| 90s+             | >80s              | **1-2 partes**   |
| 120s+            | >100s             | **2 partes**     |

**Implementación:**
```python
def sugerir_partes_paso_0(duracion_s: int, material_estimado_s: Optional[int] = None) -> int:
    """Sugiere número de partes según duración objetivo del usuario.
    
    Args:
        duracion_s: Duración objetivo elegida en Paso 0 (40, 72, 90, etc.)
        material_estimado_s: Duración real del video original (opcional)
                             Si es None, usa duracion_s
    
    Returns:
        1 o 2 (número de partes recomendadas)
    """
    material = material_estimado_s if material_estimado_s else duracion_s
    
    # Usar misma lógica que _calcular_partes pero con objetivo simplificado
    # Objetivo por parte: 60-72s (rango óptimo TikTok)
    OBJETIVO_POR_PARTE = 72
    TOLERANCIA = 0.15
    
    umbral = OBJETIVO_POR_PARTE * (1.0 + TOLERANCIA)  # ~83s
    
    if material <= umbral:
        return 1
    else:
        # ceil(material / objetivo)
        return min(2, int(-(-material // OBJETIVO_POR_PARTE)))  # máximo 2 partes en Paso 0
```

---

## 📐 Plan de implementación

### **FASE 1: Refactorizar flujo Paso 0** (prioridad ALTA)

#### **1.1 Eliminar scroll obligatorio**
- **Archivo:** `src/ui/pasos_inicio.py` líneas 442-603
- **Cambio:** Mover secciones idioma/duración FUERA del `if validar_paso_completo("inicio")`
- **Resultado:** Usuario ve todo en pantalla sin scroll

```python
def _render_paso_0_inicio(proyecto: dict[str, Any]) -> None:
    render_hero_inicio()
    
    st.write("Configura tu video en 3 pasos:")
    
    # ── PASO A: Modo (siempre visible) ──
    st.markdown("### 1️⃣ ¿Qué tipo de video quieres crear?")
    col1, col2, col3 = st.columns(3)
    # ... tarjetas modo ...
    
    # ── PASO B: Idioma (siempre visible, NO depende de validar_paso_completo) ──
    st.markdown("### 2️⃣ ¿En qué idioma?")
    # ... chips idioma ...
    
    # ── PASO C: Duración (siempre visible) ──
    st.markdown("### 3️⃣ ¿Qué duración objetivo?")
    # ... chips duración ...
    
    # ── PASO D: Sugerencia de partes (calculada en tiempo real) ──
    if proyecto.get("duracion_s"):
        partes_sug = sugerir_partes_paso_0(int(proyecto["duracion_s"]))
        proyecto["num_partes"] = partes_sug
        st.info(f"💡 Con {proyecto['duracion_s']}s, recomendamos **{partes_sug} parte(s)**")
    
    # ── Validación para continuar ──
    todo_ok = (
        proyecto.get("modo") and
        proyecto.get("idioma") and
        proyecto.get("duracion_s")
    )
    
    if todo_ok:
        if st.button("Continuar a Paso 1: Estilo →", type="primary"):
            marcar_paso_completo(proyecto, "inicio")
            proyecto["paso_actual"] = "estilo"
            guardar_sesion_proyecto(proyecto)
            st.rerun()
    else:
        st.caption("⚠️ Completa los 3 campos para continuar")
```

#### **1.2 Agregar función sugerir_partes_paso_0**
- **Archivo:** `src/pipeline_utils.py` (agregar tras `calcular_sugerencia_duracion`)
- **Cambio:** Crear función de sugerencia temprana (antes del desglose)
- **Resultado:** Campo `proyecto["num_partes"]` disponible desde Paso 0

```python
def sugerir_partes_paso_0(
    duracion_s: int,
    material_estimado_s: Optional[int] = None,
) -> int:
    """Sugiere número de partes según duración objetivo del usuario.
    
    Args:
        duracion_s: Duración objetivo elegida en Paso 0 (40, 72, 90, etc.)
        material_estimado_s: Duración real del video original (opcional, solo remake/segunda_parte)
    
    Returns:
        1 o 2 (número de partes recomendadas para Paso 0)
    
    Examples:
        >>> sugerir_partes_paso_0(40)   # corto <10K
        1
        >>> sugerir_partes_paso_0(72)   # largo 1+ min
        1
        >>> sugerir_partes_paso_0(90)   # excede umbral 72*(1+0.15)=83s
        2
        >>> sugerir_partes_paso_0(72, material_estimado_s=138)  # video largo
        2
    """
    material = material_estimado_s if material_estimado_s else duracion_s
    
    # Rango óptimo por parte: 60-72s (tolerancia 15% = hasta 83s)
    OBJETIVO_POR_PARTE = 72
    TOLERANCIA = 0.15
    
    umbral = OBJETIVO_POR_PARTE * (1.0 + TOLERANCIA)  # ~83s
    
    if material <= umbral:
        return 1
    
    # ceil(material / objetivo), máximo 2 en Paso 0 (evitar abrumar)
    partes = int(-(-material // OBJETIVO_POR_PARTE))
    return min(2, partes)
```

#### **1.3 Actualizar tests**
- **Archivo:** `tests/test_app_v2.py`
- **Cambio:** Agregar test `test_sugerir_partes_paso_0`
- **Resultado:** Cobertura de lógica de sugerencia

```python
def test_sugerir_partes_paso_0():
    from pipeline_utils import sugerir_partes_paso_0
    
    assert sugerir_partes_paso_0(40) == 1    # corto
    assert sugerir_partes_paso_0(72) == 1    # largo dentro umbral
    assert sugerir_partes_paso_0(83) == 1    # justo en umbral
    assert sugerir_partes_paso_0(84) == 2    # supera umbral
    assert sugerir_partes_paso_0(90) == 2    
    assert sugerir_partes_paso_0(138) == 2   
    assert sugerir_partes_paso_0(180) == 2   # ceil(180/72)=3 → cap a 2
    
    # Con material estimado (remake/segunda_parte)
    assert sugerir_partes_paso_0(72, material_estimado_s=40) == 1
    assert sugerir_partes_paso_0(72, material_estimado_s=138) == 2
```

### **FASE 2: Integrar sugerencia en Tab Ollama y Gemini** (prioridad MEDIA)

#### **2.1 Tab Ollama**
- **Archivo:** `src/ui/pasos_inicio.py` línea 846
- **Cambio:** Mostrar sugerencia bajo el slider de duración
- **Resultado:** Usuario ve "Con 90s, recomendamos 2 partes" antes de generar

```python
def _render_tab_ollama(proyecto: dict[str, Any]) -> None:
    # ... uploader video ...
    
    duracion = st.slider(
        "Duración objetivo (s)",
        min_value=DURACION_MIN_S,
        max_value=DURACION_MAX_S,
        value=max(DURACION_MIN_S, min(DURACION_MAX_S, int(proyecto.get("duracion_s") or DURACION_DEFAULT_S))),
        key="ollama_duracion_slider",
    )
    
    if proyecto.get("duracion_s") != duracion:
        proyecto["duracion_s"] = duracion
        # Recalcular sugerencia
        from pipeline_utils import sugerir_partes_paso_0
        proyecto["num_partes"] = sugerir_partes_paso_0(duracion)
        guardar_sesion_proyecto(proyecto)
    
    # Mostrar sugerencia
    partes_sug = proyecto.get("num_partes", 1)
    st.caption(f"💡 Con {duracion}s, recomendamos **{partes_sug} parte(s)**")
```

#### **2.2 Tab Gemini**
- **Archivo:** `src/ui/pasos_inicio.py` línea 1151
- **Cambio:** Igual que Ollama, mostrar sugerencia bajo slider
- **Resultado:** Consistencia entre tabs

### **FASE 3: Validar coherencia con sistema multipart existente** (prioridad BAJA)

#### **3.1 Verificar flujo Paso 3 (desglose)**
- **Archivo:** `src/pasos_llm.py` líneas 894-906
- **Acción:** Confirmar que `partes_sugeridas` del breakdown respeta `proyecto["num_partes"]` del Paso 0
- **Resultado:** Si usuario ya eligió 2 partes en Paso 0, el desglose no debe recalcular a 1

```python
def _normalizar_desglose(...) -> dict[str, Any]:
    # ... cálculo de partes_sugeridas ...
    
    # Respetar elección previa del usuario en Paso 0
    partes_previas = (preserve_from or {}).get("num_partes")
    if partes_previas and partes_previas > partes_sugeridas:
        partes_sugeridas = partes_previas
        aviso_multipart = (
            f"Manteniendo {partes_previas} partes según tu configuración inicial. "
            f"El desglose tiene {len(scenes)} escenas ({total_sec_original}s)."
        )
```

---

## ✅ Checklist de implementación

### **Sprint 1: Flujo no-lineal (1-2 horas)**
- [ ] Mover secciones idioma/duración fuera de `validar_paso_completo("inicio")`
- [ ] Agregar validación `todo_ok = modo and idioma and duracion_s`
- [ ] Eliminar scroll obligatorio
- [ ] Agregar sugerencia visual bajo duración
- [ ] Crear función `sugerir_partes_paso_0()` en `pipeline_utils.py`
- [ ] Agregar test `test_sugerir_partes_paso_0`
- [ ] Ejecutar `.\.venv\Scripts\pytest -q --tb=short`

### **Sprint 2: Integrar en tabs (30 min)**
- [ ] Agregar sugerencia en Tab Ollama (slider duración)
- [ ] Agregar sugerencia en Tab Gemini (slider duración)
- [ ] Guardar `proyecto["num_partes"]` en cada cambio de duración
- [ ] Verificar que se persiste en Turso

### **Sprint 3: Validación end-to-end (30 min)**
- [ ] Crear sesión nueva, elegir "largo 72s" → ver "1 parte"
- [ ] Cambiar a "corto 40s" → ver "1 parte"
- [ ] Crear sesión con video de 138s → ver "2 partes"
- [ ] Verificar que desglose (Paso 3) respeta sugerencia de Paso 0
- [ ] Confirmar que tests siguen pasando

---

## 🚨 Riesgos y mitigaciones

### **Riesgo 1: Cambio en contratos de tests**
- **Impacto:** `tests/test_app_v2.py` puede fallar si cambias orden de elementos en Paso 0
- **Mitigación:** Mantener keys exactos (`"paso0_idea_inicial"`, `"btn_modo_nueva_historia"`, etc.)
- **Acción:** NO cambiar keys existentes, solo agregar nuevos

### **Riesgo 2: Sugerencia incorrecta por no tener video**
- **Impacto:** En `nueva_historia` sin video, `material_estimado_s` es None
- **Mitigación:** Función `sugerir_partes_paso_0` usa `duracion_s` como fallback
- **Acción:** Documentar que sugerencia en Paso 0 es "conservadora" (1-2 partes max)

### **Riesgo 3: Conflicto con `_calcular_partes` existente**
- **Impacto:** Dos funciones calculan partes con lógica distinta
- **Mitigación:** 
  - `sugerir_partes_paso_0`: sugerencia temprana (Paso 0, antes del breakdown)
  - `_calcular_partes`: cálculo definitivo (Paso 3, después del breakdown)
- **Acción:** Documentar que Paso 0 sugiere, Paso 3 decide

---

## 📊 Comparación antes/después

### **ANTES**
```
Paso 0:
1. Usuario elige modo
2. Hace scroll down
3. Usuario elige idioma
4. Hace scroll down
5. Usuario elige duración → NO ve sugerencia de partes
6. Continúa a Paso 1

Paso 3:
Usuario genera desglose → AHORA descubre que necesita 2 partes
```

### **DESPUÉS**
```
Paso 0:
1. Usuario ve TODO en pantalla (modo + idioma + duración)
2. Puede cambiar cualquier campo en cualquier orden
3. Ve sugerencia en tiempo real: "Con 72s, recomendamos 1 parte"
4. Continúa a Paso 1 sabiendo cuántas partes necesita

Paso 3:
Usuario genera desglose → confirmación "Tu elección de 1 parte es correcta"
```

---

## 🎓 Referencias internas

- **Flujo actual:** `src/ui/pasos_inicio.py` líneas 324-603
- **Lógica de partes:** `src/pasos_llm.py` líneas 201-236 (`_calcular_partes`)
- **Normalización breakdown:** `src/pasos_llm.py` líneas 894-906 (`partes_sugeridas`)
- **Tests contratos:** `tests/test_app_v2.py` (`test_import_app_v2_sin_error`)
- **Reglas proyecto:** `AGENTS.md` sección 2 (contratos protegidos por tests)

---

## 📝 Notas adicionales

1. **Duración por modo:**
   - `duracion_modo="corto"` → 40s (cuentas <10K)
   - `duracion_modo="largo"` → 72s (cuentas >10K)
   
2. **Lógica de partes:**
   - Umbral por parte: 72s × 1.15 = **83s**
   - Material ≤83s → **1 parte**
   - Material >83s → **2+ partes** (ceil(material / 72))
   
3. **Variables a agregar:**
   - `proyecto["num_partes"]`: int (1 o 2, calculado en Paso 0)
   - Debe persistirse en Turso (`sessions_schema.sql` ya tiene campo `num_partes INTEGER`)

4. **Compatibilidad:**
   - Sesiones existentes sin `num_partes` → default a 1
   - No rompe flujo existente (backward compatible)

---

## ✅ Conclusión

**Estado actual:**
- ❌ Flujo lineal obligatorio con scroll
- ❌ Sugerencia de partes solo DESPUÉS del desglose
- ❌ Usuario no sabe cuántas partes necesita hasta Paso 3

**Estado propuesto:**
- ✅ Flujo no-lineal (todo visible, cambios en cualquier orden)
- ✅ Sugerencia de partes en Paso 0 (antes del desglose)
- ✅ Usuario sabe desde el inicio cuántas partes recomendamos

**Prioridad:** ALTA (afecta experiencia inicial del usuario)  
**Esfuerzo:** 2-3 horas (1 dev, incluye tests)  
**Riesgo:** BAJO (cambios localizados, tests existentes cubren contratos)
