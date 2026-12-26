# Construcción EXACTA de Prompts - Paso a Paso

Este documento muestra **exactamente** cómo se construye cada petición al LLM, qué variables se leen, de dónde vienen, y cómo se ensamblan.

---

## PASO 2: Generar 3 Versiones de Historia

### Función: `build_historia_request()` en `src/llm/steps.py:170`

### 1. Variables que se leen del `proyecto`

```python
# Entrada: build_historia_request(ficha, estilo_data, excluded_angles, modo, provider, version)

# De 'ficha' (ficha_maestra del proyecto):
tesis = str(ficha.get("tesis_central") or "Historia viral original")
hook_texto = str(ficha.get("hook_texto") or "")
hook_cat = str(ficha.get("hook_categoria") or "conflicto")
personajes = ficha.get("personajes") or []
planos = ficha.get("planos") or []
audio_timeline = ficha.get("audio_timeline") or []
duracion_s = int(ficha.get("duracion_s") or 60)
idea_original = str(ficha.get("idea_inicial") or ficha.get("premisa_original") or "").strip()[:4500]
instruccion_usuario = str(ficha.get("instruccion_usuario") or "").strip()[:1800]

# De 'estructura_narrativa' dentro de ficha:
estructura = ficha.get("estructura_narrativa") or {}
arco = str(ficha.get("arco_emocional") or estructura.get("arco_emocional") or "")
mecanismo = str(ficha.get("mecanismo_original") or estructura.get("mecanismo_conflicto") or "")
regla = str(ficha.get("regla_original") or estructura.get("regla_del_mundo") or "")

# De 'estilo_data' (catálogo de estilos):
estilo_nombre = estilo_data.get("nombre") or "Estilo elegido"
estilo_prompt = estilo_data.get("style_prompt") or ""
casting_rule = estilo_data.get("casting_rule") or ""
negative_rules = estilo_data.get("negative_rules") or ""
leak_terms = estilo_data.get("leak_terms") or []

# Parámetros directos:
modo = "nueva_historia" | "remake" | "segunda_parte"
excluded_angles = ["título 1", "título 2", ...]  # Títulos/ángulos ya usados
provider = "groq" | "gemini" | "ollama"
```

### 2. Helpers que procesan variables

```python
# Helper 1: Regla de casting para historia
def _casting_rule_historia(estilo_data):
    regla = estilo_data.get("casting_rule") or ""
    if regla:
        return regla
    else:
        nombre = estilo_data.get("nombre") or "el estilo elegido"
        return f"Aplica el look visual de {nombre} a cada personaje..."

# Resultado ejemplo:
# "Todos los personajes son criaturas marinas (peces, pulpos, medusas) con postura antropomórfica..."

# Helper 2: Reglas negativas del estilo
def _negative_rules_lineas(estilo_data):
    negativas = []
    
    # Agregar negative_rules si existe
    neg_raw = estilo_data.get("negative_rules") or ""
    if neg_raw:
        negativas.append(neg_raw)
    
    # Agregar leak_terms filtrados
    leak = estilo_data.get("leak_terms") or []
    if leak:
        # Filtrar términos que ya están en el estilo propio
        leak_ajustado = [t for t in leak if t not in estilo_data.get("style_prompt","").lower()]
        if leak_ajustado:
            negativas.append("No uses estos términos de otros estilos: " + ", ".join(leak_ajustado))
    
    # Formatear como líneas de prohibición
    if not negativas:
        return ""
    return "".join(f"- PROHIBIDO: {r}\n" for r in negativas)

# Resultado ejemplo:
# "- PROHIBIDO: No menciones humanos, pies humanos, manos humanas.\n"
# "- PROHIBIDO: No uses estos términos de otros estilos: gemas, cristal, plástico\n"

# Helper 3: Formatear lista de personajes
def _linea_pers_hist(p):
    especie = p.get("especie") or p.get("tipo") or ""
    extras = []
    if especie:
        extras.append(f"especie={especie}")
    if p.get("arquetipo"):
        extras.append(f"arquetipo={p['arquetipo']}")
    if p.get("motivacion_y_miedo"):
        extras.append(f"motivación={p['motivacion_y_miedo']}")
    
    extras_txt = " | " + "; ".join(extras) if extras else ""
    return (
        f"- {p.get('id','P?')}: {p.get('nombre','')} ({p.get('rol','personaje')}"
        f"{', ' + p.get('edad_aparente','') if p.get('edad_aparente') else ''}): "
        f"{p.get('descripcion_visual', '')[:180]}{extras_txt}"
    )

# Resultado ejemplo:
# "- P1: Juan (protagonista, 30 años): Hombre joven con traje... | especie=humano | arquetipo=héroe"
```

### 3. Construcción del PROMPT SISTEMA

