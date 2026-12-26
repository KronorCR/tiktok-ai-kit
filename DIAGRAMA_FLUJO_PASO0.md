# Diagrama de Flujo: Paso 0 (Inicio)

## 🔴 FLUJO ACTUAL (Problemático)

```
┌────────────────────────────────────────────────────────┐
│  Usuario entra a la app                                │
└────────────────┬───────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────┐
│  🎬 Paso 0: Inicio                                     │
│                                                        │
│  ┌──────────────────────────────────────────────────┐ │
│  │ Tarjeta 1: Nueva historia ✍️                     │ │
│  │ [Elegir Nueva historia]                          │ │
│  └──────────────────────────────────────────────────┘ │
│                                                        │
│  ┌──────────────────────────────────────────────────┐ │
│  │ Tarjeta 2: Remake 🎬                             │ │
│  │ [Elegir Remake]                                  │ │
│  └──────────────────────────────────────────────────┘ │
│                                                        │
│  ┌──────────────────────────────────────────────────┐ │
│  │ Tarjeta 3: Segunda parte ▶️                      │ │
│  │ [Elegir Segunda parte]                           │ │
│  └──────────────────────────────────────────────────┘ │
└────────────────┬───────────────────────────────────────┘
                 │ Usuario hace clic en "Elegir [modo]"
                 ▼
┌────────────────────────────────────────────────────────┐
│  marcar_paso_completo("inicio")                        │
└────────────────┬───────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────┐
│  if validar_paso_completo("inicio"):  ← SCROLL DOWN    │
│                                                        │
│    🌐 Idioma (ahora visible)                          │
│    [🇲🇽 ES] [🇺🇸 EN] [🇫🇷 FR] [🇩🇪 DE]               │
│                                                        │
└────────────────┬───────────────────────────────────────┘
                 │ Usuario hace clic en "Elegir"
                 ▼
┌────────────────────────────────────────────────────────┐
│  proyecto["idioma"] = "es-419"                         │
└────────────────┬───────────────────────────────────────┘
                 │
                 ▼ ← SCROLL DOWN AGAIN
┌────────────────────────────────────────────────────────┐
│    ⏱️ Duración (ahora visible)                        │
│    [Largo >1min: 72s] [Corto <10K: 40s]              │
│                                                        │
└────────────────┬───────────────────────────────────────┘
                 │ Usuario hace clic en "Elegir"
                 ▼
┌────────────────────────────────────────────────────────┐
│  proyecto["duracion_s"] = 72                           │
│  proyecto["duracion_modo"] = "largo"                   │
│                                                        │
│  ⚠️ NO SE CALCULA num_partes                          │
│  ⚠️ Usuario NO ve sugerencia de partes                │
└────────────────┬───────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────┐
│  [Continuar a Paso 1: Estilo →]                       │
└────────────────┬───────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────┐
│  Usuario SOLO descubre cuántas partes necesita         │
│  cuando llega al Paso 3 (Desglose)                    │
│                                                        │
│  "Esta historia tiene 15 escenas (138s).              │
│   Tu objetivo es 72s.                                 │
│   Se recomienda dividirla en 2 partes."              │
└────────────────────────────────────────────────────────┘

PROBLEMAS:
❌ Scroll obligatorio (idioma/duración ocultos hasta elegir modo)
❌ No puede cambiar modo después de elegir idioma sin scroll up
❌ No ve sugerencia de partes hasta Paso 3
❌ Configuración dispersa verticalmente
```

---

## 🟢 FLUJO PROPUESTO (Mejorado)

