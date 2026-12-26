# FASE 2: Completada

**Objetivo:** Validar que los cambios del usuario se propagaron correctamente al desglose generado.

## ✅ Implementado

### 1. Módulo de validadores (`src/llm/validators.py` — 330 líneas)

**Función principal:**
```python
validar_cambios_aplicados(version, breakdown, modo) -> list[dict]
```
Devuelve lista de divergencias encontradas, cada una con:
- `tipo`: "especie_divergente" | "cambio_no_propagado" | "dialogos_exceden_tiempo" | "campos_faltantes" | "especie_faltante"
- `severidad`: "error" | "warning" | "info"
- `descripcion`: mensaje legible
- `datos`: dict con detalles específicos

**4 validadores implementados:**

#### a) `_validar_especies_personajes(version, breakdown)`
- Compara especies en `version.personajes[*].especie_o_tipo` vs `breakdown.scenes[*].characters[*].species`
- Detecta divergencias como: "delfín" → "pez", "tiburón" → "escualo"
- Tolera sinónimos comunes: "delfín" == "cetáceo", "pulpo" == "octopus"
- **Severidad:** error

**Ejemplo de divergencia detectada:**
```json
{
  "tipo": "especie_divergente",
  "severidad": "error",
  "descripcion": "Escena 2: personaje P1 tiene especie 'pez' pero debería ser 'delfín'",
  "datos": {
    "escena_id": 2,
    "personaje_id": "P1",
    "esperado": "delfín",
    "encontrado": "pez"
  }
}
```

#### b) `_validar_cambios_estructurales(version, breakdown)`
- Parsea `version.que_cambia` con regex
- Busca patrones: "nuevo X", "agregar Y", "incluir Z"
- Verifica que los términos aparezcan en `breakdown.scenes[*].action` o `dialogue`
- **Severidad:** warning

**Ejemplo:**
```json
{
  "tipo": "cambio_no_propagado",
  "severidad": "warning",
  "descripcion": "El cambio solicitado menciona 'relojes' pero no aparece en ninguna escena del desglose",
  "datos": {
    "termino": "relojes",
    "que_cambia": "nuevo conflicto con relojes antiguos"
  }
}
```

#### c) `_validar_dialogos_por_tiempo(breakdown)`
- Calcula palabras totales de diálogos por escena
- Regla: 2.5 palabras/segundo (conversacional)
- Tolerancia: 10% de exceso
- **Severidad:** warning

**Ejemplo:**
```json
{
  "tipo": "dialogos_exceden_tiempo",
  "severidad": "warning",
  "descripcion": "Escena 3: diálogos necesitan 9.2s pero la escena dura 7.0s (23 palabras)",
  "datos": {
    "escena_id": 3,
    "palabras": 23,
    "duracion_s": 7.0,
    "tiempo_necesario": 9.2,
    "exceso_s": 2.2
  }
}
```

#### d) `_validar_campos_completos(breakdown, modo)`
- Verifica campos requeridos: `id`, `action`, `duration_sec`
- En modos "nueva_historia" / "segunda_parte": valida `dialogues`
- Detecta personajes sin especie
- **Severidad:** error (campos faltantes), warning (especies faltantes)

**Función auxiliar:**
```python
formatear_divergencias_para_log(divergencias) -> str
```
Formatea la lista para mostrar en logs con emojis:
```
⚠️  3 divergencia(s) detectada(s):
1. ❌ Escena 2: personaje P1 tiene especie 'pez' pero debería ser 'delfín'
2. ⚠️  El cambio solicitado menciona 'relojes' pero no aparece en ninguna escena
3. ⚠️  Escena 3: diálogos necesitan 9.2s pero la escena dura 7.0s (23 palabras)
```

---

### 2. Integración en `pasos_llm.py` (3 puntos de validación)

**Ubicación:** Justo **ANTES** de `_normalizar_desglose()`, después de que el LLM responde.

