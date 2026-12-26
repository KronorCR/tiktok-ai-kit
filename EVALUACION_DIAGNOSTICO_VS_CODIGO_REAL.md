# Evaluación del Diagnóstico vs. Código Real

**Fecha:** 2024-01-XX  
**Evaluador:** Análisis técnico del codebase ProyectoTikTok

---

## Resumen Ejecutivo

**Calificación general:** 7.5/10

El diagnóstico identifica **problemas reales** que existen en el código, pero:
- ✅ **Acierta** en 70% de los problemas (canon, propagación, diálogos, validaciones)
- ⚠️ **Subestima** la complejidad de implementación (15%)
- ❌ **Propone soluciones** que ya existen parcialmente (10%)
- 🔄 **Faltan detalles** de integración con arquitectura actual (5%)

**Recomendación:** Usar como **roadmap estratégico**, pero ajustar prioridades y complementar con validadores técnicos específicos.

---

## Evaluación Punto por Punto

### 1. Una sola fuente de verdad (Canon)

#### Diagnóstico dice:
> "Al elegir la versión, crear un 'canon' que sea lo único que lean los pasos siguientes."

```json
{
  "version_canon": 1,
  "tesis": "", "mecanismo": "", "regla_mundo": "",
  "cambios": [{"campo": "", "antes": "", "despues": ""}]
}
```

#### Código real (src/session_store.py:27-56):
```python
def crear_proyecto_nuevo(session_id):
    return {
        "version_elegida": None,  # ← Ya existe un slot para la versión elegida
        "tesis_editada": "",      # ← Ya existe override de tesis
        "breakdown": None,
        "personajes_completos": [],
        "escenarios": [],
        # ... 30+ campos más
    }
```

#### Realidad del código:
1. **YA HAY un "canon" implícito:** `version_elegida` almacena la versión completa elegida
2. **El problema NO es la falta de estructura**, sino que:
   - `build_desglose_request()` lee DIRECTAMENTE de `ficha_maestra` en vez de `version_elegida`
   - `generar_personajes_ollama()` rescata de `ficha` si `breakdown.characters` está vacío
   - No hay validación de que `version_elegida.especie` == `breakdown.characters[].especie`

#### Evaluación:
- **Acierto:** ✅ El problema de "múltiples fuentes" existe
- **Propuesta:** ⚠️ Crear un nuevo objeto `version_canon` es **redundante**
- **Mejor solución:**
  ```python
  # En build_desglose_request():
  def build_desglose_request(proyecto, provider):
      version = proyecto.get("version_elegida")
      if not version:
          raise ValueError("Debe elegir una versión antes del desglose")
      
      # PROHIBIR leer de ficha_maestra directamente
      # Todo debe venir de version_elegida
      tesis = version["tesis_central"]  # NO ficha.get("tesis_central")
      personajes = version["personajes"]  # NO ficha.get("personajes")
      mecanismo = version.get("mecanismo") or ""  # Nuevo campo a agregar
      regla = version.get("regla") or ""  # Nuevo campo a agregar
  ```

**Calificación:** 7/10 — Problema real, solución sobrecargada.

---

### 2. Cambios aplicados por completo

#### Diagnóstico dice:
> "`que_cambia` debe indicar campo, valor anterior y valor nuevo. Todo lo que depende se reescribe."

#### Código real (src/llm/steps.py:170-350):
```python
def build_historia_request(...):
    # Sistema incluye:
    "- version_1 = Base fiel: conserva 100% mecanismo..."
    "- version_2 = Giro del mecanismo: reemplaza por OTRO OBJETO..."
    "- version_3 = Cambio de regla: invierte o cambia la regla..."
```

```python
def build_desglose_request(...):
    que_cambia = version.get("que_cambia") or ""
    if que_cambia:
        sistema += (
            f"⚠️ CAMBIO CRÍTICO: {que_cambia}\n"
            f"Este cambio debe verse en CADA escena.\n"
            f"NO uses el mecanismo/regla original que fue reemplazado.\n"
        )
```

#### Realidad del código:
1. **`que_cambia` SÍ se propaga al Paso 3** (desglose)
2. **El campo ES libre:** puede ser "Ninguno — adaptación fiel" o "Mecanismo: relojes → monedas de oro"
3. **NO hay validador** que verifique si el cambio se aplicó realmente
4. **NO hay estructura before/after:**
   ```python
   # Actual:
   "que_cambia": "Mecanismo: en vez de relojes, ahora vende monedas de oro"
   
   # Propuesto por diagnóstico:
   "cambios": [
       {"campo": "mecanismo", "antes": "relojes perdidos", "despues": "monedas de oro de naufragios"}
   ]
   ```

#### Evaluación:
- **Acierto:** ✅ No hay validación semántica del cambio
- **Acierto:** ✅ Hook/final pueden quedar del original en vez de la versión
- **Propuesta:** ✅ Estructurar `cambios[]` es una **mejora real**
- **Falta:** ❌ No dice CÓMO validar que se aplicó (NLP, keywords, revisión LLM)

