# Análisis del Flujo de Generación y Validación

**Documento técnico:** Instrucciones LLM y contratos de validación en ProyectoTikTok

---

## 1. Paso 2: Generar 3 Versiones de la Historia

### Ubicación del código
- **Prompt builder:** `src/llm/steps.py` → `build_historia_request()`
- **Schema:** `SCHEMA_3_VERSIONES` (mismo archivo)
- **Normalizador:** `src/historia.py` → `normalizar_versiones()`

### Instrucciones clave enviadas al LLM

#### Sistema (reglas generales)
```python
"Eres un showrunner experto en guiones virales para TikTok en español."

# TAREA (varía según modo)
# - nueva_historia: "propones 3 versiones de una misma historia"
# - segunda_parte: "propones 3 versiones de lo que pasa a continuación"
# - remake: "propones 3 versiones de una misma historia" (desde video original)

# ÁNGULOS OBLIGATORIOS (cómo se diferencian las 3 versiones)
"- version_1 = Base fiel: conserva 100% mecanismo, regla, tono y eventos"
"- version_2 = Giro del mecanismo: reemplaza mecanismo por OTRO OBJETO CONCRETO"
"- version_3 = Cambio de regla: invierte o cambia la regla central"

# ESTILO VISUAL (instrucción de casting)
estilo_data.casting_rule  # Ej: "todos los personajes son animales marinos"
estilo_data.negative_rules  # Ej: "No uses términos de otros estilos: gemas, plástico"

# REGLAS DE CALIDAD
"- FORMATO VERTICAL 9:16: situaciones cercanas, 2-3 personajes en cuadro"
"- CONTRASTE VILLANO: objetivo opuesto, táctica concreta, falla de ego"
"- APEGO AL BRIEF: conserva mecanismo/objeto clave si está en idea_original"
"- COHERENCIA CAUSAL: hook_apertura → sinopsis → gancho_final usan MISMOS objetos"
"- TONO NARRATIVO: comedia_negra | thriller_psicologico | drama_tenso | satira"
"- Sinopsis: MÍNIMO 70 palabras, MÁXIMO 90 (3 momentos: planteamiento/giro/remate)"
```

#### Usuario (contexto específico)
```python
# Si modo == "segunda_parte"
"ESTADO FINAL DEL VIDEO ANTERIOR (NO lo repitas):"
  "Últimos eventos: [últimos 5 planos]"
  "Remate narrativo: {estructura_narrativa.remate}"
  "Cliffhanger: {resolver_cliffhanger(ficha)}"  # Nunca hook_texto

# Si modo == "nueva_historia" con brief extenso
"IDEA ORIGINAL COMPLETA DEL CREADOR (respeta TODAS sus reglas fijas):"
  {idea_original[:4500]}

"Tesis central (copia exacta en las 3 versiones): {tesis}"
"Arco emocional: {arco}"
"Mecanismo original: {mecanismo}"
"Regla original: {regla}"
"Personajes (mismos id en las 3 versiones):"
  "- P1: Juan (protagonista, 25 años) — descripcion..."
```

### Validaciones post-generación

**En `normalizar_versiones()` (`src/historia.py`):**

1. **Campos obligatorios presentes:**
   - `titulo`, `angulo`, `que_cambia`, `tesis_central`
   - `personajes[]` con `id`, `nombre`, `rol`, `especie`
   - `sinopsis`, `hook_apertura`, `gancho_final`

2. **Especie coherente entre versiones:**
   ```python
   # Extrae especie de version_1 para cada personaje_id
   _especies_base[persona_id] = version_1["personajes"][i]["especie"]
   
   # Valida que version_2 y version_3 usen MISMA especie
   if v2_personaje["especie"] != _especies_base[pid]:
       warnings.append(f"V{idx} cambió especie de {pid}")
   ```

3. **Duración flexible:**
   - Si LLM devuelve `duracion_sugerida_s` ≠ objetivo del usuario
   - Debe incluir `duracion_motivo` (máx 15 palabras)
   - Se valida que esté en rango `[objetivo-10, objetivo+15]`

4. **Fallbacks defensivos:**
   - Si falta `especie`, infiere desde `tipo_personaje` o `descripcion_visual`
   - Si falta `tesis_central`, copia desde `ficha.tesis_central`
   - Si falta `personajes`, copia desde `ficha.personajes`

---

## 2. Paso 3: Desglose (Escenas y Diálogos)