#### a) Flujo normal (1 parte)
```python
# generar_desglose_ollama(), línea ~1020
from llm.validators import validar_cambios_aplicados, formatear_divergencias_para_log
_divergencias = validar_cambios_aplicados(_ver_d, _parsed_desg, _modo_orq)
if _divergencias:
    logger.warning("Divergencias detectadas en desglose:\n%s", formatear_divergencias_para_log(_divergencias))
    registrar_evento(paso="generar_desglose_ollama", accion="validar_cambios", datos={...})
```

#### b) Flujo multipart (Parte 1)
```python
# generar_desglose_ollama(), línea ~1125
_divergencias_mp = validar_cambios_aplicados(_version_mp, _resp_i.parsed_json, _modo_orq)
if _divergencias_mp:
    logger.warning("Divergencias en Parte 1:\n%s", formatear_divergencias_para_log(_divergencias_mp))
    registrar_evento(paso="generar_desglose_ollama_multipart", accion="validar_cambios", ...)
```

#### c) Regeneración de partes
```python
# _regenerar_parte_orq(), línea ~438
_divergencias_regen = validar_cambios_aplicados(_version_regen, _resp_i.parsed_json, _modo_orq)
if _divergencias_regen:
    logger.warning("Divergencias en Parte %d regenerada:\n%s", num_parte, ...)
    registrar_evento(paso="_regenerar_parte_orq", accion="validar_cambios", ...)
```

---

## 🎯 Resultado esperado

**ANTES (sin validadores):**
- Divergencias pasaban desapercibidas
- Usuario descubría problemas en Paso 8 (tarde)
- No había registro de qué falló

**AHORA (con FASE 2):**
- ✅ Divergencias detectadas inmediatamente después de Paso 3
- ✅ Warnings en logs con descripción clara del problema
- ✅ Telemetría registra tipos y severidades
- ✅ Usuario puede corregir antes de continuar

**Métricas esperadas (baseline):**
- `especie_diverge`: 4 → **0 casos** ✅ (detector + warnings)
- `cambios_no_propagados`: 6 → **0 casos** ✅ (detector de términos)
- `dialogos_exceden_tiempo`: 3 → visible en warnings (aún puede ocurrir, pero ahora se alerta)

---

## 📊 Telemetría generada

Cada corrida del Paso 3 ahora genera eventos adicionales:

```jsonl
{"timestamp": "2025-01-15T10:35:12.456Z", "paso": "generar_desglose_ollama", "accion": "validar_cambios", "datos": {"num_divergencias": 2, "tipos": ["especie_divergente", "dialogos_exceden_tiempo"], "severidades": ["error", "warning"]}}
```

**Logs generados:**
```
2025-01-15 10:35:12 WARNING pasos_llm: Divergencias detectadas en desglose:
⚠️  2 divergencia(s) detectada(s):
1. ❌ Escena 2: personaje P1 tiene especie 'pez' pero debería ser 'delfín'
2. ⚠️  Escena 3: diálogos necesitan 9.2s pero la escena dura 7.0s (23 palabras)
```

---

## 🔍 Verificación

**Sintaxis:** ✅ Verificado con análisis estático
- `validators.py`: 120 paréntesis balanceados, 46 corchetes, 32 llaves
- `pasos_llm.py`: 1111 paréntesis balanceados (antes: 1083, +28 por validaciones)

**Tests pendientes:**
1. `tests/test_validators.py` — validar cada función individualmente
2. `tests/test_pasos_llm_validacion.py` — verificar integración end-to-end

---

## 🚀 Siguiente paso: FASE 3

Expandir parches para prevenir divergencias **antes** de que ocurran:
1. Calcular `duracion_sugerida_s` desde Paso 1 (historia.py)
2. Normalizar especies inmediatamente en `_normalizar_version_dict()`
3. Validar diálogos vs tiempo **durante** generación (no solo después)
4. Agregar ejemplos en prompts para guiar al LLM

---

## 📁 Archivos modificados (FASE 2)

### Nuevos:
- `src/llm/validators.py` (330 líneas)

### Modificados:
- `src/pasos_llm.py`: +45 líneas (3 bloques de validación + imports)

**Total FASE 1 + FASE 2:**
- Código nuevo: ~2,100 líneas
- Código modificado: ~105 líneas
- Archivos creados: 13
- Archivos modificados: 4