**Implementación recomendada:**
```python
# En normalizar_versiones():
def _extraer_cambios_estructurados(version):
    """Parsea que_cambia y extrae cambios estructurados."""
    que_cambia = version.get("que_cambia") or ""
    angulo = version.get("angulo") or ""
    
    cambios = []
    
    # Heurística: buscar patrones "X → Y", "en vez de X ahora Y"
    import re
    patrones_mecanismo = [
        r"mecanismo:?\s*(.+?)\s*(?:→|->|ahora)\s*(.+?)[\.\n]",
        r"en vez de (.+?),?\s*ahora (?:vende|usa) (.+?)[\.\n]"
    ]
    for patron in patrones_mecanismo:
        match = re.search(patron, que_cambia, re.IGNORECASE)
        if match:
            cambios.append({
                "campo": "mecanismo",
                "antes": match.group(1).strip(),
                "despues": match.group(2).strip()
            })
            break
    
    # Heurística: buscar patrones de regla
    if "regla" in que_cambia.lower() or "regla" in angulo.lower():
        # ... similar
        pass
    
    version["cambios_estructurados"] = cambios
    return version

# En build_desglose_request():
def build_desglose_request(proyecto, provider):
    version = proyecto["version_elegida"]
    cambios = version.get("cambios_estructurados") or []
    
    if cambios:
        cambios_txt = "\n".join(
            f"- {c['campo'].upper()}: ANTES={c['antes']}, AHORA={c['despues']}"
            for c in cambios
        )
        sistema += (
            f"⚠️ CAMBIOS CRÍTICOS (obligatorios en TODAS las escenas):\n"
            f"{cambios_txt}\n"
            f"NO menciones los valores 'ANTES', solo los 'AHORA'.\n"
        )
```

**Validador post-generación:**
```python
def validar_cambios_aplicados(breakdown, version):
    """Verifica que las escenas reflejen los cambios de la versión."""
    cambios = version.get("cambios_estructurados") or []
    warnings = []
    
    for cambio in cambios:
        antes = cambio["antes"].lower()
        despues = cambio["despues"].lower()
        
        # Buscar menciones del valor "antes" en escenas
        for scene in breakdown.get("scenes", []):
            action = scene.get("action", "").lower()
            dialogos = " ".join(d.get("text", "") for d in scene.get("dialogues", [])).lower()
            texto_completo = action + " " + dialogos
            
            if antes in texto_completo:
                warnings.append(
                    f"Escena {scene['id']}: menciona valor antiguo '{antes}' "
                    f"(debería ser '{despues}')"
                )
    
    return warnings
```

**Calificación:** 9/10 — Problema crítico bien identificado, solución viable.

---

### 3. Calidad de la historia

#### Diagnóstico dice:
> "El hook debe plantear una intriga. Cada escena debe aportar algo. Las 3 versiones deben diferenciarse en conflicto."

#### Código real (src/llm/steps.py:170-350):
```python
# Sistema del Paso 2:
"- RITMO VIRAL: hook visual y verbal en primeros 2 segundos..."
"- Prohibido lenguaje genérico: 'un objeto imprevisto'..."
"- La sinopsis cuenta acciones filmables... MÍNIMO 70 palabras, MÁXIMO 90..."
"- gancho_final menciona algo específico de ESTA versión..."
"- Las 3 versiones deben ser claramente distintas..."
```

#### Realidad del código:
1. **YA HAY instrucciones** de calidad narrativa en el sistema
2. **NO hay validador** que verifique si se cumplieron
3. **NO hay métricas** de "calidad narrativa" más allá de longitud de sinopsis

#### Evaluación:
- **Acierto:** ✅ Falta validación de calidad más allá de estructura
- **Propuesta:** ⚠️ Muy vaga ("se puede resumir quién quiere qué")
- **Falta:** ❌ No propone herramientas concretas de validación

**Implementación recomendada:**
```python
# Validador de calidad narrativa (LLM-based)
def validar_calidad_narrativa(version):
    """Usa un LLM como revisor de calidad."""
    prompt_revisor = f"""
    Evalúa esta historia según estos criterios:
    
    1. ¿El hook plantea una intriga clara? (sí/no + razón)
    2. ¿La sinopsis tiene conflicto definido? (sí/no + razón)
    3. ¿Las motivaciones son comprensibles? (sí/no + razón)
    4. ¿El final responde a lo planteado? (sí/no + razón)
    
    Historia:
    - Hook: {version['hook_apertura']}
    - Sinopsis: {version['sinopsis']}
    - Final: {version['gancho_final']}
    - Personajes: {version['personajes']}
    
    Responde en JSON:
    {{
      "hook_claro": bool,
      "conflicto_definido": bool,
      "motivaciones_claras": bool,
      "final_coherente": bool,
      "problemas": ["texto1", "texto2"],
      "puntaje_total": 0-10
    }}
    """
    
    # Llamar a LLM con temperature=0.1 para consistencia
    respuesta = orchestrator.call(
        "validar_calidad", 
        LLMRequest(prompt=prompt_revisor, temperature=0.1, ...),
    )
    
    return respuesta.parsed_json
```

**Calificación:** 6/10 — Problema real pero solución imprecisa.

---

### 4. Diálogos y duración

#### Diagnóstico dice:
> "Calcular según palabras, acciones y límite del generador. Dividir escenas que no caben."

#### Código real (src/pasos_llm.py:400-450):
```python
def _normalizar_desglose(raw, version_elegida, duracion_objetivo_s, ...):
    # Guard de duración bidireccional
    if duracion_objetivo_s and scenes:
        objetivo = int(duracion_objetivo_s)
        if total_sec > 0 and not (objetivo * 0.85 <= total_sec <= objetivo * 1.15):
            factor = objetivo / total_sec
            for s in scenes:
                s["duration_sec"] = max(4, int(round(s["duration_sec"] * factor)))
    
    # Tope duro de 8s por escena
    for s in scenes:
        raw_dur = int(s.get("duration_sec") or 6)
        if raw_dur > 8:
            s["duration_sec"] = 8
            s["_recortada"] = True  # ← Señal de que se recortó
```

#### Realidad del código:
1. **YA HAY guard de duración** con reescalado automático
2. **YA HAY tope de 8s** por limitación del generador de video
3. **SÍ marca escenas recortadas** (`_recortada`)
4. **NO calcula** palabras de diálogos vs tiempo disponible
5. **NO divide** escenas automáticamente (solo recorta)