### Ubicación del código
- **Prompt builder:** `src/llm/steps.py` → `build_desglose_request()`
- **Schema:** `SCHEMA_DESGLOSE` (en `src/pasos_llm.py`)
- **Normalizador:** `src/pasos_llm.py` → `_normalizar_desglose()`
- **Generador:** `src/pasos_llm.py` → `generar_desglose_ollama()`

### Instrucciones clave enviadas al LLM

#### Sistema (reglas de desglose)
```python
"Eres un showrunner experto. Genera el desglose escena por escena."

# FORMATO FIJO
"Vertical 9:16 (1080×1920 px). Personajes próximos en zona segura vertical."

# ESTILO VISUAL
estilo_data.style_prompt
estilo_data.negative_rules

# ⚠️ CAMBIO CRÍTICO (si version.que_cambia no está vacío)
"⚠️ CAMBIO CRÍTICO EN ESTA VERSIÓN: {que_cambia}"
"Este cambio debe verse en CADA escena: acciones, diálogos, descripciones."
"NO uses el mecanismo/regla original que fue reemplazado."

# TONO NARRATIVO (si version.tono existe)
"TONO NARRATIVO OBLIGATORIO: {tono}"
"Modula ritmo, expresiones, gags o tensión — no lo suavices."

# DURACIÓN
"Duración total objetivo: {duracion_s}s"
"Número de escenas: {num_escenas}"  # Calculado por escenas_esperadas()
"DURACIÓN ESTRICTA: cada duration_sec entre 6-8s (ideal 6-7s)"
"SUMA debe estar entre {duracion_s} y {duracion_s+10}s"

# PERSONAJES
"Usa EXACTAMENTE los IDs y nombres dados. NO inventes edades ni cambies tipo."

# HOOK
"Usa el texto y categoría dados; no cambies la categoría."

# PLANOS/ESCENAS (varía por modo)
# - nueva_historia: "crea escenas desde cero a partir de la sinopsis"
# - segunda_parte: "crea escenas JUSTO DESPUÉS del cliffhanger (no repitas)"
# - remake: "agrupa planos en escenas respetando orden, personajes, encuadre"
```

#### Usuario (contexto específico)
```python
"Tesis central: {tesis}"
"⚠️ CAMBIO CRÍTICO: {que_cambia}"  # Si existe
"Sinopsis de la versión elegida: {sinopsis}"

"Personajes (usa exactamente estos IDs, nombres y tipo visual):"
  "- P1: Juan (protagonista) — tipo: humano 3D — desc: hombre joven..."

"Hook de apertura (categoría={hook_categoria}): {hook_texto}"

# Si modo == "remake":
"Planos del video original:"
  "- Plano 1 (00:00-00:03) [P1,P2] plano medio: Juan entra..."
"Diálogos originales (copia textos exactos):"
  "- [00:00-00:03] Juan: Hola, ¿qué tal?"

# Si modo == "segunda_parte":
"ESTO YA PASÓ (no repitas):"
  "- Últimos planos del video anterior"
  "Cliffhanger de inicio: {resolver_cliffhanger(ficha)}"
"Las nuevas escenas empiezan JUSTO DESPUÉS."

# Si multipart (num_partes > 1):
"CONTINUIDAD: esta es la parte {num_parte} de {total_partes}"
"ÚLTIMAS ESCENAS DE LA PARTE {num_parte-1}:"
  "Escena X: {action[:100]}"
"Comienza con escena de reanudación breve."
```

### Validaciones post-generación

**En `_normalizar_desglose()` (`src/pasos_llm.py`):**

1. **Validación de personajes:**
   ```python
   # Si LLM no devolvió characters, rescata de version_elegida o ficha
   if not characters:
       characters = version_elegida.get("personajes") or []
   
   # Valida rol contra ROLES_VALIDOS
   if rol not in ("protagonista", "antagonista", "secundario", "narrador"):
       rol = "protagonista" if idx == 1 else "secundario"
   ```

2. **Validación de hooks:**
   ```python
   # Si LLM no devolvió hooks, genera 3 fallback
   if not hooks:
       hooks = [
           {"id": "H1", "categoria": "reproche/aviso",
            "texto_preview": version.gancho_final or "¿Qué está pasando?"},
           # ... H2, H3 con texto genérico
       ]
   
   # Valida que selected_hook_id esté en la lista
   if selected_hook_id not in [h["id"] for h in hooks]:
       selected_hook_id = hooks[0]["id"]
   ```