```python
# TAREA (varía según modo)
if modo == "nueva_historia":
    tarea_intro = (
        "Desde una idea original, propones 3 versiones de una misma historia. "
        "Las 3 comparten tesis y reparto; cambian el camino para llegar a la misma tesis."
    )
elif modo == "segunda_parte":
    tarea_intro = (
        "El video anterior terminó en un cliffhanger. Propones 3 versiones de lo que pasa a continuación. "
        "Las 3 parten del mismo estado final (mismo cliffhanger, mismos personajes, misma tesis) "
        "y llegan a resoluciones distintas. Ninguna repite eventos ya ocurridos."
    )
else:  # remake
    tarea_intro = (
        "Con los datos del video original, propones 3 versiones de una misma historia. "
        "Las 3 comparten tesis, reparto y arco emocional; cambian el camino para llegar a él."
    )

# ÁNGULOS (varía según modo y si hay brief extenso)
es_segunda_parte = (modo == "segunda_parte")
tiene_brief_detallado = (modo == "nueva_historia" and len(idea_original) >= 250)

if es_segunda_parte:
    angulos_bloque = (
        "ÁNGULOS (para segunda parte — cada versión parte del mismo cliffhanger)\n"
        "- version_1 = Consecuencia directa: el protagonista enfrenta lo que reveló el cliffhanger...\n"
        "- version_2 = Escalada inesperada: el protagonista descubre que el conflicto es mayor...\n"
        "- version_3 = Giro de expectativa: lo que el protagonista creía sobre el cliffhanger resulta incorrecto...\n"
    )
elif tiene_brief_detallado:
    angulos_bloque = (
        "ÁNGULOS (el creador dio reglas fijas en su IDEA ORIGINAL: NINGUNA versión puede romper esas reglas)\n"
        "- version_1 = Base fiel (tal cual tu historia): respeta al 100% la premisa, el tono exacto...\n"
        "- version_2 = Variación (Thriller psicológico): respeta las MISMAS reglas fijas y objeto clave...\n"
        "- version_3 = Variación (Sátira ácida): respeta las MISMAS reglas fijas y objeto clave...\n"
    )
else:
    angulos_bloque = (
        "ÁNGULOS\n"
        "- version_1 = Base fiel (tal cual tu historia / video): conserva 100% mecanismo, regla, tono...\n"
        "- version_2 = Giro del mecanismo: reemplaza el mecanismo original por otro objeto CONCRETO...\n"
        "- version_3 = Cambio de regla: conserva el mecanismo, pero invierte o cambia la regla central...\n"
    )

# DURACIÓN FLEXIBLE
dur_min_flex = max(20, duracion_s - 10)
dur_max_flex = duracion_s + 15

# EXCLUIDOS (si hay ángulos previos)
excluidos_txt = ""
if excluded_angles:
    excluidos_txt = "\nNO repitas estos títulos o giros:\n- " + "\n- ".join(excluded_angles)

# ENSAMBLADO FINAL DEL SISTEMA
sistema = (
    "Eres un showrunner experto en guiones virales para TikTok en español.\n\n"
    "TAREA\n"
    f"{tarea_intro}\n\n"
    "DEFINICIONES\n"
    "- Mecanismo: el objeto o acción concreta que mueve el conflicto.\n"
    "- Regla: la condición que gobierna el conflicto.\n"
    "- Arco emocional: el recorrido emocional del protagonista. No cambia en ninguna versión.\n"
    "- Tesis central: se copia EXACTA en las 3 versiones.\n\n"
    f"{angulos_bloque}\n"
    "MODOS\n"
    f"- Modo: {modo}\n\n"
    f"ESTILO VISUAL\n"
    f"- El estilo cambia CÓMO SE VEN los personajes y el ambiente.\n"
    f"- {_casting_rule_historia(estilo_data)}\n"
    f"{_negative_rules_lineas(estilo_data)}"
    "\n"
    "REGLAS DE CALIDAD\n"
    "- FORMATO VERTICAL 9:16 (1080×1920 px): diseña situaciones cercanas...\n"
    "- CONTRASTE DE PERSONAJES Y VILLANO: si hay antagonista/villano...\n"
    "- RESPETO DE TONO Y BRIEF: mantén el tono adecuado...\n"
    "- APEGO A LA IDEA Y FIDELIDAD DE REPARTO: las 3 versiones deben respetar...\n"
    "- COHERENCIA CAUSAL INTERNA: hook_apertura → sinopsis → gancho_final...\n"
    "- EJE DE TONO NARRATIVO: cada versión debe declarar tono (comedia_negra | thriller_psicologico...).\n"
    "- RITMO VIRAL: hook visual y verbal en primeros 2 segundos...\n"
    "- Sinopsis: MÍNIMO 70 palabras, MÁXIMO 90 palabras...\n"
    "- gancho_final menciona algo específico de ESTA versión...\n"
    + ("- NO menciones los eventos del video anterior como si fueran nuevos.\n" if es_segunda_parte else "")
    + f"- DURACIÓN FLEXIBLE: optimiza cada versión para acercarte a {duracion_s}s. "
    f"Solo si necesitas {dur_min_flex}–{dur_max_flex}s, devuelve duracion_sugerida_s y duracion_motivo.\n\n"
    "FORMATO\n"
    "Devuelve ÚNICAMENTE JSON válido en UTF-8...\n"
    f"{excluidos_txt}"
)
```