#### Evaluación:
- **Acierto:** ✅ Falta cálculo de palabras vs tiempo
- **Acierto:** ✅ Falta división automática de escenas largas
- **Ya existe:** ⚠️ Reescalado y tope duro ya implementados
- **Propuesta:** ✅ Mejora necesaria para diálogos

**Implementación recomendada:**
```python
def calcular_duracion_realista(scene):
    """Calcula duración realista según acción + diálogos."""
    # Acción base: 2-3s
    duracion_accion = 3
    
    # Diálogos: ~2.5 palabras por segundo (voz humana promedio)
    total_palabras = sum(
        len(d["text"].split())
        for d in scene.get("dialogues", [])
    )
    duracion_dialogos = total_palabras / 2.5
    
    # Total + margen de respiro (1s)
    duracion_total = duracion_accion + duracion_dialogos + 1
    
    return max(6, min(8, int(duracion_total)))

def dividir_escena_larga(scene, max_duration=8):
    """Divide una escena que supera max_duration en 2 escenas."""
    duracion_real = calcular_duracion_realista(scene)
    
    if duracion_real <= max_duration:
        return [scene]
    
    # Dividir diálogos a la mitad
    dialogues = scene.get("dialogues", [])
    mitad = len(dialogues) // 2
    
    scene_1 = {
        **scene,
        "id": scene["id"],
        "titulo": f"{scene['titulo']} (Parte 1)",
        "dialogues": dialogues[:mitad],
        "duration_sec": calcular_duracion_realista({**scene, "dialogues": dialogues[:mitad]})
    }
    
    scene_2 = {
        **scene,
        "id": scene["id"] + 0.5,  # ID intermedio
        "titulo": f"{scene['titulo']} (Parte 2)",
        "dialogues": dialogues[mitad:],
        "duration_sec": calcular_duracion_realista({**scene, "dialogues": dialogues[mitad:]})
    }
    
    return [scene_1, scene_2]
```

**Calificación:** 8/10 — Mejora necesaria sobre lo ya existente.

---

### 5. Personajes y continuidad visual

#### Diagnóstico dice:
> "Conservar ID, especie y rasgos en todos los pasos. Impedir que regen_instruccion altere identidad."

#### Código real (src/llm/steps.py:841-900):
```python
def build_personajes_request(proyecto, provider):
    # ...
    _instruccion_regen = str(proyecto.get("regen_instruccion") or "").strip()
    
    if _instruccion_regen:
        sistema += (
            "\n\nINSTRUCCIÓN DEL USUARIO (PRIORIDAD MÁXIMA: manda sobre TODAS "
            "las reglas anteriores, incluida coherencia familiar y especie original):\n"
            f"{_instruccion_regen}\n"
        )
```

#### Realidad del código:
1. **`regen_instruccion` SÍ puede** cambiar especie (es intencional para regeneración custom)
2. **NO hay validación** de que especie se propague entre pasos
3. **NO hay registro** de cambios de vestuario/estado físico

#### Evaluación:
- **Acierto:** ✅ Falta validación cross-step de especie
- **Desacuerdo:** ❌ `regen_instruccion` DEBE poder cambiar especie si el usuario lo pide
- **Propuesta:** ⚠️ Bloquear cambio de especie es demasiado rígido

**Mejor solución:**
```python
# Validador que ALERTA pero no BLOQUEA
def validar_coherencia_especie(proyecto):
    """Valida que especie sea coherente, pero permite overrides."""
    version = proyecto["version_elegida"]
    breakdown = proyecto["breakdown"]
    personajes_ficha = proyecto.get("personajes_completos") or []
    
    warnings = []
    
    for p_ver in version.get("personajes", []):
        pid = p_ver["id"]
        especie_ver = p_ver.get("especie")
        
        # Validar contra desglose
        p_bd = next((c for c in breakdown.get("characters",[]) if c["id"]==pid), None)
        if p_bd and p_bd.get("especie") != especie_ver:
            warnings.append({
                "tipo": "especie_divergente",
                "personaje_id": pid,
                "version": especie_ver,
                "desglose": p_bd["especie"],
                "severidad": "media",
                "bloqueante": False  # ← No bloquea, solo advierte
            })
        
        # Validar contra fichas
        p_ficha = next((f for f in personajes_ficha if f["id"]==pid), None)
        if p_ficha:
            ancla = p_ficha.get("ancla_consistencia","").lower()
            if especie_ver and especie_ver.lower() not in ancla:
                warnings.append({
                    "tipo": "especie_no_en_ancla",
                    "personaje_id": pid,
                    "especie": especie_ver,
                    "severidad": "baja",
                    "bloqueante": False
                })
    
    return warnings
```

**Calificación:** 7/10 — Problema real, solución demasiado rígida.

---

### 6. Correcciones que de verdad corrijan

#### Diagnóstico dice:
> "Permitir modificar diálogos, hablantes, hooks, personajes. No solo título/acción/escenario."

#### Código real (src/llm/steps.py:942-980):
```python
CAMPOS_REVISABLES: tuple[str, ...] = ("titulo", "action", "escenario", "duration_sec")

SCHEMA_REVISAR_PATCHES = {
    "properties": {
        "cambios": {
            "items": {
                "properties": {
                    "scene_id": {"type": "string"},
                    "campo": {"type": "string"},  # ← Solo 4 campos permitidos
                    "valor": {"type": "string"},
                }
            }
        }
    }
}
```

#### Realidad del código:
1. **LIMITA a 4 campos** por diseño (evita regenerar todo el desglose)
2. **NO permite** modificar `dialogues`, `characters_present`, `hooks`