3. **Validación de escenas:**
   ```python
   # Cada escena necesita duration_sec, characters_present, dialogues
   for sc in scenes:
       dur = max(4, min(15, int(sc.get("duration_sec") or 8)))
       presentes = sc.get("characters_present") or [char_default_id]
       dialogues = [d for d in sc.get("dialogues") or [] if d.get("text")]
   
   # Si falta dialogues en Escena 1, copia del hook elegido
   if not scenes[0]["dialogues"]:
       scenes[0]["dialogues"] = copy.deepcopy(hook_sel["dialogues"])
   ```

4. **Guard de duración bidireccional:**
   ```python
   # Si total_sec se aleja >15% del objetivo, re-escala
   if not (objetivo * 0.85 <= total_sec <= objetivo * 1.15):
       factor = objetivo / total_sec
       for s in scenes:
           s["duration_sec"] = max(4, int(round(s["duration_sec"] * factor)))
   
   # Tope duro: ninguna escena >8s
   for s in scenes:
       if s["duration_sec"] > 8:
           s["duration_sec"] = 8
           s["_recortada"] = True  # Señal para revisor
   ```

5. **Aviso multipart:**
   ```python
   # Si material supera objetivo en >15%, sugiere dividir
   if total_sec_original > objetivo * 1.15:
       partes_sugeridas = _calcular_partes(total_sec_original, objetivo)
       aviso_multipart = f"Se recomienda {partes_sugeridas} partes"
   ```

---

## 3. Paso 3b: Revisar Desglose (Parches)

### Ubicación del código
- **Prompt builder:** `src/llm/steps.py` → `build_revisar_desglose_request()`
- **Schema:** `SCHEMA_REVISAR_PATCHES`
- **Aplicador:** `src/app_v2.py` → `_aplicar_parches()`

### Instrucciones clave enviadas al LLM

#### Sistema (reglas de revisión)
```python
"Eres un script supervisor que aplica correcciones puntuales."

"RESPONDE ÚNICAMENTE con JSON de parches:"
'{"cambios": [{"scene_id": "<id>", "campo": "<nombre>", "valor": "<texto>"}]}'

"CAMPOS PERMITIDOS: titulo, action, escenario, duration_sec"

"REGLA CRÍTICA: incluye parche SOLO para lo pedido."
"Lo que no se pide NO se toca."
"'scene_id' debe ser id exacto de una escena del desglose."
"'valor' siempre texto; para duration_sec usa dígitos."
```

#### Usuario (contexto de revisión)
```python
"Estilo visual: {estilo.nombre} ({estilo.style_prompt})"
"Desglose actual en JSON: {json.dumps(breakdown_actual)}"
"Índice de escenas (scene_id -> titulo):"
  "- scene_id=1: titulo='Apertura'"
  "- scene_id=2: titulo='Confrontación'"

"Correcciones solicitadas:"
  {correcciones.strip()}  # Texto libre del usuario

"Devuelve solo el objeto de parches."
```

### Validaciones post-generación

**En `_aplicar_parches()` (`src/app_v2.py`):**

```python
# Valida que parsed_json tenga estructura correcta
if not isinstance(resp.parsed_json, dict) or "cambios" not in resp.parsed_json:
    raise ValueError("LLM no devolvió objeto de parches válido")

# Aplica cada parche si scene_id y campo existen
for parche in resp.parsed_json["cambios"]:
    scene_id = parche["scene_id"]
    campo = parche["campo"]
    valor = parche["valor"]
    
    # Busca escena por id
    escena = next((s for s in scenes if str(s["id"]) == scene_id), None)
    if not escena:
        warnings.append(f"scene_id {scene_id} no existe")
        continue
    
    # Valida que campo esté en CAMPOS_REVISABLES
    if campo not in CAMPOS_REVISABLES:
        warnings.append(f"Campo {campo} no revisable")
        continue
    
    # Aplica cambio
    escena[campo] = int(valor) if campo == "duration_sec" else valor
```

---

## 4. Paso 4: Personajes (Fichas Visuales)

### Ubicación del código
- **Prompt builder:** `src/llm/steps.py` → `build_personajes_request()`
- **Schema:** `SCHEMA_PERSONAJES` (en `src/pasos_llm.py`)
- **Normalizador:** `src/pasos_llm.py` → (ninguno explícito, valida en `generar_personajes_ollama`)

### Instrucciones clave enviadas al LLM