### 4. Construcción del PROMPT USUARIO

```python
# INSTRUCCIÓN USUARIO (opcional)
instruccion_bloque = ""
if instruccion_usuario:
    instruccion_bloque = (
        f"INSTRUCCIÓN PRIORITARIA DEL CREADOR (cúmplela en V1, V2 y V3):\n"
        f"{instruccion_usuario}\n\n"
    )

# IDEA ORIGINAL (solo nueva_historia)
idea_bloque = ""
if modo == "nueva_historia" and idea_original:
    idea_bloque = (
        f"IDEA ORIGINAL COMPLETA DEL CREADOR (respeta TODAS sus reglas):\n"
        f"{idea_original}\n\n"
    )

# PERSONAJES (formateados)
personajes_resumen = "\n".join(
    _linea_pers_hist(p) for p in personajes[:6]
)

# PLANOS (solo remake, primeros 10)
planos_resumen = ""
if modo == "remake":
    planos_resumen = "\n".join(
        f"- {pl.get('inicio','')}-{pl.get('fin','')}: {str(pl.get('accion',''))[:120]}"
        for pl in planos[:10]
    )

# CONTEXTO PREVIO (solo segunda_parte)
contexto_previo_bloque = ""
if es_segunda_parte:
    _ultimos_planos = planos[-5:] if planos else []
    _remate = estructura.get("remate") or estructura.get("desenlace") or ""
    _cliffhanger = resolver_cliffhanger(ficha)  # Helper que extrae cliffhanger
    
    _ultimos_txt = "\n".join(
        f"- {pl.get('inicio','')}-{pl.get('fin','')}: {pl.get('accion','')[:120]}"
        for pl in _ultimos_planos
    ) or "(sin planos previos)"
    
    contexto_previo_bloque = (
        f"ESTADO FINAL DEL VIDEO ANTERIOR (punto de partida, NO lo repitas):\n"
        f"Últimos eventos:\n{_ultimos_txt}\n"
        + (f"Remate narrativo: {_remate}\n" if _remate else "")
        + (f"Cliffhanger (punto donde empieza esta parte): {_cliffhanger}\n" if _cliffhanger else "")
    )

# ENSAMBLADO FINAL DEL USUARIO
usuario = (
    f"Modo: {modo}\n"
    f"Duración objetivo del usuario: {duracion_s}s\n"
    f"Estilo visual: {estilo_nombre}\n"
    f"Reglas de aspecto: {estilo_prompt}\n\n"
    + instruccion_bloque
    + idea_bloque
    + f"TESIS CENTRAL (copia exacta en tesis_central de las 3 versiones): {tesis}\n"
    f"Arco emocional del protagonista: {arco if arco else 'Infiere desde los eventos'}\n"
    f"Mecanismo original: {mecanismo if mecanismo else 'Infiere desde los eventos'}\n"
    f"Regla original: {regla if regla else 'Infiere desde los eventos'}\n"
    f"Hook original del video: {hook_texto} (categoría: {hook_cat})\n\n"
    f"Personajes (mismos id en las 3 versiones):\n{personajes_resumen}\n\n"
    + contexto_previo_bloque
    + (f"Eventos clave del video:\n{planos_resumen}\n" if planos_resumen else "")
)
```

### 5. Helper `resolver_cliffhanger()` para segunda_parte

```python
def resolver_cliffhanger(ficha):
    """Extrae el cliffhanger del video anterior con cadena de prioridad."""
    narrativa = ficha.get("estructura_narrativa") or {}
    
    # 1. Campo explícito de extracción Gemini
    cliff = str(narrativa.get("cliffhanger") or "").strip()
    if cliff:
        return cliff
    
    # 2. Remate visual
    remate_visual = str(narrativa.get("remate_visual") or "").strip()
    if remate_visual:
        return remate_visual
    
    # 3. Remate narrativo
    remate = str(narrativa.get("remate") or narrativa.get("desenlace") or "").strip()
    if remate:
        return remate
    
    # 4. Acción del último plano
    planos = ficha.get("planos") or []
    if planos:
        ultimo = planos[-1]
        accion = str(ultimo.get("accion") or "").strip()
        if accion:
            return accion
    
    # 5. Último diálogo
    audio = ficha.get("audio_timeline") or []
    if audio:
        ultimo_dialogo = str(audio[-1].get("dialogo") or "").strip()
        if ultimo_dialogo:
            return ultimo_dialogo
    
    # 6. Fallback: vacío indica que no hay final determinado
    return ""
```

