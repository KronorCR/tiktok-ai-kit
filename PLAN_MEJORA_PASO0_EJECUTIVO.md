# Plan de Mejora: Flujo Inicio + Sistema de Partes

**Fecha:** 2025-01-23  
**Estado:** Propuesta pendiente de aprobación  
**Prioridad:** ALTA  
**Esfuerzo:** 2-3 horas (incluye tests)

---

## 📋 Resumen ejecutivo

### **Problema 1: Flujo lineal obligatorio**
Usuario debe elegir modo → scroll down → idioma → scroll down → duración.  
No puede cambiar modo después de elegir idioma sin "devolverse" (scroll up).

### **Problema 2: Sugerencia de partes tardía**
Usuario elige duración en Paso 0 (40s o 72s) pero NO ve sugerencia de cuántas partes necesita.  
Solo lo descubre en Paso 3 (desglose), cuando ya invirtió tiempo en Paso 1-2.

---

## ✅ Solución propuesta

### **Cambio 1: Flujo no-lineal (todo visible)**
- Mover idioma + duración FUERA del `if validar_paso_completo("inicio")`
- Usuario ve todo en una sola pantalla sin scroll
- Puede cambiar modo/idioma/duración en cualquier orden
- Validación clara: botón "Continuar" disabled hasta completar 3 campos

### **Cambio 2: Sugerencia de partes en Paso 0**
- Agregar función `sugerir_partes_paso_0(duracion_s)` en `pipeline_utils.py`
- Mostrar en UI: "💡 Con 72s, recomendamos 1 parte"
- Guardar `proyecto["num_partes"]` desde Paso 0
- Usuario sabe desde el inicio cuántas partes necesita

---

## 🎯 Beneficios

| Aspecto                    | Antes                          | Después                       |
|----------------------------|--------------------------------|-------------------------------|
| Interacción                | 3 scrolls obligatorios         | 0 scrolls (todo visible)      |
| Flexibilidad               | Flujo lineal rígido            | Cambios en cualquier orden    |
| Información de partes      | Paso 3 (tras 5 min)            | Paso 0 (en 30 seg)            |
| Sorpresas tarde            | "Necesitas 2 partes" (tarde)   | Sugerencia anticipada         |
| UX                         | Confusa (dispersa verticalmente)| Clara (compacta, organizada) |

---

## 📐 Lógica de sugerencia de partes

```python
def sugerir_partes_paso_0(duracion_s: int) -> int:
    """
    40s → 1 parte
    72s → 1 parte
    83s → 1 parte (umbral 72*1.15)
    84s → 2 partes
    90s → 2 partes
    138s → 2 partes
    180s → 2 partes (cap a 2 en Paso 0)
    """
    OBJETIVO_POR_PARTE = 72
    TOLERANCIA = 0.15
    
    umbral = OBJETIVO_POR_PARTE * (1.0 + TOLERANCIA)  # ~83s
    
    if duracion_s <= umbral:
        return 1
    else:
        return min(2, math.ceil(duracion_s / OBJETIVO_POR_PARTE))
```

---

## 🔧 Implementación

### **Fase 1: Refactorizar Paso 0** (1-2h)
1. Mover secciones idioma/duración fuera de `if validar_paso_completo`
2. Agregar validación `todo_ok = modo and idioma and duracion_s`
3. Agregar función `sugerir_partes_paso_0()` en `pipeline_utils.py`
4. Mostrar sugerencia bajo selector de duración
5. Agregar test `test_sugerir_partes_paso_0`

### **Fase 2: Integrar en tabs** (30min)
1. Agregar sugerencia en Tab Ollama (slider duración)
2. Agregar sugerencia en Tab Gemini (slider duración)
3. Guardar `proyecto["num_partes"]` en cada cambio

### **Fase 3: Validación** (30min)
1. Tests pasan
2. Crear sesión nueva y verificar sugerencia
3. Confirmar que Paso 3 respeta `num_partes` de Paso 0

---

## 📊 Comparación visual