#### Sistema (reglas de diseño)
```python
"Eres Director de Arte y Character Designer para videos con IA."
"FORMATO FIJO VERTICAL 9:16: siluetas y rasgos legibles en plano medio móvil."

"Reglas visuales del estilo: {estilo.style_prompt}"
"Tono narrativo: {tono}"  # Modula expresión base, mirada, vibra
"Paleta sugerida: {paleta}"
"Iluminación: {iluminacion}"

# CASTING RULE (coherencia familiar)
"REGLAS DE COHERENCIA FAMILIAR (estrictas):"
"- Si dos personajes son familia, MISMA especie/tipo"
"- Comparten rasgos heredados: color base, tipo de cabeza/material"
"- Solo cambian edad, complexión, ropa"

"- Regla de casting: {estilo_data.casting_rule}"

# ESPECIE Y CONTINUIDAD
"Respeta EXACTAMENTE especie/tipo asignada a cada ID."
"PROHIBIDO intercambiar especies entre personajes."

# DISEÑO POR ROL (obligatorio)
"- ANTAGONISTA/VILLANO: silueta imponente, paleta contraste oscuro,"
"  mirada calculada/sonrisa ladina, postura invasiva,"
"  1 accesorio simbólico ligado a su trampa"
"- PROTAGONISTA: silueta abierta, ojos grandes vulnerables,"
"  detalle de vestuario conectado con conflicto"
"- SECUNDARIO: contraste de estatura/color/textura vs P1 y P2"

# EXPRESIVIDAD
"Cada personaje: expresión concreta (sonrisa ladina, ceño aburrido),"
"cejas gruesas, ojos expresivos. PROHIBIDO poses neutras."
```

#### Usuario (contexto de personajes)
```python
"Historia (tesis): {tesis}"
"Sinopsis: {sinopsis}"
"Ambientación: {ambientacion}"

"Personajes a fichar (usa exactamente estos IDs):"
  "- P1: Juan (protagonista) — tipo visual... | especie=humano | arquetipo=héroe"
  "- P2: María (antagonista) — tipo... | especie=animal | motivación=dominar"

"Escenas donde aparecen:"
  "- Escena 1 (Apertura): Juan entra al bar..."
  "- Escena 2 (Confrontación): María revela su plan..."

"Genera ficha completa con:"
"- paleta_colores específica"
"- expresiones detalladas"
"- ancla_consistencia (45-70 palabras: materiales, colores, silueta, rasgo)"
"- prompt_visual_final para generador 9:16"
```

### Validaciones post-generación

**En `generar_personajes_ollama()` (`src/pasos_llm.py`):**

```python
# Valida que parsed_json tenga estructura correcta
if not isinstance(resp.parsed_json, dict):
    raise ValueError("LLM no devolvió ficha de personajes válida")

personajes = resp.parsed_json.get("personajes") or []
if not personajes:
    raise ValueError("LLM no devolvió lista de personajes")

# Cada personaje debe tener campos obligatorios
for p in personajes:
    if not p.get("id") or not p.get("prompt_visual_final"):
        warnings.append(f"Personaje {p.get('id')} sin prompt visual")
    
    # ancla_consistencia debe tener 45-70 palabras
    ancla = str(p.get("ancla_consistencia") or "")
    num_palabras = len(ancla.split())
    if num_palabras < 45 or num_palabras > 70:
        warnings.append(f"{p['id']}: ancla tiene {num_palabras} palabras (ideal 45-70)")
```

---

## 5. Validación de Concordancia Entre Pasos

### Version ↔ Desglose

**Validaciones automáticas:**

1. **Personajes coinciden:**
   ```python
   # En _normalizar_desglose()
   personajes_version = version.get("personajes") or []
   personajes_desglose = breakdown.get("characters") or []
   
   # Si desglose no tiene characters, rescata de version
   if not personajes_desglose:
       personajes_desglose = personajes_version
   ```

2. **Especie coherente:**
   ```python
   # En normalizar_versiones() ya validó que las 3 versiones usan misma especie
   # En desglose, si LLM cambió especie, el guard infiere desde version:
   especie = ch.get("especie") or version_personajes[idx].get("especie")
   ```

3. **Cambio crítico aplicado:**
   ```python
   # En build_desglose_request(), si version.que_cambia existe:
   "⚠️ CAMBIO CRÍTICO: {que_cambia}"
   "Este cambio debe verse en CADA escena."
   "NO uses mecanismo/regla original que fue reemplazado."
   
   # Validación manual: usuario revisa que escenas reflejen el cambio
   # No hay validador automático (requeriría NLP semántico)
   ```