### 6. Objeto LLMRequest que se devuelve

```python
return LLMRequest(
    system=sistema,          # Prompt sistema construido arriba
    prompt=usuario,          # Prompt usuario construido arriba
    step_name="historia",    # Identificador del paso
    json_schema=SCHEMA_3_VERSIONES,  # Schema JSON esperado
    temperature=0.85,        # Creatividad alta
    max_output_tokens=4200,  # Tokens de salida
)
```

---

## PASO 3: Generar Desglose (Escenas)

### Función: `build_desglose_request()` en `src/llm/steps.py:568`

### 1. Variables que se leen del `proyecto`

```python
# Entrada: build_desglose_request(proyecto, provider, planos_parte, num_parte, total_partes)

# Del proyecto:
version = proyecto.get("version_elegida") or {}
ficha = proyecto.get("ficha_maestra") or {}
estilo_data = proyecto.get("estilo_data") or {}
idioma = str(proyecto.get("idioma") or "es-419")
duracion_s = int(proyecto.get("duracion_s") or 72)
modo = str(proyecto.get("modo") or "")

# De 'version_elegida':
tesis = str(version.get("tesis_central") or ficha.get("tesis_central") or "Historia viral")
sinopsis = str(version.get("sinopsis") or "")
tono = str(version.get("tono") or "").strip()
angulo = str(version.get("angulo") or "").strip()
que_cambia = str(version.get("que_cambia") or "").strip()
personajes_version = version.get("personajes") or []
hook_apertura = str(version.get("hook_apertura") or "")
hook_categoria = str(version.get("hook_categoria") or "conflicto")
gancho_final = str(version.get("gancho_final") or "")

# De 'ficha_maestra':
planos_ficha = ficha.get("planos") or []
personajes_ficha = ficha.get("personajes") or []
audio_timeline = ficha.get("audio_timeline") or []

# De 'estilo_data':
estilo_nombre = estilo_data.get("nombre") or "Estilo elegido"
estilo_prompt = estilo_data.get("style_prompt") or ""

# Parámetros opcionales (multipart):
planos_parte = planos_parte or planos_ficha  # Si es multipart, solo los planos de esta parte
num_parte = num_parte or 1
total_partes = total_partes or 1
```

### 2. Cálculo de número de escenas esperadas

```python
def escenas_esperadas(modo, duracion_s, planos):
    """Número de escenas esperadas según modo y material disponible."""
    if modo in ("nueva_historia", "segunda_parte"):
        # Escenas desde duración (sin video)
        return max(4, min(36, duracion_s // 6))
    
    if planos:
        # remake: una escena por plano (máx 36)
        return min(36, len(planos))
    
    # Sin planos: estimar por duración
    return max(4, min(36, duracion_s // 6))

# Uso:
es_nueva_historia = modo == "nueva_historia"
es_segunda_parte = modo == "segunda_parte"

if es_nueva_historia or es_segunda_parte:
    planos_activos = []
    num_escenas = escenas_esperadas(modo, duracion_s, None)
else:
    planos_activos = planos_parte if planos_parte else planos_ficha
    num_escenas = escenas_esperadas(modo, duracion_s, planos_activos)
```

### 3. Hook según modo

```python
# Hook de apertura varía según modo:
if es_nueva_historia:
    # nueva_historia: hook_apertura de la versión
    hook_texto = str(
        version.get("hook_apertura")
        or ficha.get("hook_apertura")
        or ficha.get("hook_texto")
        or ""
    )
    hook_categoria = str(version.get("hook_categoria") or ficha.get("hook_categoria") or "conflicto")

elif es_segunda_parte:
    # segunda_parte: hook_apertura de esta parte (o gancho_final de la anterior)
    hook_texto = str(
        version.get("hook_apertura")
        or ficha.get("hook_apertura")
        or version.get("gancho_final")
        or ""
    )
    hook_categoria = str(version.get("hook_categoria") or ficha.get("hook_categoria") or "conflicto")

else:  # remake
    # remake: hook_texto original del video
    hook_texto = str(ficha.get("hook_texto") or version.get("gancho_final") or "")
    hook_categoria = str(ficha.get("hook_categoria") or "conflicto")
```

### 4. Personajes base según modo

```python
# Personajes: en nueva_historia/segunda_parte priorizar version; en remake preferir ficha
if es_nueva_historia or es_segunda_parte:
    personajes_base = personajes_version if personajes_version else personajes_ficha
else:
    personajes_base = personajes_ficha if personajes_ficha else personajes_version

# Formatear personajes para prompt
personajes_txt = "\n".join(
    f"- {p.get('id','P?')}: {p.get('nombre','')} ({p.get('rol','personaje')})"
    f" — tipo: {str(p.get('especie_o_tipo') or p.get('especie') or '')[:80]}"
    f" — descripción: {str(p.get('descripcion_visual', ''))[:200]}"
    + (f" — arquetipo/tics: {p.get('arquetipo','')}; {p.get('tics_o_gestos_clave','')}"
       if (p.get("arquetipo") or p.get("tics_o_gestos_clave")) else "")
    for p in personajes_base[:8]
)
```