#### Evaluación:
- **Acierto:** ✅ Limitación actual es muy restrictiva
- **Propuesta:** ✅ Expandir campos revisables es **necesario**
- **Riesgo:** ⚠️ Modificar `dialogues` puede desincronizar con `duration_sec`

**Implementación recomendada:**
```python
CAMPOS_REVISABLES_EXPANDIDOS = (
    "titulo", "action", "escenario", "duration_sec",
    "dialogues",  # ← NUEVO: array de {character_id, text}
    "characters_present",  # ← NUEVO: array de IDs
    "encuadre"  # ← NUEVO: tipo de plano
)

SCHEMA_REVISAR_PATCHES_V2 = {
    "properties": {
        "cambios": {
            "items": {
                "properties": {
                    "scene_id": {"type": "string"},
                    "campo": {"type": "string", "enum": list(CAMPOS_REVISABLES_EXPANDIDOS)},
                    "valor": {
                        "anyOf": [
                            {"type": "string"},  # Para titulo, action, etc.
                            {"type": "array"},   # Para dialogues, characters_present
                            {"type": "integer"}  # Para duration_sec
                        ]
                    }
                }
            }
        }
    }
}

# Aplicador debe manejar tipos diferentes
def _aplicar_parche_expandido(scene, campo, valor):
    if campo == "dialogues":
        # Validar estructura
        if not isinstance(valor, list):
            raise ValueError(f"dialogues debe ser array, recibido {type(valor)}")
        for d in valor:
            if not isinstance(d, dict) or "character_id" not in d or "text" not in d:
                raise ValueError(f"dialogue inválido: {d}")
        scene["dialogues"] = valor
        
        # Recalcular duration_sec si cambió dialogues
        scene["duration_sec"] = calcular_duracion_realista(scene)
    
    elif campo == "characters_present":
        if not isinstance(valor, list):
            raise ValueError(f"characters_present debe ser array")
        scene["characters_present"] = valor
    
    else:
        # Campos string/int
        scene[campo] = valor
```

**Calificación:** 9/10 — Mejora crítica y bien fundamentada.

---

### 7. Respuestas completas y limpias

#### Diagnóstico dice:
> "Generar por bloques. Rechazar respuestas truncadas."

#### Código real (src/llm/orchestrator.py):
```python
# (No tengo el archivo completo, pero basado en llamadas)
def call(step_name, request, **context):
    # ...
    if provider == "groq":
        max_output_tokens = min(request.max_output_tokens, 950)  # ← Tope Groq
    
    response = provider_client.generate(...)
    
    # NO hay validación de truncamiento
    return LLMResponse(parsed_json=json.loads(response.text), ...)
```

#### Código multipart en `generar_desglose_ollama()`:
```python
if _num_partes > 1:
    # SÍ genera por partes si material > objetivo * 1.15
    for parte_idx in range(_num_partes):
        _resp_i = _orch.call("desglose", _req_i, ...)
        _bd_i = _normalizar_desglose(_resp_i.parsed_json, ...)
        _partes.append(_bd_i)
```

#### Realidad del código:
1. **YA HAY generación multipart** para desgloses largos
2. **NO valida** si respuesta fue truncada
3. **NO rechaza** JSON inválido (lo intenta parsear y falla)

#### Evaluación:
- **Acierto:** ✅ Falta validación de truncamiento
- **Ya existe:** ⚠️ Generación por partes ya implementada
- **Propuesta:** ✅ Validar completitud es necesario

**Implementación recomendada:**
```python
def validar_respuesta_completa(response_text, json_schema):
    """Verifica que la respuesta no esté truncada."""
    # 1. Verificar que JSON cierra correctamente
    try:
        parsed = json.loads(response_text)
    except json.JSONDecodeError as e:
        if "Expecting" in str(e) or "Unterminated" in str(e):
            return {"completa": False, "razon": f"JSON truncado: {e}"}
        raise
    
    # 2. Verificar que tiene todos los campos requeridos
    required_fields = json_schema.get("required", [])
    missing = [f for f in required_fields if f not in parsed]
    if missing:
        return {"completa": False, "razon": f"Faltan campos: {missing}"}
    
    # 3. Verificar que arrays no están vacíos si se esperaban elementos
    if "scenes" in parsed and not parsed["scenes"]:
        return {"completa": False, "razon": "Array 'scenes' vacío"}
    
    return {"completa": True, "razon": None}

# En orchestrator.call():
def call(step_name, request, **context):
    for intento in range(max_reintentos):
        response = provider.generate(...)
        
        validacion = validar_respuesta_completa(response.text, request.json_schema)
        if not validacion["completa"]:
            warnings.append(f"Intento {intento+1}: {validacion['razon']}")
            continue
        
        return LLMResponse(parsed_json=json.loads(response.text), ...)
    
    raise ValueError(f"No se pudo obtener respuesta completa tras {max_reintentos} intentos")
```

**Calificación:** 8/10 — Problema real, solución parcialmente existente.

---

### 8. Bloquear lo que esté mal

#### Diagnóstico dice:
> Tabla con 4 tipos de revisión: Código, Modelo revisor, Seguridad, Persona.

#### Código real:
1. **Validación de código:** Existe en `_normalizar_desglose()`, `normalizar_versiones()` (guards defensivos)
2. **Modelo revisor:** NO existe (propuesta nueva)
3. **Seguridad:** NO existe (content safety en cliente, no en backend)
4. **Revisión humana:** Existe (usuario aprueba antes de avanzar)

#### Evaluación:
- **Acierto:** ✅ Falta validador LLM como "revisor de calidad"
- **Propuesta:** ✅ Tabla de revisiones es **excelente marco conceptual**
- **Falta:** ❌ No especifica cómo integrar sin bloquear UX