### Desglose ↔ Personajes

**Validaciones automáticas:**

1. **IDs coinciden:**
   ```python
   # build_personajes_request() usa breakdown.characters como base
   personajes_base = breakdown.get("characters") or version.get("personajes")
   
   # Prompt dice: "usa exactamente estos IDs"
   # Si LLM devuelve IDs diferentes, el sistema NO matchea imágenes
   ```

2. **Especie coherente:**
   ```python
   # Prompt incluye especie de cada personaje
   "- P1: Juan (protagonista) — especie=humano — tipo visual..."
   
   # Instrucción: "Respeta EXACTAMENTE especie asignada a cada ID"
   # "PROHIBIDO intercambiar especies"
   ```

### Personajes ↔ Escenarios

**Validaciones automáticas:**

1. **Escenarios derivan de breakdown:**
   ```python
   # build_escenarios_request() usa scenes del desglose
   escenas_txt = "\n".join(
       f"- Escena {s['id']}: {s['escenario']} — {s['action']}"
       for s in breakdown.get("scenes")
   )
   
   # Prompt: "Enriquece estos escenarios sin cambiar la ubicación"
   ```

2. **Paleta y tono coherentes:**
   ```python
   # Ambos usan estilo_data.paleta_sugerida
   # Ambos usan version.tono
   # Prompt de escenarios: "mantén coherencia con fichas de personajes"
   ```

---

## 6. Problemas Detectados y Recomendaciones

### Problemas Actuales

1. **No hay validación semántica de `que_cambia`:**
   - El LLM recibe instrucción de aplicar el cambio crítico
   - Pero no hay validador que verifique que las escenas lo reflejen
   - **Riesgo:** Desglose menciona mecanismo original en vez del nuevo

2. **Especie puede divergir entre pasos:**
   - `normalizar_versiones()` valida coherencia ENTRE versiones
   - Pero NO valida coherencia VERSION → DESGLOSE → PERSONAJES
   - **Riesgo:** Version dice "especie=animal", Desglose dice "especie=humano"

3. **Duración flexible no se propaga:**
   - Version puede devolver `duracion_sugerida_s=50` (vs objetivo 60)
   - Pero Desglose usa `proyecto.duracion_s=60` (objetivo original)
   - **Riesgo:** Contradicción entre duración sugerida en Paso 2 vs aplicada en Paso 3

4. **Cliffhanger en segunda_parte puede fallar:**
   - `resolver_cliffhanger()` tiene 6 fallbacks
   - Si todos fallan, devuelve string vacío
   - **Riesgo:** Paso 3 no sabe dónde empezar la continuación

### Recomendaciones

#### Alta prioridad

1. **Validar propagación de especie:**
   ```python
   # En generar_desglose_ollama(), ANTES de llamar al LLM:
   def validar_especie_consistente(proyecto):
       version_pers = proyecto["version_elegida"]["personajes"]
       for p in version_pers:
           pid = p["id"]
           especie_v = p.get("especie")
           
           # Buscar en ficha si difiere
           ficha_p = next((f for f in ficha["personajes"] if f["id"]==pid), None)
           if ficha_p and ficha_p.get("especie") != especie_v:
               warnings.append(f"{pid}: especie difiere (V={especie_v}, F={ficha_p['especie']})")
       return warnings
   ```

2. **Propagar duracion_sugerida_s:**
   ```python
   # En generar_desglose_ollama(), usar duracion efectiva:
   duracion_efectiva = (
       version.get("duracion_sugerida_s")
       or proyecto.get("duracion_s")
       or 72
   )
   ```

3. **Validar que_cambia se aplicó:**
   ```python
   # Crear step "validar_cambio_critico" que revisa:
   def validar_cambio_aplicado(breakdown, version):
       que_cambia = version.get("que_cambia")
       if not que_cambia:
           return []
       
       # Extraer objeto/regla mencionados en que_cambia
       objetos_nuevos = extraer_objetos(que_cambia)  # NLP simple
       objetos_viejos = extraer_objetos(version.get("mecanismo_original"))
       
       # Validar que escenas mencionan objetos nuevos, no viejos
       for scene in breakdown["scenes"]:
           action = scene["action"].lower()
           if any(obj in action for obj in objetos_viejos):
               warnings.append(f"Escena {scene['id']} menciona objeto viejo: {objetos_viejos}")
       
       return warnings
   ```