### 5. Regla de planos según modo

```python
if es_nueva_historia:
    regla_planos = (
        "ESCENAS: crea las escenas desde cero a partir de la sinopsis y la tesis. "
        "No hay video de referencia. Cada escena debe avanzar el conflicto hacia la resolución.\n"
        "DIÁLOGOS: escribe los diálogos desde cero, coherentes con la sinopsis y el estilo."
    )

elif es_segunda_parte:
    # Construir bloque "ESTO YA PASÓ"
    _ultimos_planos = planos_ficha[-5:] if planos_ficha else []
    _remate = (ficha.get("estructura_narrativa") or {}).get("remate") or ""
    _cliff_desglose = resolver_cliffhanger(ficha)
    
    _ya_ocurrio_txt = "\n".join(
        f"  - {pl.get('inicio','')}-{pl.get('fin','')}: {pl.get('accion','')[:100]}"
        for pl in _ultimos_planos
    ) or "  (ver sinopsis de la versión)"
    
    regla_planos = (
        "ESCENAS: crea las escenas desde cero. Esta es la CONTINUACIÓN, no una repetición.\n"
        "ESTO YA PASÓ (no repitas, no menciones como nuevo):\n"
        f"{_ya_ocurrio_txt}\n"
        + (f"  Remate del video anterior: {_remate}\n" if _remate else "")
        + f"  Cliffhanger de inicio: {_cliff_desglose}\n"
        "Las nuevas escenas empiezan JUSTO DESPUÉS del último evento listado arriba.\n"
        "DIÁLOGOS: escríbelos desde cero coherentes con la sinopsis de continuación."
    )

else:  # remake
    regla_planos = (
        "PLANOS: si hay planos de referencia, agrúpalos en escenas respetando el orden, "
        "personajes_present y encuadre originales.\n"
        "DIÁLOGOS: copia los textos originales del audio_timeline en los dialogues de cada escena."
    )
```

### 6. Continuidad entre partes (multipart)

```python
continuidad_sistema = ""
continuidad_usuario = ""

if total_partes > 1:
    continuidad_sistema = (
        f"\nEsta es la PARTE {num_parte} de {total_partes}. "
        f"Cada parte debe tener su propio arco completo (apertura, conflicto, resolución). "
        f"La última escena de cada parte termina con un gancho que invite a la siguiente."
    )
    
    if num_parte > 1:
        # Buscar últimas escenas de la parte anterior
        _partes_previas = proyecto.get("breakdown", {}).get("partes", [])
        if _partes_previas and len(_partes_previas) >= num_parte - 1:
            _parte_anterior = _partes_previas[num_parte - 2]
            _ultimas_escenas = (_parte_anterior.get("scenes") or [])[-3:]
            
            if _ultimas_escenas:
                _resumen_prev = "\n".join(
                    f"  Escena {sc.get('id','?')}: {sc.get('action','')[:100]}"
                    for sc in _ultimas_escenas
                )
                continuidad_usuario = (
                    f"\nCONTINUIDAD: esta es la parte {num_parte} de {total_partes}.\n"
                    f"ÚLTIMAS ESCENAS DE LA PARTE {num_parte - 1}:\n{_resumen_prev}\n\n"
                    f"Comienza esta parte con una escena de reanudación breve que conecte "
                    f"directamente con el final anterior.\n"
                )
```

### 7. Construcción del PROMPT SISTEMA

```python
negativas_desglose = _negative_rules_lineas(estilo_data)

sistema = (
    f"Eres un showrunner experto. Genera el desglose escena por escena en {idioma}.\n"
    f"FORMATO FIJO OBLIGATORIO: Vertical 9:16 (1080×1920 px)...\n"
    f"Estilo visual: {estilo_nombre}. Reglas: {estilo_prompt}\n"
    + (f"TONO NARRATIVO OBLIGATORIO: {tono}. Modula el ritmo, las expresiones...\n" if tono else "")
    + (f"⚠️ CAMBIO CRÍTICO EN ESTA VERSIÓN (obligatorio en TODAS las escenas): {que_cambia}\n"
       f"Ángulo narrativo: {angulo}\n"
       f"Este cambio debe verse en CADA escena. NO uses el mecanismo/regla original.\n" if que_cambia else "")
    + negativas_desglose
    + f"Duración total objetivo: {duracion_s}s. Número de escenas: {num_escenas}.\n"
    f"DURACIÓN ESTRICTA: cada 'duration_sec' entre 6 y 8 segundos (ideal 6-7s)...\n"
    f"PERSONAJES: usa EXACTAMENTE los IDs y nombres dados...\n"
    f"DIÁLOGOS: réplicas habladas naturales, con subtexto, tensión o humor...\n"
    f"HOOK: usa el texto y categoría dados; no cambies la categoría...\n"
    f"{regla_planos}\n"
    + (f"{continuidad_sistema}\n" if continuidad_sistema else "")
    + "Devuelve ÚNICAMENTE JSON válido conforme al schema."
)
```