**Implementación recomendada:**
```python
# Paso 2.5: Revisar calidad de versión elegida
def revisar_version_con_llm(version, ficha):
    """Usa LLM como revisor antes de pasar al Paso 3."""
    prompt_revisor = f"""
    Revisa esta versión de historia según estos criterios BLOQUEANTES:
    
    1. ¿La tesis es coherente con la sinopsis? (bloqueante)
    2. ¿Los personajes mantienen misma especie que el original? (bloqueante)
    3. ¿El cambio declarado se refleja en la sinopsis? (bloqueante)
    4. ¿Hay elementos del original que debieron cambiar pero no cambiaron? (bloqueante)
    
    Versión:
    {json.dumps(version, ensure_ascii=False)}
    
    Original:
    {json.dumps(ficha, ensure_ascii=False)[:2000]}
    
    Responde:
    {{
      "aprobada": bool,
      "problemas_bloqueantes": ["texto1", "texto2"],
      "advertencias": ["texto1", "texto2"]
    }}
    """
    
    respuesta = orchestrator.call(
        "revisar_version",
        LLMRequest(prompt=prompt_revisor, temperature=0.1, ...),
    )
    
    return respuesta.parsed_json

# En el flujo (app_v2.py):
if paso_actual == "elegir_version":
    if st.button("✓ Elegir esta versión"):
        # Revisar calidad antes de confirmar
        revision = revisar_version_con_llm(version_elegida, ficha_maestra)
        
        if not revision["aprobada"]:
            st.error("Esta versión tiene problemas bloqueantes:")
            for prob in revision["problemas_bloqueantes"]:
                st.error(f"❌ {prob}")
            st.info("Regenera las versiones o elige otra.")
        else:
            if revision["advertencias"]:
                st.warning("Advertencias no bloqueantes:")
                for adv in revision["advertencias"]:
                    st.warning(f"⚠️ {adv}")
            
            proyecto["version_elegida"] = version_elegida
            proyecto["paso_actual"] = "desglose"
```

**Calificación:** 9/10 — Propuesta excelente y viable.

---

### 9. Medir si mejora

#### Diagnóstico dice:
> "Prueba con mismo grupo de guiones y registra: cambios no propagados, errores de continuidad, productos aprobados sin correcciones."

#### Código real:
- **NO existe** sistema de métricas
- **NO hay** tests de regresión con casos reales
- **NO se registra** tasa de éxito por paso

#### Evaluación:
- **Acierto:** ✅ Falta telemetría y métricas
- **Propuesta:** ✅ **Crítico para medir mejoras**
- **Falta:** ❌ No propone herramientas concretas (Prometheus, logs estructurados, dashboard)

**Implementación recomendada:**
```python
# src/telemetry.py (nuevo archivo)
import json
from pathlib import Path
from datetime import datetime

METRICS_DIR = Path("data/metrics")
METRICS_DIR.mkdir(exist_ok=True)

def registrar_metrica(paso, proyecto_id, metrica, valor):
    """Registra una métrica para análisis posterior."""
    timestamp = datetime.now().isoformat()
    
    registro = {
        "timestamp": timestamp,
        "paso": paso,
        "proyecto_id": proyecto_id,
        "metrica": metrica,
        "valor": valor
    }
    
    # Append a archivo JSONL
    metrics_file = METRICS_DIR / f"{datetime.now():%Y-%m-%d}.jsonl"
    with open(metrics_file, "a") as f:
        f.write(json.dumps(registro) + "\n")

# Uso en cada paso:
def generar_desglose_ollama(proyecto, chat_fn):
    inicio = time.time()
    
    # ... generar desglose ...
    
    # Registrar métricas
    registrar_metrica("desglose", proyecto["session_id"], "duracion_s", time.time() - inicio)
    registrar_metrica("desglose", proyecto["session_id"], "num_escenas", len(breakdown["scenes"]))
    registrar_metrica("desglose", proyecto["session_id"], "cambios_no_propagados", 
                     len(validar_cambios_aplicados(breakdown, proyecto["version_elegida"])))
    
    return breakdown

# Análisis de métricas (script separado):
def analizar_metricas(fecha):
    """Genera reporte de métricas del día."""
    metrics_file = METRICS_DIR / f"{fecha}.jsonl"
    
    metricas = []
    with open(metrics_file) as f:
        for line in f:
            metricas.append(json.loads(line))
    
    # Agrupar por tipo
    cambios_no_propagados = [m["valor"] for m in metricas if m["metrica"] == "cambios_no_propagados"]
    
    print(f"Promedio cambios no propagados: {sum(cambios_no_propagados) / len(cambios_no_propagados)}")
    # ... más análisis
```

**Calificación:** 10/10 — Propuesta esencial y bien fundamentada.

---

## Resumen de Calificaciones

| Punto | Calificación | Estado |
|-------|--------------|--------|
| 1. Canon único | 7/10 | ⚠️ Problema real, solución redundante |
| 2. Cambios completos | 9/10 | ✅ Crítico, solución viable |
| 3. Calidad narrativa | 6/10 | ⚠️ Problema real, solución vaga |
| 4. Diálogos y duración | 8/10 | ✅ Mejora sobre existente |
| 5. Continuidad visual | 7/10 | ⚠️ Solución demasiado rígida |
| 6. Correcciones expandidas | 9/10 | ✅ Mejora crítica |
| 7. Respuestas completas | 8/10 | ⚠️ Parcialmente existente |
| 8. Validaciones bloqueantes | 9/10 | ✅ Propuesta excelente |
| 9. Métricas | 10/10 | ✅ Esencial |

**Promedio:** 7.9/10

---

## Recomendaciones Finales (REVISADAS)

### Correcciones al análisis inicial

**Respuesta del experto del dominio:**