### **ANTES:**
```
Paso 0:
┌─────────────────────┐
│ Tarjeta modo        │ ← Usuario elige modo
└─────────────────────┘
         ↓ clic "Elegir"
┌─────────────────────┐
│ ⚠️ SCROLL DOWN      │ ← Ahora ve idioma
│ Chips idioma        │
└─────────────────────┘
         ↓ clic "Elegir"
┌─────────────────────┐
│ ⚠️ SCROLL DOWN      │ ← Ahora ve duración
│ Chips duración      │
└─────────────────────┘
         ↓ clic "Elegir"
┌─────────────────────┐
│ [Continuar]         │
└─────────────────────┘

❌ 3 scrolls obligatorios
❌ No ve sugerencia de partes
```

### **DESPUÉS:**
```
Paso 0 (todo visible):
┌─────────────────────┐
│ 1️⃣ Modo             │
│ [Nueva] [Remake]    │
│                     │
│ 2️⃣ Idioma           │
│ [ES] [EN] [FR]      │
│                     │
│ 3️⃣ Duración         │
│ [Largo] [Corto]     │
│                     │
│ 💡 Sugerencia:      │
│ "Con 72s,           │
│  recomendamos       │
│  1 parte"           │
│                     │
│ if todo_ok:         │
│   [Continuar] ✅    │
│ else:               │
│   [Continuar] 🔒    │
└─────────────────────┘

✅ 0 scrolls
✅ Sugerencia visible
✅ Validación clara
```

---

## 🚨 Riesgos

1. **Tests pueden fallar si cambias keys de Streamlit**  
   → Mitigación: NO cambiar keys existentes, solo agregar nuevos

2. **Sugerencia incorrecta si no hay video**  
   → Mitigación: usar `duracion_s` como fallback (conservador)

3. **Conflicto con `_calcular_partes` existente**  
   → Mitigación: Dos funciones distintas para dos momentos distintos:
   - `sugerir_partes_paso_0`: sugerencia temprana (Paso 0)
   - `_calcular_partes`: cálculo definitivo (Paso 3, después del breakdown)

---

## 📂 Archivos afectados

```
src/
├── ui/
│   └── pasos_inicio.py         ← Refactorizar Paso 0 (líneas 324-603)
├── pipeline_utils.py           ← Agregar sugerir_partes_paso_0()
└── pasos_llm.py                ← Validar coherencia con _calcular_partes

tests/
└── test_app_v2.py              ← Agregar test_sugerir_partes_paso_0

docs/
├── DIAGNOSTICO_FLUJO_INICIO_PARTES.md   ← Diagnóstico completo
├── DIAGRAMA_FLUJO_PASO0.md              ← Diagramas antes/después
└── PLAN_MEJORA_PASO0_EJECUTIVO.md       ← Este resumen
```

---

## ✅ Checklist de aprobación

Antes de implementar, confirma:

- [ ] ¿El flujo no-lineal (todo visible) es la UX deseada?
- [ ] ¿La sugerencia de partes en Paso 0 es útil o abrumadora?
- [ ] ¿El cap de 2 partes en Paso 0 es correcto? (evita sugerir 3+ partes)
- [ ] ¿La función `sugerir_partes_paso_0` debe usar `material_estimado_s` si hay video?
- [ ] ¿Los tests existentes cubren los contratos protegidos?

---

## 🚀 Próximos pasos

1. **Usuario revisa y aprueba plan**
2. **Implementar Fase 1 (refactor Paso 0)**
3. **Ejecutar tests: `.\.venv\Scripts\pytest -q --tb=short`**
4. **Implementar Fase 2 (integrar en tabs)**
5. **Validación manual (crear sesión nueva, probar sugerencias)**
6. **Commit + push a Railway**

---

## 📝 Notas adicionales

- **Backward compatibility:** Sesiones viejas sin `num_partes` → default a 1
- **Persistencia:** Campo `num_partes` ya existe en `sessions_schema.sql`
- **Consistencia:** Paso 3 debe respetar `proyecto["num_partes"]` de Paso 0
- **Documentación:** Reglas en `AGENTS.md` sección 2 (contratos protegidos)

---

**¿Apruebas el plan para comenzar implementación?**