### 8. Construcción del PROMPT USUARIO

```python
# Planos o beats según modo
if es_nueva_historia:
    beats_ficha = planos_ficha  # En nueva_historia, planos son beats generados
    beats_txt = "\n".join(
        f"- Beat {pl.get('id','?')}: {pl.get('accion','')[:120]}"
        for pl in beats_ficha
    )
    beats_bloque = (
        f"Beats de la historia (úsalos como guía de ritmo):\n"
        f"{beats_txt or '(sin beats previos, crea desde sinopsis)'}\n\n"
    )
    dialogos_bloque = "Diálogos: escríbelos desde cero coherentes con la sinopsis.\n\n"

elif es_segunda_parte:
    beats_bloque = ""
    dialogos_bloque = "Diálogos: escríbelos desde cero coherentes con la sinopsis de continuación.\n\n"

else:  # remake
    planos_txt = "\n".join(
        f"- Plano {pl.get('id','?')} ({pl.get('inicio','')}-{pl.get('fin','')})"
        f" [{','.join(str(x) for x in pl.get('personajes_en_plano',[]))}]"
        f" encuadre={pl.get('encuadre','')}: {pl.get('accion','')[:120]}"
        for pl in planos_activos
    )
    beats_bloque = (
        f"Planos del video original:\n{planos_txt or '(sin planos)'}\n\n"
    )
    
    dialogos_txt = "\n".join(
        f"- [{a.get('inicio','')}-{a.get('fin','')}] {a.get('hablante','')}: {a.get('dialogo','')[:120]}"
        for a in audio_timeline
    )
    dialogos_bloque = (
        f"Diálogos originales (copia textos exactos):\n{dialogos_txt or '(sin audio)'}\n\n"
    )

# Ensamblado final
usuario = (
    f"Tesis central: {tesis}\n"
    + (f"⚠️ CAMBIO CRÍTICO: {que_cambia}\n"
       f"Ángulo de esta versión: {angulo}\n\n" if que_cambia else "")
    + f"Sinopsis de la versión elegida: {sinopsis}\n\n"
    f"{continuidad_usuario}"
    f"Personajes (usa exactamente estos IDs, nombres y tipo visual):\n{personajes_txt}\n\n"
    f"Hook de apertura (usa este, categoría={hook_categoria}): {hook_texto}\n\n"
    + beats_bloque
    + dialogos_bloque
    + f"Genera el desglose con {num_escenas} escenas cubriendo toda la historia, "
    f"3 opciones de hook y diálogos para cada escena."
)
```

### 9. Objeto LLMRequest que se devuelve

```python
return LLMRequest(
    system=sistema,
    prompt=usuario,
    step_name="desglose",
    json_schema=SCHEMA_DESGLOSE,  # Schema importado de pasos_llm.py
    temperature=0.65,
    max_output_tokens=4000 if provider == "gemini" else (950 if provider == "groq" else 2500),
)
```

---

## PASO 3b: Revisar Desglose (Parches)

### Función: `build_revisar_desglose_request()` en `src/llm/steps.py:942`

### 1. Variables que se leen

```python
# Entrada: build_revisar_desglose_request(breakdown_actual, correcciones, proyecto)

# Del breakdown actual:
escenas = breakdown_actual.get("scenes") or []
characters = breakdown_actual.get("characters") or []
hooks = breakdown_actual.get("hooks") or []

# Del proyecto:
estilo = proyecto.get("estilo_data") or {}
estilo_nombre = estilo.get("nombre", "")
estilo_prompt = estilo.get("style_prompt") or ""

# Parámetros:
correcciones = "Texto libre del usuario con cambios solicitados"
```

### 2. Construcción de índice de escenas

```python
# Crear índice scene_id -> titulo para ayudar al LLM
indice = "\n".join(
    f"- scene_id={str(s.get('id'))}: titulo={s.get('titulo')!r}"
    for s in escenas
)
```

### 3. Construcción del PROMPT SISTEMA

```python
sistema = (
    "Eres un script supervisor que aplica correcciones puntuales.\n"
    "RESPONDE ÚNICAMENTE con un objeto JSON de parches con esta forma exacta:\n"
    '{"cambios": [{"scene_id": "<id de la escena>", "campo": "<nombre>", "valor": "<texto nuevo>"}]}\n'
    f"CAMPOS PERMITIDOS en 'campo': {', '.join(CAMPOS_REVISABLES)}.\n"  # titulo, action, escenario, duration_sec
    "REGLA CRÍTICA: incluye un parche solo para lo pedido por el usuario; "
    "lo que no se pide no se toca. 'scene_id' debe ser el id exacto de una "
    "escena del desglose. 'valor' es siempre texto; para duration_sec usa dígitos.\n"
    "Si la corrección no corresponde a ningún campo permitido, devuelve "
    '{"cambios": []}.'
)
```