```
┌────────────────────────────────────────────────────────┐
│  Usuario entra a la app                                │
└────────────────┬───────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────┐
│  🎬 Paso 0: Configuración inicial                      │
│                                                        │
│  "Configura tu video en 3 pasos (todo visible):"      │
│                                                        │
│  ┌────────────────────────────────────────────────┐   │
│  │ 1️⃣ ¿Qué tipo de video quieres crear?          │   │
│  │                                                │   │
│  │  ┌────────────┬────────────┬────────────┐     │   │
│  │  │ Nueva      │ Remake     │ Segunda    │     │   │
│  │  │ historia   │            │ parte      │     │   │
│  │  │ ✍️         │ 🎬         │ ▶️         │     │   │
│  │  │ [Elegir]   │ [Elegir]   │ [Elegir]   │     │   │
│  │  └────────────┴────────────┴────────────┘     │   │
│  └────────────────────────────────────────────────┘   │
│                                                        │
│  ┌────────────────────────────────────────────────┐   │
│  │ 2️⃣ ¿En qué idioma?                             │   │
│  │                                                │   │
│  │  [🇲🇽 Español] [🇺🇸 Inglés]                   │   │
│  │  [🇫🇷 Francés] [🇩🇪 Alemán]                   │   │
│  └────────────────────────────────────────────────┘   │
│                                                        │
│  ┌────────────────────────────────────────────────┐   │
│  │ 3️⃣ ¿Qué duración objetivo?                     │   │
│  │                                                │   │
│  │  [Largo: >1 min (72s)] [Corto: <10K (40s)]    │   │
│  └────────────────────────────────────────────────┘   │
│                                                        │
│  ┌────────────────────────────────────────────────┐   │
│  │ 💡 Sugerencia (calculada en tiempo real):      │   │
│  │                                                │   │
│  │   "Con 72s, recomendamos 1 parte"             │   │
│  │   o                                            │   │
│  │   "Con 138s de material, recomendamos 2 partes"│   │
│  └────────────────────────────────────────────────┘   │
│                                                        │
│  ┌────────────────────────────────────────────────┐   │
│  │ if modo and idioma and duracion_s:             │   │
│  │   [Continuar a Paso 1: Estilo →]  (enabled)    │   │
│  │ else:                                          │   │
│  │   ⚠️ Completa los 3 campos para continuar      │   │
│  └────────────────────────────────────────────────┘   │
└────────────────┬───────────────────────────────────────┘
                 │ Usuario hace clic en "Continuar"
                 ▼
┌────────────────────────────────────────────────────────┐
│  proyecto["modo"] = "nueva_historia"                   │
│  proyecto["idioma"] = "es-419"                         │
│  proyecto["duracion_s"] = 72                           │
│  proyecto["duracion_modo"] = "largo"                   │
│  proyecto["num_partes"] = 1  ← ✅ CALCULADO AQUÍ      │
│                                                        │
│  marcar_paso_completo("inicio")                        │
│  proyecto["paso_actual"] = "estilo"                    │
└────────────────┬───────────────────────────────────────┘
                 │
                 ▼
┌────────────────────────────────────────────────────────┐
│  Usuario YA SABE que necesita 1 parte                 │
│  antes de invertir tiempo en Paso 1-2                 │
│                                                        │
│  Paso 3 (Desglose) confirma:                          │
│  "Tu elección de 1 parte es correcta."                │
└────────────────────────────────────────────────────────┘

MEJORAS:
✅ Todo visible en una sola pantalla (sin scroll obligatorio)
✅ Usuario puede cambiar modo/idioma/duración en cualquier orden
✅ Sugerencia de partes visible ANTES de continuar
✅ Validación clara: botón disabled hasta completar 3 campos
✅ Configuración compacta y organizada
```

---

## 🔄 Comparación de interacciones

| Acción                                | ANTES                           | DESPUÉS                      |
|---------------------------------------|---------------------------------|------------------------------|
| Ver todas las opciones                | 3 scrolls                       | 0 scrolls (todo visible)     |
| Cambiar modo después de elegir idioma | Scroll up                       | Clic directo                 |
| Saber cuántas partes necesita         | Paso 3 (desglose)               | Paso 0 (inicio)              |
| Configurar idioma + duración          | 2 secciones separadas (ocultas) | 2 secciones visibles siempre |
| Validación para continuar             | Implícita                       | Explícita (botón disabled)   |
| Tiempo hasta saber configuración      | ~5 min (tras generar desglose)  | 30 seg (en Paso 0)           |

---

## 📐 Lógica de sugerencia de partes

```
┌──────────────────────────────────────────────────┐
│  Usuario elige duración_s                        │
└────────────────┬─────────────────────────────────┘
                 │
                 ▼
┌──────────────────────────────────────────────────┐
│  ¿Tiene video de referencia?                     │
│  (remake / segunda_parte)                        │
└────────┬────────────────────────┬────────────────┘
         │ SÍ                     │ NO
         ▼                        ▼
┌────────────────────┐  ┌────────────────────────┐
│ ffprobe video      │  │ Usar duracion_s        │
│ → material_s       │  │ como material_s        │
└────────┬───────────┘  └────────┬───────────────┘
         │                       │
         └───────────┬───────────┘
                     ▼
         ┌───────────────────────┐
         │ sugerir_partes_paso_0 │
         │ (material_s, 72)      │
         └───────────┬───────────┘
                     │
         ┌───────────▼───────────┐
         │  material ≤ 83s?      │
         └─────┬─────────┬───────┘
               │ SÍ      │ NO
               ▼         ▼
           ┌───────┐  ┌────────────┐
           │ 1     │  │ ceil(M/72) │
           │ parte │  │ max 2      │
           └───┬───┘  └─────┬──────┘
               │            │
               └──────┬─────┘
                      ▼
              ┌───────────────┐
              │ Mostrar en UI │
              │ "💡 Con 72s,  │
              │ recomendamos  │
              │ X parte(s)"   │
              └───────────────┘
```

**Fórmula:**
```python
OBJETIVO_POR_PARTE = 72  # segundos óptimos por parte TikTok
TOLERANCIA = 0.15        # 15% de margen

umbral = 72 * 1.15 = 83s

if material ≤ 83s:
    return 1
else:
    return min(2, ceil(material / 72))
```

**Ejemplos:**
- 40s → 1 parte (corto <10K)
- 72s → 1 parte (largo, dentro umbral)
- 83s → 1 parte (justo en umbral)
- 84s → 2 partes (supera umbral)
- 90s → 2 partes (ceil(90/72) = 2)
- 138s → 2 partes (ceil(138/72) = 2)
- 180s → 2 partes (ceil(180/72) = 3, cap a 2)