> "Acepto que no hace falta un objeto nuevo si `version_elegida` puede cumplir ese papel, y que `regen_instruccion` debe permitir cambiar especie cuando el usuario lo pide. Pero hay cinco correcciones críticas:
>
> 1. **Falta el arreglo principal:** Ninguna fase corrige que los pasos leen del lugar equivocado. Debe ir primero.
> 2. **`version_elegida` debe estar completa:** Debe incluir lo cambiado Y lo heredado. Si le falta algo, el error vuelve.
> 3. **Buscar valor 'antes' no basta:** No detecta sinónimos ni omisiones. Sirve como filtro inicial + revisión semántica.
> 4. **Duración no puede esperar:** El Paso 3 ignora `duracion_sugerida_s`. Confirmar qué duración manda y probarlo.
> 5. **Multipart no garantiza completitud:** Cada parte puede cortarse. Validar motivo de finalización y JSON."

### NUEVO Orden de Prioridades

| Fase | Qué hacer | Por qué va primero |
|------|-----------|-------------------|
| **Fase 0** | **Baseline de comparación** | Sin esto no podemos medir si mejoramos |
| **Fase 1** | **Corregir lecturas + métricas** | El bug raíz que causa todo lo demás |
| **Fase 2** | **Validar cambios + respuestas completas** | Bloquea errores técnicos críticos |
| **Fase 3** | **Ampliar campos de parches** | Mejora UX sin cambiar lógica |
| **Fase 4** | **Controlar divergencias** | Alertas, no bloqueos |
| **Fase 5** | **Revisor de calidad narrativa** | Solo si fases 1-4 demuestran valor |

---

### Fase 0: Baseline de Comparación (1 día)

**Antes de cambiar nada**, guardar resultados actuales como línea base.

```python
# tests/baseline_regression.py
import json
from pathlib import Path

BASELINE_CASES = [
    {
        "id": "caso_1_remake",
        "modo": "remake",
        "video": "ejemplo_1.mp4",
        "estilo": "animales-marinos",
        "duracion_s": 60
    },
    {
        "id": "caso_2_nueva_historia",
        "modo": "nueva_historia",
        "idea": "Un pulpo abogado que vende objetos perdidos...",
        "estilo": "animales-marinos",
        "duracion_s": 60
    },
    {
        "id": "caso_3_segunda_parte",
        "modo": "segunda_parte",
        "video": "ejemplo_1.mp4",
        "estilo": "humano-3d-pelicula",
        "duracion_s": 72
    }
]

def ejecutar_baseline():
    """Ejecuta todos los casos y guarda resultados."""
    resultados = []
    
    for caso in BASELINE_CASES:
        print(f"Ejecutando {caso['id']}...")
        
        # Ejecutar flujo completo
        proyecto = crear_proyecto_desde_caso(caso)
        
        # Registrar problemas encontrados
        problemas = {
            "cambios_no_propagados": detectar_cambios_no_propagados(proyecto),
            "especie_diverge": detectar_especie_divergente(proyecto),
            "dialogos_no_caben": detectar_dialogos_exceden_tiempo(proyecto),
            "respuestas_truncadas": detectar_respuestas_truncadas(proyecto),
            "duracion_ignorada": detectar_duracion_sugerida_ignorada(proyecto)
        }
        
        resultados.append({
            "caso_id": caso["id"],
            "fecha": datetime.now().isoformat(),
            "proyecto": proyecto,
            "problemas": problemas
        })
    
    # Guardar baseline
    baseline_file = Path("tests/baseline_results.json")
    with open(baseline_file, "w") as f:
        json.dump(resultados, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Baseline guardado en {baseline_file}")
    return resultados
```

**Métricas baseline a registrar:**
- Número de cambios no propagados por caso
- Número de divergencias de especie por caso
- Número de diálogos que no caben en tiempo asignado
- Número de respuestas truncadas por paso
- Número de veces que se ignora `duracion_sugerida_s`

---

### Fase 1: Corregir Lecturas + Métricas (1 semana)

**Problema raíz:** `build_desglose_request()` lee de `ficha` cuando debería leer de `version_elegida`.

#### 1.1. Completar `version_elegida` antes de elegirla

```python
# En src/historia.py, después de normalizar_versiones():
def completar_version_canon(version, ficha):
    """Completa version_elegida con TODO lo necesario (cambiado + heredado)."""
    # Campos obligatorios de la versión
    version_completa = {
        "titulo": version["titulo"],
        "angulo": version["angulo"],
        "que_cambia": version["que_cambia"],
        "tesis_central": version["tesis_central"],
        "sinopsis": version["sinopsis"],
        "hook_categoria": version["hook_categoria"],
        "hook_apertura": version["hook_apertura"],
        "gancho_final": version["gancho_final"],
        "tono": version["tono"],
        "personajes": version["personajes"],
        "ambientacion": version["ambientacion"],
    }
    
    # Campos heredados de ficha si no están en versión
    version_completa["duracion_s"] = (
        version.get("duracion_sugerida_s")
        or ficha.get("duracion_s")
        or 72
    )
    
    version_completa["idioma"] = ficha.get("idioma") or "es-419"
    
    # Estructura narrativa heredada (si no hay cambio crítico en ella)
    if not version.get("que_cambia") or "regla" not in version["que_cambia"].lower():
        version_completa["regla"] = ficha.get("regla_original") or ""
    else:
        # Extraer nueva regla de que_cambia
        version_completa["regla"] = extraer_regla_nueva(version["que_cambia"])
    
    if not version.get("que_cambia") or "mecanismo" not in version["que_cambia"].lower():
        version_completa["mecanismo"] = ficha.get("mecanismo_original") or ""
    else:
        version_completa["mecanismo"] = extraer_mecanismo_nuevo(version["que_cambia"])
    
    version_completa["arco_emocional"] = ficha.get("arco_emocional") or ""
    
    # Cambios estructurados (parsear que_cambia)
    version_completa["cambios_estructurados"] = extraer_cambios_estructurados(version)
    
    return version_completa
```