### 4. Construcción del PROMPT USUARIO

```python
usuario = (
    f"Estilo visual: {estilo_nombre} ({estilo_prompt})\n"
    f"Desglose actual en JSON:\n{json.dumps(breakdown_actual, ensure_ascii=False)}\n\n"
    f"Índice de escenas (scene_id -> titulo):\n{indice}\n\n"
    f"Correcciones solicitadas:\n{correcciones.strip()}\n\n"
    "Devuelve solo el objeto de parches."
)
```

### 5. Objeto LLMRequest que se devuelve

```python
return LLMRequest(
    system=sistema,
    prompt=usuario,
    step_name="revisar_desglose",
    json_schema=SCHEMA_REVISAR_PATCHES,  # {"cambios": [{"scene_id", "campo", "valor"}]}
    temperature=0.1,  # Muy baja para correcciones precisas
    max_output_tokens=800,
)
```

---

## PASO 4: Personajes (Fichas Visuales)

### Función: `build_personajes_request()` en `src/llm/steps.py:841`

### 1. Variables que se leen del `proyecto`

```python
# Entrada: build_personajes_request(proyecto, provider)

ficha = proyecto.get("ficha_maestra") or {}
version = proyecto.get("version_elegida") or {}
breakdown = proyecto.get("breakdown") or {}
estilo_data = proyecto.get("estilo_data") or {}
idioma = str(proyecto.get("idioma") or "es-419")

# De 'version' y 'ficha':
tesis = str(version.get("tesis_central") or ficha.get("tesis_central") or "")
sinopsis = str(version.get("sinopsis") or "").strip()
ambientacion = str(version.get("ambientacion") or "").strip()
tono = str(version.get("tono") or "").strip()

# Personajes base: priorizar breakdown (ya tiene lo del desglose)
personajes_base = (
    breakdown.get("characters")
    or version.get("personajes")
    or ficha.get("personajes") or []
)

# Escenas para contexto (primeras 10)
escenas_txt = "\n".join(
    f"- Escena {s.get('id','?')} ({s.get('titulo','')}): {str(s.get('action',''))[:100]}"
    for s in (breakdown.get("scenes") or [])[:10]
)

# De 'estilo_data':
estilo_nombre = estilo_data.get("nombre") or "Estilo elegido"
estilo_prompt = estilo_data.get("style_prompt") or ""
paleta = str(estilo_data.get("paleta_sugerida") or "").strip()
iluminacion = str(estilo_data.get("iluminacion_escena") or "").strip()

# Instrucción de regeneración (si se está regenerando un personaje específico)
_instruccion_regen = str(proyecto.get("regen_instruccion") or "").strip()
```

### 2. Construcción del PROMPT SISTEMA

```python
negativas_char = _negative_rules_lineas(estilo_data)
casting_char = _casting_rule_char(estilo_data)  # Coherencia familiar + casting_rule

sistema = (
    f"Eres un Director de Arte y Character Designer para videos cortos con IA ({estilo_nombre}).\n"
    f"FORMATO FIJO VERTICAL 9:16 (1080×1920 px): diseña siluetas, rasgos faciales...\n"
    f"Genera fichas de personajes precisas y coherentes en {idioma}.\n"
    f"Reglas visuales del estilo: {estilo_prompt}\n"
    + (f"Tono narrativo de la historia: {tono}. Modula la expresión base, mirada...\n" if tono else "")
    + (f"Paleta sugerida del estilo: {paleta}\n" if paleta else "")
    + (f"Iluminación de referencia: {iluminacion}\n" if iluminacion else "")
    + negativas_char
    + f"{casting_char}"  # REGLAS DE COHERENCIA FAMILIAR + casting_rule
    "ESPECIE Y CONTINUIDAD (estricto):\n"
    "- Respeta EXACTAMENTE la especie/tipo asignada a cada ID en la lista de personajes. "
    "PROHIBIDO intercambiar especies entre personajes.\n"
    "DISEÑO CREATIVO POR ROL EN ESTA HISTORIA (obligatorio):\n"
    "- ANTAGONISTA / VILLANO: diséñalo con lenguaje visual de villano memorable...\n"
    "- PROTAGONISTA: silueta abierta y expresiva, ojos grandes...\n"
    "- SECUNDARIO / NARRADOR: contraste inmediato de estatura, color o textura...\n"
    "REGLAS DE EXPRESIVIDAD (estrictas):\n"
    "- Cada personaje debe tener una personalidad legible en la cara...\n"
    "- Nada de poses neutras ni caras vacías...\n"
    "Devuelve ÚNICAMENTE JSON válido conforme al schema."
)

# Si hay instrucción de regeneración, agregar al final del sistema
if _instruccion_regen:
    sistema += (
        "\n\nINSTRUCCIÓN DEL USUARIO (PRIORIDAD MÁXIMA: manda sobre TODAS las reglas "
        "anteriores, incluida coherencia familiar y especie original):\n"
        f"{_instruccion_regen}\n"
    )
```