---

## 🎯 Beneficios del nuevo flujo

### **Para el usuario:**
1. **Experiencia más fluida:** todo en una pantalla
2. **Control total:** cambiar cualquier campo sin restricciones
3. **Información anticipada:** saber cuántas partes necesita ANTES de generar
4. **Menos sorpresas:** no descubrir tarde que necesita 2 partes

### **Para el sistema:**
1. **Validación temprana:** detectar videos muy largos antes del desglose
2. **Mejor UX:** sugerencias contextuales en tiempo real
3. **Menos regeneraciones:** usuario ya sabe qué esperar
4. **Datos completos:** `proyecto["num_partes"]` disponible desde Paso 0

### **Para el código:**
1. **Separación de responsabilidades:**
   - `sugerir_partes_paso_0`: sugerencia temprana (Paso 0)
   - `_calcular_partes`: cálculo definitivo (Paso 3, después del breakdown)
2. **Testeable:** lógica simple con casos de prueba claros
3. **Backward compatible:** sesiones viejas sin `num_partes` → default a 1
4. **Sin side effects:** cambios localizados en `pasos_inicio.py` y `pipeline_utils.py`

---

## ⚡ Cambios técnicos clave

### **Archivo 1: `src/ui/pasos_inicio.py`**

**Antes (línea 442):**
```python
if validar_paso_completo(proyecto, "inicio"):
    st.divider()
    st.markdown("### 🌐 ¿En qué idioma quieres tu TikTok?")
    # ... idioma + duración ocultos hasta elegir modo ...
```

**Después:**
```python
# Siempre mostrar idioma y duración (sin condición)
st.divider()
st.markdown("### 2️⃣ ¿En qué idioma?")
# ... chips idioma ...

st.markdown("### 3️⃣ ¿Qué duración objetivo?")
# ... chips duración ...

# Calcular y mostrar sugerencia
if proyecto.get("duracion_s"):
    from pipeline_utils import sugerir_partes_paso_0
    partes = sugerir_partes_paso_0(int(proyecto["duracion_s"]))
    proyecto["num_partes"] = partes
    st.info(f"💡 Con {proyecto['duracion_s']}s, recomendamos **{partes} parte(s)**")

# Validar que todo esté completo
todo_ok = (
    proyecto.get("modo") and
    proyecto.get("idioma") and
    proyecto.get("duracion_s")
)

if todo_ok:
    if st.button("Continuar →", type="primary"):
        marcar_paso_completo(proyecto, "inicio")
        proyecto["paso_actual"] = "estilo"
        guardar_sesion_proyecto(proyecto)
        st.rerun()
else:
    st.caption("⚠️ Completa los 3 campos para continuar")
```

### **Archivo 2: `src/pipeline_utils.py`**

**Agregar después de `calcular_sugerencia_duracion` (línea ~1573):**
```python
def sugerir_partes_paso_0(
    duracion_s: int,
    material_estimado_s: Optional[int] = None,
) -> int:
    """Sugiere número de partes según duración objetivo del usuario (Paso 0).
    
    Esta función es una sugerencia TEMPRANA antes del desglose.
    El cálculo definitivo lo hace _calcular_partes en Paso 3.
    
    Args:
        duracion_s: Duración objetivo elegida en Paso 0 (40, 72, 90, etc.)
        material_estimado_s: Duración real del video original (opcional)
    
    Returns:
        1 o 2 (máximo 2 partes en Paso 0 para no abrumar)
    """
    material = material_estimado_s if material_estimado_s else duracion_s
    
    OBJETIVO_POR_PARTE = 72
    TOLERANCIA = 0.15
    
    umbral = OBJETIVO_POR_PARTE * (1.0 + TOLERANCIA)  # ~83s
    
    if material <= umbral:
        return 1
    
    partes = int(-(-material // OBJETIVO_POR_PARTE))
    return min(2, partes)
```

### **Archivo 3: `tests/test_app_v2.py`**

**Agregar test:**
```python
def test_sugerir_partes_paso_0():
    from pipeline_utils import sugerir_partes_paso_0
    
    assert sugerir_partes_paso_0(40) == 1
    assert sugerir_partes_paso_0(72) == 1
    assert sugerir_partes_paso_0(83) == 1
    assert sugerir_partes_paso_0(84) == 2
    assert sugerir_partes_paso_0(138) == 2
    assert sugerir_partes_paso_0(180) == 2  # cap a 2
```

---

## 🔧 Comandos de verificación

```powershell
# 1. Ejecutar tests
.\.venv\Scripts\pytest -q --tb=short

# 2. Iniciar app y probar Paso 0
.\.venv\Scripts\streamlit run src/app_v2.py

# 3. Verificar que sugerencia se muestra
# → Crear sesión nueva
# → Elegir "Largo >1min"
# → Ver: "💡 Con 72s, recomendamos 1 parte"
# → Cambiar a duración personalizada 90s
# → Ver: "💡 Con 90s, recomendamos 2 partes"
```

---

**Fin del diagrama**