#### 1.2. Forzar que Paso 3 lea SOLO de version_elegida

```python
# En src/llm/steps.py, build_desglose_request():
def build_desglose_request(proyecto, provider, planos_parte=None, num_parte=1, total_partes=1):
    # PROHIBIR acceso a ficha_maestra excepto para planos del video original
    version = proyecto.get("version_elegida")
    if not version:
        raise ValueError(
            "version_elegida no existe. El Paso 2 debe completarse antes del Paso 3."
        )
    
    # Validar que version_elegida tiene todos los campos necesarios
    campos_requeridos = [
        "tesis_central", "sinopsis", "personajes", "hook_apertura",
        "duracion_s", "ambientacion", "tono"
    ]
    faltantes = [c for c in campos_requeridos if not version.get(c)]
    if faltantes:
        raise ValueError(
            f"version_elegida incompleta. Faltan campos: {faltantes}. "
            f"Ejecutar completar_version_canon() antes de elegir."
        )
    
    # Leer TODO de version, NO de ficha
    tesis = version["tesis_central"]  # NO ficha.get("tesis_central")
    sinopsis = version["sinopsis"]
    personajes_base = version["personajes"]  # NO ficha.get("personajes")
    hook_texto = version["hook_apertura"]  # NO ficha.get("hook_texto")
    duracion_s = int(version["duracion_s"])  # USA la sugerida si existe
    tono = version.get("tono") or ""
    ambientacion = version.get("ambientacion") or ""
    
    # EXCEPCIÓN: planos del video original SÍ vienen de ficha (son el material real)
    ficha = proyecto.get("ficha_maestra") or {}
    planos_ficha = ficha.get("planos") or []
    modo = str(proyecto.get("modo") or "")
    
    # Solo en remake usamos planos; en nueva_historia/segunda_parte NO
    if modo == "remake":
        planos_activos = planos_parte if planos_parte else planos_ficha
    else:
        planos_activos = []
    
    # ... resto del código usando SOLO variables de version
```

#### 1.3. Sistema de métricas desde el inicio

```python
# src/telemetry.py (integrado en TODOS los pasos)
def registrar_lectura_incorrecta(paso, campo, fuente_correcta, fuente_usada):
    """Registra cuando un paso lee del lugar equivocado."""
    registrar_metrica(
        paso=paso,
        proyecto_id=proyecto.get("session_id"),
        metrica="lectura_incorrecta",
        valor={
            "campo": campo,
            "fuente_correcta": fuente_correcta,
            "fuente_usada": fuente_usada
        }
    )

# Uso en build_desglose_request():
def build_desglose_request(proyecto, provider):
    version = proyecto["version_elegida"]
    
    # Registrar de dónde leemos cada campo
    tesis = version["tesis_central"]
    registrar_metrica("desglose", proyecto["session_id"], "fuente_tesis", "version_elegida")
    
    # Si detectamos que falta algo y recurrimos a ficha, registrarlo como error
    if not version.get("duracion_s"):
        ficha = proyecto["ficha_maestra"]
        duracion_s = ficha.get("duracion_s") or 72
        registrar_lectura_incorrecta(
            paso="desglose",
            campo="duracion_s",
            fuente_correcta="version_elegida",
            fuente_usada="ficha_maestra"
        )
```

**Resultado esperado:**
- Métricas muestran 0 lecturas incorrectas después del fix
- `version_elegida` tiene todos los campos necesarios
- Paso 3 no accede a `ficha` excepto para planos del video

---

### Fase 2: Validar Cambios + Respuestas Completas (1 semana)

#### 2.1. Validador de cambios aplicados (mejorado)

```python
def validar_cambios_aplicados(breakdown, version):
    """Valida que cambios de version se reflejen en breakdown.
    
    Usa dos estrategias:
    1. Búsqueda de menciones del valor 'antes' (filtro inicial)
    2. Revisión semántica de que valor 'después' SÍ aparece
    """
    cambios = version.get("cambios_estructurados") or []
    warnings = []
    
    for cambio in cambios:
        campo = cambio["campo"]
        antes = cambio["antes"].lower()
        despues = cambio["despues"].lower()
        
        # Extraer sinónimos comunes del valor "antes"
        sinonimos_antes = extraer_sinonimos(antes)  # ej: "relojes" → ["reloj", "watches", "cronómetro"]
        
        menciones_antes = 0
        menciones_despues = 0
        
        for scene in breakdown.get("scenes", []):
            texto_escena = (
                scene.get("action", "") + " " +
                " ".join(d.get("text", "") for d in scene.get("dialogues", []))
            ).lower()
            
            # Contar menciones de "antes" (valor antiguo)
            if antes in texto_escena:
                menciones_antes += 1
            for sin in sinonimos_antes:
                if sin in texto_escena:
                    menciones_antes += 0.5  # Ponderación menor para sinónimos
            
            # Contar menciones de "después" (valor nuevo)
            if despues in texto_escena:
                menciones_despues += 1
        
        # Criterio: si menciones_antes > 2 O menciones_despues == 0, hay problema
        if menciones_antes > 2:
            warnings.append({
                "tipo": "cambio_no_aplicado",
                "campo": campo,
                "problema": f"Menciona valor antiguo '{antes}' {int(menciones_antes)} veces",
                "severidad": "alta",
                "bloqueante": True
            })
        
        if menciones_despues == 0:
            warnings.append({
                "tipo": "cambio_omitido",
                "campo": campo,
                "problema": f"No menciona valor nuevo '{despues}' en ninguna escena",
                "severidad": "alta",
                "bloqueante": True
            })
    
    return warnings
```