### 3. Formatear personajes para el prompt

```python
def _linea_char_req(p):
    """Formatea un personaje para el prompt de fichas."""
    base_desc = str(
        p.get("descripcion_completa")
        or p.get("rasgo_visual")
        or p.get("descripcion_visual")
        or ""
    )[:260]
    
    especie = str(p.get("especie") or p.get("especie_o_tipo") or p.get("tipo") or "").strip()
    
    extras = [
        f"especie={especie}" if especie else "",
        f"arquetipo={p['arquetipo']}" if p.get("arquetipo") else "",
        f"personalidad={p['personalidad']}" if p.get("personalidad") else "",
        f"motivación/miedo={p['motivacion_y_miedo']}" if p.get("motivacion_y_miedo") else "",
        f"contraste={p['contraste_visual_rol']}" if p.get("contraste_visual_rol") else "",
        f"tics={p['tics_o_gestos_clave']}" if p.get("tics_o_gestos_clave") else "",
        f"rasgo_memorable={p['rasgo_memorable']}" if p.get("rasgo_memorable") else "",
    ]
    extras_txt = " | " + "; ".join(x for x in extras if x) if any(extras) else ""
    
    return f"- {p.get('id','?')}: {p.get('nombre','')} ({p.get('rol','')}) — {base_desc}{extras_txt}"

personajes_formateados = "\n".join(_linea_char_req(p) for p in personajes_base[:6])
```

### 4. Construcción del PROMPT USUARIO

```python
usuario = (
    f"Historia (tesis): {tesis}\n"
    + (f"Sinopsis: {sinopsis}\n" if sinopsis else "")
    + (f"Ambientación: {ambientacion}\n" if ambientacion else "")
    + "\nPersonajes a fichar (usa exactamente estos IDs):\n"
    + personajes_formateados
    + f"\n\nEscenas donde aparecen:\n{escenas_txt}\n\n"
    "Genera la ficha completa de cada personaje con paleta_colores específica, "
    "expresiones detalladas, ancla_consistencia (45-70 palabras con materiales, "
    "colores, silueta y rasgo único del rol) y prompt_visual_final listo para "
    "generador de imágenes 9:16 (1080×1920)."
)
```

### 5. Objeto LLMRequest que se devuelve

```python
return LLMRequest(
    system=sistema,
    prompt=usuario,
    step_name="personajes",
    json_schema=SCHEMA_PERSONAJES,  # Schema importado de pasos_llm.py
    temperature=0.60,
    max_output_tokens=950 if provider == "groq" else 3200,
)
```

---

## Resumen de Variables Críticas

### Variables que DEBEN propagarse entre pasos:

1. **`especie` de cada personaje:**
   - Paso 2 (versiones) → `version.personajes[].especie`
   - Paso 3 (desglose) → `breakdown.characters[].especie` (rescata de version si falta)
   - Paso 4 (fichas) → Usa `breakdown.characters[].especie` para prompt

2. **`que_cambia` y `angulo`:**
   - Paso 2 (versiones) → `version.que_cambia`, `version.angulo`
   - Paso 3 (desglose) → Sistema incluye `⚠️ CAMBIO CRÍTICO: {que_cambia}`
   - **PROBLEMA:** No hay validador que verifique si se aplicó

3. **`duracion_sugerida_s`:**
   - Paso 2 (versiones) → `version.duracion_sugerida_s`, `version.duracion_motivo`
   - Paso 3 (desglose) → **USA `proyecto.duracion_s` (original), NO la sugerida**
   - **PROBLEMA:** Se ignora la sugerencia del LLM en Paso 2

4. **`tono`:**
   - Paso 2 (versiones) → `version.tono`
   - Paso 3 (desglose) → Sistema: "TONO NARRATIVO OBLIGATORIO: {tono}"
   - Paso 4 (fichas) → Sistema: "Tono narrativo de la historia: {tono}"

5. **Cliffhanger (segunda_parte):**
   - `resolver_cliffhanger(ficha)` → cadena de 6 fallbacks
   - Usado en Paso 2 (historia) y Paso 3 (desglose)
   - **PROBLEMA:** Puede quedar vacío si todos los fallbacks fallan

---

**Documento completo.** ¿Necesitas que profundice en alguna sección específica o que muestre cómo se ejecuta la llamada real al LLM?