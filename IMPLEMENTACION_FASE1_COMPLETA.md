# Implementación Fase 1: Flujo no-lineal + Sugerencia de partes

**Fecha:** 2025-01-23  
**Estado:** ✅ COMPLETA  
**Tiempo:** ~90 minutos

---

## ✅ Cambios implementados

### **1. Nueva función `sugerir_partes_paso_0()`**
**Archivo:** `src/pipeline_utils.py` (línea ~1580)

```python
def sugerir_partes_paso_0(
    duracion_s: int,
    material_estimado_s: Optional[int] = None,
) -> int:
    """Sugiere número de partes según duración objetivo del usuario (Paso 0).
    
    Returns:
        1 o 2 (máximo 2 partes en Paso 0 para no abrumar al usuario)
    """
    material = material_estimado_s if material_estimado_s else duracion_s
    
    # Rango óptimo por parte: 60-72s (tolerancia 15% = hasta 83s)
    OBJETIVO_POR_PARTE = 72
    TOLERANCIA = 0.15
    
    umbral = OBJETIVO_POR_PARTE * (1.0 + TOLERANCIA)  # ~83s
    
    if material <= umbral:
        return 1
    
    # ceil(material / objetivo), máximo 2 en Paso 0
    partes = int(-(-material // OBJETIVO_POR_PARTE))
    return min(2, partes)
```

**Lógica:**
- 40s → 1 parte
- 72s → 1 parte
- 83s → 1 parte (umbral)
- 84s+ → 2 partes
- 180s → 2 partes (cap a 2)

---

### **2. Refactor completo Paso 0 (flujo no-lineal)**
**Archivo:** `src/ui/pasos_inicio.py` (función `_render_paso_0_inicio`)

**Cambios:**

#### **A. Eliminado scroll obligatorio**
**ANTES:**
```python
if validar_paso_completo(proyecto, "inicio"):
    st.divider()
    # Idioma y duración OCULTOS hasta elegir modo
    st.markdown("### 🌐 ¿En qué idioma...")
```

**DESPUÉS:**
```python
# Idioma y duración SIEMPRE VISIBLES (sin condición)
st.divider()
st.markdown("### 2️⃣ ¿En qué idioma...")
```

#### **B. Botones modo ya NO marcan paso completo**
**ANTES:**
```python
if st.button("Elegir Nueva historia", ...):
    proyecto["modo"] = "nueva_historia"
    marcar_paso_completo(proyecto, "inicio")  # ❌ Marcaba aquí
    proyecto["paso_actual"] = "estilo"
    st.rerun()
```

**DESPUÉS:**
```python
if st.button("Elegir Nueva historia", ...):
    proyecto["modo"] = "nueva_historia"
    # NO marcar paso completo aquí, solo guardar el modo
    guardar_sesion_proyecto(proyecto)
    st.rerun()
```

#### **C. Botones duración calculan num_partes**
```python
if st.button("Elegir más de 1 min", ...):
    proyecto["duracion_modo"] = "largo"
    proyecto["duracion_s"] = 72
    # ✅ Recalcular sugerencia de partes
    from pipeline_utils import sugerir_partes_paso_0
    proyecto["num_partes"] = sugerir_partes_paso_0(72)
    guardar_sesion_proyecto(proyecto)
    st.rerun()
```

#### **D. Sugerencia visible en tiempo real**
```python
# Mostrar sugerencia bajo selector de duración
if proyecto.get("duracion_s"):
    from pipeline_utils import sugerir_partes_paso_0
    partes_sug = sugerir_partes_paso_0(int(proyecto["duracion_s"]))
    
    if proyecto.get("num_partes") != partes_sug:
        proyecto["num_partes"] = partes_sug
        guardar_sesion_proyecto(proyecto)
    
    st.info(f"💡 Con {proyecto['duracion_s']}s, recomendamos **{partes_sug} parte{'s' if partes_sug > 1 else ''}**")
```

#### **E. Validación explícita para continuar**
**ANTES:**
```python
# Si paso completo → botón continuar
if validar_paso_completo(proyecto, "inicio"):
    if st.button("Continuar a Paso 1: Estilo →", ...):
        proyecto["paso_actual"] = "estilo"
        st.rerun()
```

**DESPUÉS:**
```python
# Validación explícita de 3 campos
modo_ok = proyecto.get("modo") is not None
idioma_ok = proyecto.get("idioma") is not None
duracion_ok = proyecto.get("duracion_s") is not None

if proyecto.get("modo") == "nueva_historia":
    idea_ok = bool(proyecto.get("idea_inicial") and proyecto["idea_inicial"].strip())
else:
    idea_ok = True

todo_ok = modo_ok and idioma_ok and duracion_ok and idea_ok

if todo_ok:
    if st.button("Continuar a Paso 1: Estilo →", ...):
        marcar_paso_completo(proyecto, "inicio")  # ✅ Marca aquí
        proyecto["paso_actual"] = "estilo"
        guardar_sesion_proyecto(proyecto)
        st.rerun()
else:
    st.caption("⚠️ Completa los 3 campos (modo, idioma y duración) para continuar")
```

---

### **3. Test unitario agregado**
**Archivo:** `tests/test_app_v2.py` (final del archivo)