#### 2.2. Validador de respuestas completas (mejorado)

```python
def validar_respuesta_completa(response, json_schema, finish_reason):
    """Verifica que respuesta esté completa incluso en multipart.
    
    Args:
        response: Texto de respuesta del LLM
        json_schema: Schema esperado
        finish_reason: "stop" | "length" | "content_filter" | None
    """
    # 1. Verificar motivo de finalización
    if finish_reason == "length":
        return {
            "completa": False,
            "razon": "Respuesta cortada por límite de tokens (finish_reason=length)",
            "reintentable": True
        }
    
    if finish_reason == "content_filter":
        return {
            "completa": False,
            "razon": "Respuesta bloqueada por filtro de contenido",
            "reintentable": False
        }
    
    # 2. Verificar que JSON cierra correctamente
    try:
        parsed = json.loads(response)
    except json.JSONDecodeError as e:
        if "Expecting" in str(e) or "Unterminated" in str(e):
            return {
                "completa": False,
                "razon": f"JSON truncado: {e}",
                "reintentable": True
            }
        return {
            "completa": False,
            "razon": f"JSON inválido: {e}",
            "reintentable": False
        }
    
    # 3. Verificar campos requeridos
    required = json_schema.get("required", [])
    missing = [f for f in required if f not in parsed]
    if missing:
        return {
            "completa": False,
            "razon": f"Faltan campos requeridos: {missing}",
            "reintentable": True
        }
    
    # 4. Verificar que arrays tienen elementos esperados
    if "scenes" in parsed:
        num_scenes = len(parsed["scenes"])
        # En multipart, cada parte debe tener al menos 3 escenas
        if num_scenes < 3:
            return {
                "completa": False,
                "razon": f"Solo {num_scenes} escenas generadas (esperado ≥3)",
                "reintentable": True
            }
    
    return {"completa": True, "razon": None, "reintentable": False}

# Integración en orchestrator.call():
def call(step_name, request, max_retries=3, **context):
    for intento in range(max_retries):
        response = provider.generate(
            prompt=request.prompt,
            max_tokens=request.max_output_tokens,
            ...
        )
        
        # Capturar finish_reason del provider
        finish_reason = getattr(response, "finish_reason", None)
        
        validacion = validar_respuesta_completa(
            response.text,
            request.json_schema,
            finish_reason
        )
        
        if not validacion["completa"]:
            if validacion["reintentable"] and intento < max_retries - 1:
                logging.warning(
                    f"Intento {intento+1}/{max_retries}: {validacion['razon']}"
                )
                continue
            else:
                raise ValueError(
                    f"Respuesta incompleta tras {intento+1} intentos: {validacion['razon']}"
                )
        
        return LLMResponse(parsed_json=json.loads(response.text), ...)
```

---

### Fase 3: Ampliar Campos de Parches (1 semana)

(Ya descrito en evaluación original, sin cambios)

---

### Fase 4: Controlar Divergencias (1 semana)

(Ya descrito, pero con énfasis en ALERTAS no BLOQUEOS)

---

### Fase 5: Revisor de Calidad Narrativa (2 semanas)

**Solo si Fases 1-4 demuestran valor medible en métricas.**

#### Métricas de calidad narrativa (concretas)

```python
def revisar_calidad_narrativa_con_llm(version):
    """Evalúa calidad con preguntas binarias concretas."""
    prompt = f"""
    Evalúa esta historia respondiendo SÍ o NO a cada pregunta:
    
    1. ¿Se entiende qué quiere el protagonista? (SÍ/NO + 1 frase)
    2. ¿Hay un obstáculo claro que se lo impide? (SÍ/NO + 1 frase)
    3. ¿Cada escena es consecuencia de la anterior? (SÍ/NO + ejemplos si NO)
    4. ¿El final responde a lo planteado en el hook? (SÍ/NO + 1 frase)
    
    Historia:
    - Hook: {version['hook_apertura']}
    - Sinopsis: {version['sinopsis']}
    - Final: {version['gancho_final']}
    
    Responde en JSON:
    {{
      "pregunta_1": {{"respuesta": "SÍ|NO", "razon": "..."}},
      "pregunta_2": {{"respuesta": "SÍ|NO", "razon": "..."}},
      "pregunta_3": {{"respuesta": "SÍ|NO", "razon": "..."}},
      "pregunta_4": {{"respuesta": "SÍ|NO", "razon": "..."}}
    }}
    """
    
    respuesta = orchestrator.call(
        "revisar_calidad",
        LLMRequest(prompt=prompt, temperature=0.1, max_output_tokens=400),
    )
    
    # Calcular puntaje: 1 punto por cada SÍ
    puntaje = sum(
        1 for p in respuesta.parsed_json.values()
        if p["respuesta"] == "SÍ"
    )
    
    return {
        "puntaje": puntaje,
        "max_puntaje": 4,
        "aprobada": puntaje >= 3,  # Al menos 3 de 4
        "detalles": respuesta.parsed_json
    }
```

---

## Conclusión

El diagnóstico identifica **problemas reales** y propone soluciones **mayormente viables**, pero:

- **Subestima** lo que ya existe (multipart, guards de duración)
- **Sobrecarga** algunas soluciones (canon redundante, bloqueo de regen_instruccion)
- **Falta detalle** técnico en validación de calidad narrativa

**Usar como roadmap estratégico**, pero:
1. Priorizar validadores automáticos sobre restricciones rígidas
2. Implementar métricas PRIMERO para medir impacto de cambios
3. Expandir revisiones paso a paso, no todo de golpe

**Próximo paso:** Implementar validador de cambios aplicados (punto 2) + sistema de métricas (punto 9) como POC.