#### Media prioridad

4. **Fallback robusto para cliffhanger:**
   ```python
   # En resolver_cliffhanger(), agregar fallback al Paso 2:
   if not cliff:
       # Usar gancho_final de version_elegida como último recurso
       cliff = version.get("gancho_final") or ""
   ```

5. **Test de integración end-to-end:**
   ```python
   # tests/test_flujo_completo.py
   def test_especie_coherente_entre_pasos():
       proyecto = crear_proyecto_test(modo="nueva_historia")
       
       # Paso 2: generar versiones
       versiones = generar_versiones(proyecto)
       elegir_version(proyecto, versiones[0])
       assert proyecto["version_elegida"]["personajes"][0]["especie"] == "animal"
       
       # Paso 3: generar desglose
       desglose = generar_desglose(proyecto)
       assert desglose["characters"][0]["especie"] == "animal"  # DEBE COINCIDIR
       
       # Paso 4: generar personajes
       fichas = generar_personajes(proyecto)
       assert "animal" in fichas["personajes"][0]["ancla_consistencia"].lower()
   ```

#### Baja prioridad

6. **Métricas de concordancia:**
   ```python
   # Agregar a telemetry:
   def calcular_concordancia(proyecto):
       metricas = {
           "especie_coherente": validar_especie_propagada(proyecto),
           "cambio_aplicado": validar_cambio_en_escenas(proyecto),
           "duracion_respetada": abs(breakdown_total - objetivo) <= objetivo * 0.15,
       }
       return metricas
   ```

---

## Resumen Ejecutivo

### Flujo actual de validación

1. **Paso 2 (Versiones):**
   - ✅ Valida especie coherente ENTRE versiones
   - ✅ Valida campos obligatorios presentes
   - ⚠️ NO valida que `que_cambia` sea concreto (puede ser genérico)

2. **Paso 3 (Desglose):**
   - ✅ Valida duraciones (guard bidireccional + tope 8s)
   - ✅ Rescata personajes si LLM no los devolvió
   - ⚠️ NO valida que especie coincida con Version
   - ⚠️ NO valida que `que_cambia` se refleje en escenas

3. **Paso 3b (Revisar):**
   - ✅ Valida que scene_id existe
   - ✅ Valida que campo sea revisable
   - ✅ Aplica parches sin regenerar todo

4. **Paso 4 (Personajes):**
   - ✅ Valida que IDs coincidan con Desglose
   - ⚠️ NO valida que especie coincida con Desglose/Version
   - ⚠️ NO valida que ancla_consistencia tenga longitud correcta (45-70 palabras)

### Puntos ciegos críticos

- **Especie puede divergir silenciosamente** entre Version → Desglose → Personajes
- **`que_cambia` no se valida semánticamente** (usuario debe revisar manualmente)
- **`duracion_sugerida_s` del Paso 2 se ignora** en Paso 3
- **Cliffhanger puede quedar vacío** en modo segunda_parte

### Siguiente acción recomendada

Implementar **validador de especie cross-step** que verifique coherencia en cada transición:
- Version elegida → Desglose generado
- Desglose → Fichas de personajes

```python
# src/validadores.py (nuevo archivo)
def validar_coherencia_especie(proyecto):
    """Valida que especie se propague correctamente entre pasos."""
    warnings = []
    version = proyecto.get("version_elegida") or {}
    breakdown = proyecto.get("breakdown") or {}
    fichas = proyecto.get("personajes_enriquecidos") or {}
    
    for p_ver in version.get("personajes") or []:
        pid = p_ver["id"]
        especie_ver = p_ver.get("especie")
        
        # Validar contra desglose
        p_bd = next((c for c in breakdown.get("characters",[]) if c["id"]==pid), None)
        if p_bd and p_bd.get("especie") != especie_ver:
            warnings.append(f"{pid}: especie difiere (V={especie_ver}, BD={p_bd['especie']})")
        
        # Validar contra fichas
        p_ficha = next((f for f in fichas.get("personajes",[]) if f["id"]==pid), None)
        if p_ficha:
            ancla = p_ficha.get("ancla_consistencia","").lower()
            if especie_ver and especie_ver.lower() not in ancla:
                warnings.append(f"{pid}: especie '{especie_ver}' no en ancla_consistencia")
    
    return warnings
```

---

**Generado:** 2024-01-XX  
**Autor:** Análisis automático del codebase