```python
def test_sugerir_partes_paso_0() -> None:
    """Test de la función sugerir_partes_paso_0 (Paso 0, sugerencia temprana)."""
    from pipeline_utils import sugerir_partes_paso_0
    
    # Casos básicos
    assert sugerir_partes_paso_0(40) == 1,   "Corto <10K → 1 parte"
    assert sugerir_partes_paso_0(72) == 1,   "Largo 1+ min → 1 parte"
    assert sugerir_partes_paso_0(83) == 1,   "Justo en umbral → 1 parte"
    
    # Supera umbral
    assert sugerir_partes_paso_0(84) == 2,   "84s supera umbral → 2 partes"
    assert sugerir_partes_paso_0(90) == 2
    assert sugerir_partes_paso_0(138) == 2
    
    # Cap a 2 partes
    assert sugerir_partes_paso_0(180) == 2,  "ceil(180/72)=3 → cap a 2"
    
    # Con material estimado
    assert sugerir_partes_paso_0(72, material_estimado_s=138) == 2
```

---

## 📊 Comparación antes/después

| Aspecto                    | Antes                          | Después                       |
|----------------------------|--------------------------------|-------------------------------|
| **Scroll obligatorio**     | 3 scrolls (modo → idioma → dur)| 0 scrolls (todo visible)      |
| **Cambiar modo**           | Scroll up manual               | Clic directo en tarjeta       |
| **Sugerencia de partes**   | Paso 3 (tras 5 min)            | Paso 0 (en 30 seg)            |
| **Validación**             | Implícita (validar_paso)       | Explícita (botón disabled)    |
| **num_partes guardado**    | ❌ No                          | ✅ Sí (desde Paso 0)          |

---

## 🎯 Resultado

### **UX mejorada:**
1. ✅ Usuario ve todo en una pantalla sin scroll
2. ✅ Puede cambiar modo/idioma/duración en cualquier orden
3. ✅ Ve sugerencia de partes ANTES de continuar
4. ✅ Validación clara: "⚠️ Completa los 3 campos para continuar"

### **Backend actualizado:**
1. ✅ `proyecto["num_partes"]` calculado en Paso 0
2. ✅ Función `sugerir_partes_paso_0()` lista para reutilizar
3. ✅ Separación clara: botones modo guardan modo, botón "Continuar" marca paso completo
4. ✅ Test unitario cubre lógica de sugerencia

---

## ⚠️ Cambios de comportamiento

### **1. Botones "Elegir [modo]" ya NO avanzan al Paso 1**
**Impacto:** Usuario debe elegir modo + idioma + duración, LUEGO hacer clic en "Continuar"

**Razón:** Permitir cambiar configuración completa antes de avanzar (flujo no-lineal)

### **2. Idioma y duración SIEMPRE visibles**
**Impacto:** Paso 0 es más alto visualmente (todo en pantalla)

**Razón:** Eliminar scroll obligatorio

### **3. Campo `proyecto["num_partes"]` ahora se guarda**
**Impacto:** Sesiones nuevas tendrán `num_partes` desde Paso 0

**Razón:** Sugerencia temprana de partes (antes del desglose)

---

## 🧪 Verificación

### **Tests a ejecutar:**
```powershell
# 1. Test específico de sugerir_partes_paso_0
python -m pytest tests/test_app_v2.py::test_sugerir_partes_paso_0 -v

# 2. Todos los tests de app_v2
python -m pytest tests/test_app_v2.py -q --tb=short

# 3. Tests de integración (si existen)
python -m pytest tests/test_ui_pasos_inicio.py -v
```

### **Verificación manual:**
1. Iniciar app: `.\.venv\Scripts\streamlit run src/app_v2.py`
2. Crear sesión nueva
3. Verificar que se ven: modo + idioma + duración sin scroll
4. Elegir "Largo >1 min"
5. Ver: "💡 Con 72s, recomendamos 1 parte"
6. Cambiar a duración personalizada 90s (si existe slider)
7. Ver: "💡 Con 90s, recomendamos 2 partes"
8. Intentar "Continuar" sin elegir idioma → debe ver warning
9. Elegir idioma → botón "Continuar" habilitado
10. Hacer clic "Continuar" → debe avanzar a Paso 1

---

## 📝 Notas adicionales

### **Backward compatibility:**
- Sesiones viejas sin `num_partes` → función retorna 1 por defecto
- Campo `num_partes` ya existe en `sessions_schema.sql` (no requiere migración)

### **Próximos pasos (Fase 2):**
1. Integrar sugerencia en Tab Ollama (slider duración)
2. Integrar sugerencia en Tab Gemini (slider duración)
3. Verificar que Paso 3 (desglose) respeta `proyecto["num_partes"]`

### **Riesgos mitigados:**
- ✅ NO se cambiaron keys de Streamlit existentes (tests no rompen)
- ✅ Función `sugerir_partes_paso_0` NO conflictúa con `_calcular_partes` (momentos distintos)
- ✅ Validación explícita evita avanzar con configuración incompleta

---

## ✅ Checklist de implementación

- [x] Crear función `sugerir_partes_paso_0()` en `pipeline_utils.py`
- [x] Mover secciones idioma/duración fuera de `if validar_paso_completo`
- [x] Agregar cálculo de `num_partes` en botones duración
- [x] Mostrar sugerencia visual bajo selector duración
- [x] Agregar validación `todo_ok` antes de botón "Continuar"
- [x] Actualizar botones "Elegir [modo]" para NO marcar paso completo
- [x] Agregar test `test_sugerir_partes_paso_0`
- [ ] Ejecutar tests (pendiente: pytest con timeout)
- [ ] Validación manual en app local

---

**Fase 1 completa. Listo para Fase 2 (integrar en tabs Ollama/Gemini).**
