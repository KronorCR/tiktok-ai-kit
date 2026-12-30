"""
llm/steps.py -- Prompts, schemas y función de llamada para cada paso del flujo.

Cada función build_*_request() construye el LLMRequest listo para pasar al orquestador.
Los schemas son los mismos que ya usa app_v2.py, centralizados aquí.
"""
from __future__ import annotations

import json
from typing import Any

from .types import LLMRequest
from pasos_llm import (  # schemas canónicos -- fuente única de verdad
    SCHEMA_DESGLOSE,
    SCHEMA_PERSONAJES,
    SCHEMA_ESCENARIOS_ENRIQUECIDOS,
)

# ---------------------------------------------------------------------------
# PASO 2 -- Historia: 3 versiones
# ---------------------------------------------------------------------------

# Schema plano para todos los providers (sin $defs/$ref, compatible con Groq, Gemini y Ollama 0.6.x)
_VERSION_ITEM: dict[str, Any] = {
    "type": "object",
    "properties": {
        "titulo":               {"type": "string"},
        "angulo":               {"type": "string"},
        "que_cambia":           {"type": "string"},
        "como_sirve_a_la_tesis":{"type": "string"},
        "ambientacion":         {"type": "string"},
        "personajes": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "id":                   {"type": "string"},
                "nombre":               {"type": "string"},
                "rol":                  {"type": "string"},
                "especie":              {"type": "string"},
                "rasgo_visual":         {"type": "string"},
                "descripcion_completa": {"type": "string"},
            },
            "required": ["id", "nombre", "rol", "especie", "rasgo_visual", "descripcion_completa"],
        }},
        "sinopsis":      {"type": "string"},
        "hook_categoria":{"type": "string"},
        "hook_apertura": {"type": "string"},
        "gancho_final":  {"type": "string"},
        "tesis_central": {"type": "string"},
        "tono":          {"type": "string"},
        "duracion_sugerida_s": {"type": "integer"},
        "duracion_motivo":     {"type": "string"},
    },
    "required": [
        "titulo", "angulo", "que_cambia", "como_sirve_a_la_tesis", "ambientacion",
        "personajes", "sinopsis", "hook_categoria", "hook_apertura", "gancho_final", "tesis_central", "tono",
    ],
}

SCHEMA_3_VERSIONES: dict[str, Any] = {
    "type": "object",
    "properties": {
        "version_1": _VERSION_ITEM,
        "version_2": _VERSION_ITEM,
        "version_3": _VERSION_ITEM,
    },
    "required": ["version_1", "version_2", "version_3"],
}

# Alias para Groq (mismo schema plano; json_object mode)
SCHEMA_3_VERSIONES_GROQ: dict[str, Any] = SCHEMA_3_VERSIONES


# ---------------------------------------------------------------------------
# Helpers de estilo -- leen casting_rule y negative_rules del catálogo
# ---------------------------------------------------------------------------

def _casting_rule_historia(estilo_data: dict[str, Any]) -> str:
    """Instrucción de casting del estilo para el prompt de historia.

    Usa estilo_data.casting_rule (Fase 2). Si no existe, devuelve una instrucción
    genérica que no menciona ningún estilo concreto.
    """
    regla = str((estilo_data or {}).get("casting_rule") or "").strip()
    if regla:
        return regla
    # Fallback genérico sin mencionar animales, gemas ni ningún otro estilo
    nombre = str((estilo_data or {}).get("nombre") or "el estilo elegido").strip()
    return (
        f"Aplica el look visual de {nombre} a cada personaje manteniéndolo coherente "
        "con su rol y edad. Un grupo del original se describe como un personaje colectivo."
    )


def _negative_rules_lineas(estilo_data: dict[str, Any]) -> str:
    """Devuelve líneas de PROHIBIDO derivadas de negative_rules y leak_terms del estilo.

    Formato: '- PROHIBIDO: ...' por cada regla, listo para incrustar en el sistema.
    Cadena vacía si no hay reglas.
    """
    negativas: list[str] = []
    neg_raw = str((estilo_data or {}).get("negative_rules") or "").strip()
    if neg_raw:
        negativas.append(neg_raw)
    leak = (estilo_data or {}).get("leak_terms") or []
    if leak:
        # Filtrar términos que ya aparecen en el texto propio del estilo para no
        # contradecir la casting_rule, keep_base o style_prompt del mismo estilo.
        _campos_propios = (
            "identity_lock_default", "keep_base", "performance_note",
            "casting_rule", "style_prompt", "negative_rules",
        )
        _veo = (estilo_data or {}).get("veo") or {}
        _veo_campos = (
            "identity_lock_default", "keep_base", "identity_template",
            "keep_extra_template", "reinforce_note",
        )
        _texto_propio = " ".join(
            str((estilo_data or {}).get(c) or "") for c in _campos_propios
        ) + " " + " ".join(str(_veo.get(c) or "") for c in _veo_campos)
        _texto_propio_lc = _texto_propio.lower()
        import re as _re
        _palabras_propias = set(_re.findall(r"[a-záéíóúüñ]+", _texto_propio_lc))
        def _es_propio(t: str) -> bool:
            tl = t.lower().strip()
            if " " in tl:
                # Frase multi-palabra: comparacion por subcadena (igual que antes)
                return tl in _texto_propio_lc
            # Palabra unica: comparacion exacta contra el set de palabras
            return tl in _palabras_propias
        leak_ajustado = [t for t in leak if not _es_propio(str(t))]
        if leak_ajustado:
            negativas.append("No uses estos términos de otros estilos: " + ", ".join(str(t) for t in leak_ajustado))
    if not negativas:
        return ""
    return "".join(f"- PROHIBIDO: {r}\n" for r in negativas)


def _casting_rule_char(estilo_data: dict[str, Any]) -> str:
    """Reglas de casting para el prompt de personajes.

    Para estilos con especie/tipo (animales, criaturas, cabeza de objeto) incluye
    la regla de coherencia familiar adaptada al tipo. Para estilos humanos usa
    una regla de coherencia visual genérica sin mencionar especie.
    """
    tipo = str((estilo_data or {}).get("tipo_personaje") or "").strip()
    regla_casting = str((estilo_data or {}).get("casting_rule") or "").strip()

    # Tipos con especie o tipo de cuerpo no-humano
    tipos_con_especie = {"antropomorfico", "cabeza_de_objeto", "cabeza_de_fruta",
                         "criatura", "elemento", "robot"}
    coherencia_base = (
        "REGLAS DE COHERENCIA FAMILIAR (estrictas):\n"
        "- Si dos personajes son familia, deben ser de la MISMA especie o tipo y compartir "
        "rasgos visibles heredados: misma base de color, mismo tipo de cabeza o material. "
        "Solo cambian edad, complexión y ropa.\n"
    )
    coherencia_humano = (
        "REGLAS DE COHERENCIA FAMILIAR (estrictas):\n"
        "- Si dos personajes son familia, deben compartir rasgos físicos visibles: "
        "misma base de tono de piel, estructura facial, estilo de ropa. Solo cambian edad y complexión.\n"
    )
    casting_linea = f"- Regla de casting del estilo: {regla_casting}\n" if regla_casting else ""

    if tipo in tipos_con_especie:
        return coherencia_base + casting_linea
    return coherencia_humano + casting_linea


def build_historia_request(
    ficha: dict[str, Any],
    estilo_data: dict[str, Any],
    excluded_angles: list[str],
    modo: str,
    provider: str = "groq",
    version: dict[str, Any] | None = None,
) -> LLMRequest:
    _version = version or {}
    tesis = str(ficha.get("tesis_central") or "Historia viral original")
    hook_texto = str(ficha.get("hook_texto") or "")
    hook_cat = str(ficha.get("hook_categoria") or "conflicto")
    estilo_nombre = estilo_data.get("nombre") or "Estilo elegido"
    estilo_prompt = estilo_data.get("style_prompt") or ""

    # Inferir arco, mecanismo y regla desde la ficha si no vienen explícitos
    estructura = ficha.get("estructura_narrativa") or {}
    arco = str(ficha.get("arco_emocional") or estructura.get("arco_emocional") or estructura.get("planteamiento") or "")
    mecanismo = str(ficha.get("mecanismo_original") or ficha.get("mecanismo") or estructura.get("mecanismo_conflicto") or "")
    regla = str(ficha.get("regla_original") or ficha.get("regla_central") or estructura.get("regla_del_mundo") or "")

    def _linea_pers_hist(p: dict[str, Any]) -> str:
        esp_p = str(p.get("especie") or p.get("especie_o_tipo") or p.get("tipo") or "").strip()
        extras = [
            f"especie={esp_p}" if esp_p else "",
            f"arquetipo={p['arquetipo']}" if p.get("arquetipo") else "",
            f"motivación={p['motivacion_y_miedo']}" if p.get("motivacion_y_miedo") else "",
            f"contraste={p['contraste_visual_rol']}" if p.get("contraste_visual_rol") else "",
            f"rasgo={p['rasgo_memorable']}" if p.get("rasgo_memorable") else "",
        ]
        extras_txt = " | " + "; ".join(x for x in extras if x) if any(extras) else ""
        return (
            f"- {p.get('id','P?')}: {p.get('nombre','')} ({p.get('rol','personaje')}"
            f"{', ' + str(p.get('edad_aparente','')) if p.get('edad_aparente') else ''}): "
            f"{str(p.get('descripcion_visual', p.get('descripcion','')))[:180]}{extras_txt}"
        )

    personajes_resumen = "\n".join(
        _linea_pers_hist(p)
        for p in (ficha.get("personajes") or [])[:6]
    )
    planos_resumen = "\n".join(
        f"- {pl.get('inicio','')}-{pl.get('fin','')}: {str(pl.get('accion',''))[:120]}"
        for pl in (ficha.get("planos") or [])[:10]
    )
    excluidos_txt = (
        "\nNO repitas estos títulos o giros:\n- " + "\n- ".join(excluded_angles)
        if excluded_angles else ""
    )
    modos_def = {
        "remake": "remake: misma historia reconstruida; los eventos clave se conservan en version_1.",
        "segunda_parte": "segunda_parte: continúa justo después del cliffhanger del video anterior; los mismos personajes enfrentan las consecuencias; no repitas lo ya ocurrido.",
        "nueva_historia": "nueva_historia: historia nueva con el mismo reparto y la misma tesis; no reutilices los eventos del video.",
    }
    modo_linea = modos_def.get(modo, f"Modo: {modo}")

    es_segunda_parte = modo == "segunda_parte"

    if modo == "nueva_historia":
        tarea_intro = (
            "Desde una idea original, propones 3 versiones de una misma historia. "
            "Las 3 comparten tesis y reparto; cambian el camino para llegar a la misma tesis."
        )
    elif es_segunda_parte:
        tarea_intro = (
            "El video anterior terminó en un cliffhanger. Propones 3 versiones de lo que pasa a continuación. "
            "Las 3 parten del mismo estado final (mismo cliffhanger, mismos personajes, misma tesis) "
            "y llegan a resoluciones distintas. Ninguna repite eventos ya ocurridos."
        )
    else:
        tarea_intro = (
            "Con los datos del video original, propones 3 versiones de una misma historia. "
            "Las 3 comparten tesis, reparto y arco emocional; cambian el camino para llegar a él."
        )

    idea_original = str(ficha.get("idea_inicial") or ficha.get("premisa_original") or "").strip()[:4500]
    tiene_brief_detallado = (modo == "nueva_historia" and len(idea_original) >= 250)

    if es_segunda_parte:
        angulos_bloque = (
            "ÁNGULOS (para segunda parte — cada versión parte del mismo cliffhanger)\n"
            "- version_1 = Consecuencia directa: el protagonista enfrenta lo que reveló el cliffhanger sin rodeos. "
            "El conflicto escala en la misma dirección; el mecanismo es el objeto o amenaza que apareció al final.\n"
            "- version_2 = Escalada inesperada: el protagonista descubre que el conflicto es mayor de lo que parecía. "
            "Introduce un elemento CONCRETO nuevo (objeto, personaje, lugar) que reencuadra la amenaza.\n"
            "- version_3 = Giro de expectativa: lo que el protagonista (y el espectador) creía sobre el cliffhanger "
            "resulta ser incorrecto. El giro nombra específicamente qué creencia se invierte y por qué.\n"
        )
    elif tiene_brief_detallado:
        angulos_bloque = (
            "ÁNGULOS (el creador dio reglas fijas en su IDEA ORIGINAL: NINGUNA versión puede romper esas reglas fijas)\n"
            "- version_1 = Base fiel (tal cual tu historia): respeta al 100% la premisa, el tono exacto, los ejemplos, el objeto clave, "
            "el perfil de los personajes y las reglas fijas del brief sin añadir giros externos ni suavizar nada. "
            "En 'que_cambia' escribe: 'Ninguno — adaptación fiel directa de tu historia.'\n"
            "- version_2 = Variación (Thriller psicológico): respeta las MISMAS reglas fijas y objeto clave (NO cambies el objeto clave ni inventes castigos morales si el brief los prohíbe), "
            "cambiando escenario, víctimas secundarias y enfocando la tensión psicológica o el desgaste de los personajes.\n"
            "- version_3 = Variación (Sátira ácida / giro situacional): respeta las MISMAS reglas fijas y objeto clave, "
            "cambiando el entorno, las víctimas con contexto claro y cargando el foco hacia el absurdo situacional y humor ácido.\n"
        )
    else:
        angulos_bloque = (
            "ÁNGULOS\n"
            "- version_1 = Base fiel (tal cual tu historia / video): conserva al 100% el mecanismo, regla, tono y secuencia de eventos clave sin inventar giros ajenos.\n"
            "- version_2 = Giro del mecanismo: reemplaza el mecanismo original por otro objeto o acción CONCRETO, con nombre. Conserva la regla.\n"
            "- version_3 = Cambio de regla: conserva el mecanismo, pero invierte o cambia la regla o prueba central. Dices cuál era y cuál es ahora.\n"
        )

    # Bloque de contexto previo para segunda_parte: últimos planos + remate
    if es_segunda_parte:
        _planos_sp = ficha.get("planos") or []
        _ultimos = _planos_sp[-5:] if _planos_sp else []
        _remate_sp = (
            (ficha.get("estructura_narrativa") or {}).get("remate")
            or (ficha.get("estructura_narrativa") or {}).get("desenlace")
            or ""
        )
        # resolver_cliffhanger: fuente única, nunca cae a hook_texto
        _cliffhanger_sp = resolver_cliffhanger(ficha)
        _ultimos_txt = "\n".join(
            f"- {pl.get('inicio','')}-{pl.get('fin','')}: {str(pl.get('accion',''))[:120]}"
            for pl in _ultimos
        ) or "(sin planos previos)"
        contexto_previo_bloque = (
            f"ESTADO FINAL DEL VIDEO ANTERIOR (punto de partida, NO lo repitas):\n"
            f"Últimos eventos:\n{_ultimos_txt}\n"
            + (f"Remate narrativo: {_remate_sp}\n" if _remate_sp else "")
            + (f"Cliffhanger (punto exacto donde empieza esta parte): {_cliffhanger_sp}\n" if _cliffhanger_sp else "")
        )
        eventos_clave_bloque = ""  # ya está en contexto_previo_bloque
    else:
        contexto_previo_bloque = ""
        eventos_clave_bloque = f"Eventos clave del video:\n{planos_resumen}\n"

    duracion_s = int(ficha.get("duracion_s") or 60)
    dur_min_flex = max(20, duracion_s - 10)
    dur_max_flex = duracion_s + 15

    sistema = (
        "Eres un showrunner experto en guiones virales para TikTok en español.\n\n"
        "TAREA\n"
        f"{tarea_intro}\n\n"
        "DEFINICIONES\n"
        "- Mecanismo: el objeto o acción concreta que mueve el conflicto.\n"
        "- Regla: la condición que gobierna el conflicto (quién decide, qué se exige, qué plazo o límite hay).\n"
        "- Arco emocional: el recorrido emocional del protagonista. No cambia en ninguna versión.\n"
        "- Tesis central: se copia EXACTA en las 3 versiones, y cada versión debe demostrarla por un camino distinto.\n\n"
        f"{angulos_bloque}\n"
        "MODOS\n"
        f"- {modo_linea}\n\n"
        f"ESTILO VISUAL\n"
        f"- El estilo cambia CÓMO SE VEN los personajes y el ambiente. NUNCA cambia el conflicto ni el desenlace emocional.\n"
        f"- {_casting_rule_historia(estilo_data)}\n"
        f"{_negative_rules_lineas(estilo_data)}"
        "\n"
        "REGLAS DE CALIDAD\n"
        "- FORMATO VERTICAL 9:16 (1080×1920 px): diseña situaciones cercanas, visuales y legibles en móvil (máximo 2-3 personajes interactuando en cuadro).\n"
        "- CONTRASTE DE PERSONAJES Y VILLANO: si hay antagonista/villano, dale un objetivo opuesto claro, una táctica o trampa concreta y un rasgo de ego o falla que provoque tensión real.\n"
        "- RESPETO DE TONO Y BRIEF: mantén el tono adecuado al estilo visual (sin mutilación ni gore en estilos familiares/estilizados) y conserva los mecanismos psicológicos distintivos de la idea original (vacíos legales, consecuencias acumuladas, ironía). Cuida la concordancia gramatical.\n"
        "- APEGO A LA IDEA Y FIDELIDAD DE REPARTO: las 3 versiones deben respetar el dilema central de la idea original sin desviarse a tramas genéricas, manteniendo exactamente la misma `especie` y `rol` de cada personaje en todas las versiones (nunca intercambies protagonista/antagonista).\n"
        "- COHERENCIA CAUSAL INTERNA: dentro de cada versión, `hook_apertura` → `sinopsis` (planteamiento → giro → remate) → `gancho_final` deben usar exactamente los mismos objetos, reglas y consecuencias de ESA versión, sin mezclar elementos de las otras.\n"
        "- EJE DE TONO NARRATIVO: cada versión debe declarar explícitamente su `tono` (comedia_negra | thriller_psicologico | drama_tenso | satira | aventura). Si la idea sugiere distintos tonos, úsalos para diferenciar las 3 versiones (ej. V1 comedia negra con gags crueles y humor ácido; V2 thriller psicológico con luz fría/tensión creciente; V3 drama tenso/irónico), ajustando `ambientacion`, `hook_apertura` y `sinopsis` a ese tono.\n"
        "- RITMO VIRAL: hook visual y verbal en los primeros 2 segundos, escalada concreta con objetos nombrados y remate con impacto emocional.\n"
        "- Las 3 versiones deben ser claramente distintas: títulos, sinopsis y ganchos sin frases repetidas, y 3 categorías de hook diferentes.\n"
        "- Prohibido el lenguaje genérico: 'un objeto imprevisto', 'una revelación inesperada', 'se invierte la regla'. Nombra el objeto, la regla o la revelación concretos.\n"
        "- La sinopsis cuenta acciones filmables (quién hace qué, con qué objeto), en 3 momentos: planteamiento, giro, remate. Sin instrucciones de cámara. MÍNIMO 70 palabras, MÁXIMO 90 palabras. Cuenta las palabras antes de responder.\n"
        "- gancho_final menciona algo específico de ESTA versión (objeto, personaje o plazo concreto).\n"
        "- Mismos id y nombres de personajes en las 3 versiones. No inventes personajes nuevos salvo que el ángulo lo exija (máximo 1, rol 'nuevo').\n"
        + ("- NO menciones los eventos del video anterior como si fueran nuevos. La historia continúa, no reinicia.\n"
           if es_segunda_parte else "")
        + "- Respeta los límites de palabras. Oraciones completas, sin cortar y sin puntos dobles.\n"
        f"- DURACIÓN FLEXIBLE (estimación rápida): optimiza cada versión para acercarte lo más posible a {duracion_s}s. "
        f"Solo si el ritmo o la claridad realmente necesitan un poco más o menos (rango {dur_min_flex}–{dur_max_flex}s), "
        f"devuelve 'duracion_sugerida_s' (entero) y 'duracion_motivo' (máx 15 palabras). Si {duracion_s}s es adecuado, pon duracion_sugerida_s={duracion_s} y duracion_motivo=''.\n\n"
        "FORMATO\n"
        "Devuelve ÚNICAMENTE JSON válido en UTF-8, sin markdown ni texto antes o después, conservando tildes y signos ¿ ¡.\n"
        "Claves exactas: version_1, version_2, version_3. Cada una con EXACTAMENTE estos campos obligatorios:\n"
        "titulo (máx 8 palabras), angulo (1 frase), que_cambia, como_sirve_a_la_tesis (1 frase), "
        "ambientacion (máx 25 palabras), personajes (array con id/nombre/rol/especie/rasgo_visual≤12palabras/descripcion_completa 30-45 palabras), "
        "sinopsis (MÍNIMO 70 palabras, MÁXIMO 90, 3 momentos obligatorios con objetos nombrados), hook_categoria (conflicto|pregunta_retorica|dato_sorprendente|promesa|demostracion), "
        "hook_apertura (máx 15 palabras), gancho_final (1 frase específica), tesis_central (copia EXACTA), tono (comedia_negra|thriller_psicologico|drama_tenso|satira|aventura)."
        f"{excluidos_txt}"
    )

    instruccion_usuario = str(ficha.get("instruccion_usuario") or "").strip()[:1800]
    instruccion_bloque = (
        f"INSTRUCCIÓN PRIORITARIA DEL CREADOR PARA ESTAS 3 VERSIONES (cúmplela obligatoriamente en V1, V2 y V3):\n"
        f"{instruccion_usuario}\n\n"
        if instruccion_usuario else ""
    )

    idea_bloque = (
        f"IDEA ORIGINAL COMPLETA DEL CREADOR (respeta TODAS sus reglas fijas, tono, perfil del protagonista, ejemplos y restricciones):\n{idea_original}\n\n"
        if (modo == "nueva_historia" and idea_original) else ""
    )

    usuario = (
        f"Modo: {modo}\n"
        f"Duración objetivo del usuario: {duracion_s}s\n"
        f"Estilo visual: {estilo_nombre}\n"
        f"Reglas de aspecto: {estilo_prompt}\n\n"
        + instruccion_bloque
        + idea_bloque
        + f"TESIS CENTRAL (copia exacta en tesis_central de las 3 versiones): {tesis}\n"
        f"Arco emocional del protagonista: {arco if arco else 'Infiere desde los eventos clave'}\n"
        f"Mecanismo original: {mecanismo if mecanismo else 'Infiere desde los eventos clave'}\n"
        f"Regla original: {regla if regla else 'Infiere desde los eventos clave'}\n"
        f"Hook original del video: {hook_texto} (categoría: {hook_cat})\n\n"
        f"Personajes (mismos id en las 3 versiones):\n{personajes_resumen}\n\n"
        + contexto_previo_bloque
        + eventos_clave_bloque
    )

    schema = SCHEMA_3_VERSIONES
    return LLMRequest(
        system=sistema, prompt=usuario,
        step_name="historia", json_schema=schema,
        temperature=0.85, max_output_tokens=4200,
    )


# ---------------------------------------------------------------------------
# PASO 3 -- Desglose
# ---------------------------------------------------------------------------
# PASO 3 -- Desglose: SCHEMA_DESGLOSE importado de pasos_llm (fuente canónica)
# ---------------------------------------------------------------------------


def resolver_cliffhanger(ficha: dict[str, Any]) -> str:
    """Devuelve el cliffhanger fiable del video anterior para usar en segunda_parte.

    Cadena de prioridad (de más a menos específico):
    1. estructura_narrativa.cliffhanger  -- campo explícito de extracción Gemini
    2. estructura_narrativa.remate_visual -- descripción visual del momento final
    3. estructura_narrativa.remate       -- descripción narrativa del final
    4. Acción del último plano           -- lo que ocurre en el último plano extraído
    5. Último diálogo del audio_timeline -- lo que se dice al final
    6. Texto genérico                    -- indica que no se pudo determinar

    Nunca usa hook_texto (inicio del video) ni version.gancho_final (campo de
    la versión nueva, no del video anterior).
    """
    narrativa = ficha.get("estructura_narrativa") or {}

    # 1. Campo explícito de extracción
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
        accion = str(ultimo.get("accion") or ultimo.get("descripcion") or "").strip()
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


# ---------------------------------------------------------------------------


def escenas_esperadas(
    modo: str,
    duracion_s: int,
    planos: list[dict[str, Any]] | None = None,
) -> int:
    """Número de escenas esperadas para el desglose.

    Fuente única de verdad usada tanto por build_desglose_request (prompt)
    como por el validador (num_escenas_esperado).  Así nunca vuelven a
    divergir.

    - nueva_historia / segunda_parte: escenas desde duración (sin video).
    - remake con planos: una escena por plano (máx 36).
    - Sin planos: estimar por duración con escenas de ~6s.
    """
    if modo in ("nueva_historia", "segunda_parte"):
        return max(4, min(36, duracion_s // 6))
    if planos:
        return min(36, len(planos))
    return max(4, min(36, duracion_s // 6))


def build_desglose_request(
    proyecto: dict[str, Any],
    provider: str = "gemini",
    planos_parte: list[dict] | None = None,
    num_parte: int = 1,
    total_partes: int = 1,
) -> LLMRequest:
    """Construye el LLMRequest para el desglose.

    Args:
        proyecto: dict del proyecto con ficha_maestra, version_elegida, etc.
        provider: proveedor LLM destino (afecta max_output_tokens).
        planos_parte: si se pasa, solo se desglosan estos planos (una parte del total).
        num_parte: número de esta parte (1-based), para el prompt de continuidad.
        total_partes: total de partes en que se divide el desglose.
    """
    from telemetry import registrar_evento
    
    # FASE 1: Validar que version_elegida existe y tiene campos críticos
    version = proyecto.get("version_elegida") or {}
    if not version:
        registrar_evento(
            paso="build_desglose_request",
            accion="validar_version",
            datos={"error": "version_elegida vacía", "proyecto_keys": list(proyecto.keys())},
        )
        raise ValueError("build_desglose_request: proyecto sin version_elegida")
    
    campos_criticos = ["sinopsis", "personajes"]
    faltantes = [c for c in campos_criticos if not version.get(c)]
    if faltantes:
        registrar_evento(
            paso="build_desglose_request",
            accion="validar_version",
            datos={
                "advertencia": "version_elegida incompleta",
                "campos_faltantes": faltantes,
                "version_keys": list(version.keys()),
            },
        )
    
    ficha = proyecto.get("ficha_maestra") or {}
    estilo_data = proyecto.get("estilo_data") or {}
    idioma = str(proyecto.get("idioma") or "es-419")
    
    # FASE 1: leer duracion_s de version_elegida (con telemetría)
    duracion_sugerida = version.get("duracion_sugerida_s")
    if duracion_sugerida:
        duracion_s = int(duracion_sugerida)
        registrar_evento(
            paso="build_desglose_request",
            accion="leer_duracion",
            datos={"fuente": "version_elegida.duracion_sugerida_s", "valor": duracion_s},
        )
    else:
        # Fallback: version.duracion_s → ficha.duracion_s → proyecto.duracion_s
        duracion_s = int(
            version.get("duracion_s")
            or ficha.get("duracion_s")
            or proyecto.get("duracion_s")
            or 72
        )
        registrar_evento(
            paso="build_desglose_request",
            accion="leer_duracion",
            datos={"fuente": "fallback", "valor": duracion_s, "advertencia": "sin duracion_sugerida_s"},
        )
    
    modo = str(proyecto.get("modo") or "")
    es_nueva_historia = modo == "nueva_historia"
    es_segunda_parte = modo == "segunda_parte"

    # Escenas:
    # - nueva_historia / segunda_parte: siempre desde duración (escenas nuevas, no del video).
    # - remake con planos_parte (multipart): usar los planos de esta parte.
    # - remake sin multipart: una escena por plano de la ficha (máx 36).
    # - Sin planos: estimar por duración con escenas de 6s.
    planos_ficha = ficha.get("planos") or []
    if es_nueva_historia or es_segunda_parte:
        # Las escenas se crean desde cero; los planos del video no determinan el conteo.
        planos_activos = []
        num_escenas = escenas_esperadas(modo, duracion_s)
    else:
        planos_activos = planos_parte if planos_parte is not None else planos_ficha
        num_escenas = escenas_esperadas(modo, duracion_s, planos_activos)

    # Beats de la ficha expandida: solo para nueva_historia (planos son los beats generados
    # por generar_ficha_desde_idea, no planos de un video real).
    beats_ficha = planos_ficha if es_nueva_historia else []

    # FASE 1: leer campos con telemetría (priorizar version_elegida)
    tesis = str(version.get("tesis_central") or ficha.get("tesis_central") or "Historia viral")
    registrar_evento(
        paso="build_desglose_request",
        accion="leer_campo",
        datos={
            "campo": "tesis_central",
            "fuente": "version" if version.get("tesis_central") else "ficha",
            "valor_len": len(tesis),
        },
    )
    
    sinopsis = str(version.get("sinopsis") or "")
    if not sinopsis:
        registrar_evento(
            paso="build_desglose_request",
            accion="leer_campo",
            datos={"campo": "sinopsis", "advertencia": "version_elegida.sinopsis vacía"},
        )
    
    tono_ver = str(version.get("tono") or "").strip()
    angulo_ver = str(version.get("angulo") or "").strip()
    que_cambia = str(version.get("que_cambia") or "").strip()
    estilo_nombre = estilo_data.get("nombre") or "Estilo elegido"
    estilo_prompt = estilo_data.get("style_prompt") or ""

    # Hook:
    # - nueva_historia: hook_apertura de la versión (ya rescatado por el normalizador).
    # - segunda_parte: gancho_final de la versión elegida (el cliffhanger donde quedó la historia).
    # - remake: hook_texto de la ficha original.
    if es_nueva_historia:
        hook_texto = str(
            version.get("hook_apertura")
            or ficha.get("hook_apertura")
            or ficha.get("hook_texto")
            or ""
        )
        hook_categoria = str(version.get("hook_categoria") or ficha.get("hook_categoria") or "conflicto")
    elif es_segunda_parte:
        # hook_apertura: el hook con el que abre ESTA parte (ya generado por historia)
        # gancho_final: fallback — es el cliffhanger de la parte anterior
        hook_texto = str(
            version.get("hook_apertura")
            or ficha.get("hook_apertura")
            or version.get("gancho_final")
            or ""
        )
        hook_categoria = str(version.get("hook_categoria") or ficha.get("hook_categoria") or "conflicto")
    else:
        hook_texto = str(ficha.get("hook_texto") or version.get("gancho_final") or "")
        hook_categoria = str(ficha.get("hook_categoria") or "conflicto")

    # FASE 1: Personajes con telemetría (detectar de dónde se lee la especie)
    # - nueva_historia / segunda_parte: priorizar version_elegida (trae especies del Paso 2)
    # - remake: preferir ficha (trae especie_o_tipo, character_concept_en)
    personajes_ficha = ficha.get("personajes") or []
    personajes_version = version.get("personajes") or []
    if es_nueva_historia or es_segunda_parte:
        personajes_base = personajes_version if personajes_version else personajes_ficha
        fuente_personajes = "version" if personajes_version else "ficha_fallback"
    else:
        personajes_base = personajes_ficha if personajes_ficha else personajes_version
        fuente_personajes = "ficha" if personajes_ficha else "version_fallback"
    
    # Telemetría: registrar especies leídas
    especies_leidas = [
        {
            "id": p.get("id"),
            "nombre": p.get("nombre"),
            "especie": (
                p.get("especie_o_tipo")
                or p.get("especie")
                or p.get("tipo_personaje")
                or ""
            ),
        }
        for p in personajes_base[:8]
    ]
    registrar_evento(
        paso="build_desglose_request",
        accion="leer_personajes",
        datos={
            "fuente": fuente_personajes,
            "num_personajes": len(personajes_base),
            "especies": especies_leidas,
        },
    )
    
    personajes_txt = "\n".join(
        f"- {p.get('id','P?')}: {p.get('nombre','')} ({p.get('rol','personaje')})"
        f" — tipo: {str(p.get('especie_o_tipo') or p.get('especie') or p.get('tipo_personaje') or p.get('descripcion_visual',''))[:80]}"
        f" — descripción: {str(p.get('descripcion_visual', p.get('character_concept_en', p.get('rasgo_visual',''))))[:200]}"
        + (f" — arquetipo/tics: {p.get('arquetipo','')}; {p.get('tics_o_gestos_clave','')}"
           if (p.get("arquetipo") or p.get("tics_o_gestos_clave")) else "")
        for p in personajes_base[:8]
    )

    # Planos y diálogos del video original (solo relevantes en modo remake)
    planos_txt = "\n".join(
        f"- Plano {pl.get('id','?')} ({pl.get('inicio','')}-{pl.get('fin','')})"
        f" [{','.join(str(x) for x in (pl.get('personajes_en_plano') or []))}]"
        f" encuadre={pl.get('encuadre','')}: {str(pl.get('accion',''))[:120]}"
        for pl in planos_activos
    )
    dialogos_txt = "\n".join(
        f"- [{a.get('inicio','')}-{a.get('fin','')}] {a.get('hablante','')}: "
        f"{str(a.get('dialogo',''))[:120]}"
        for a in (ficha.get("audio_timeline") or [])
    )

    if es_nueva_historia:
        regla_planos = (
            "ESCENAS: crea las escenas desde cero a partir de la sinopsis y la tesis. "
            "No hay video de referencia. Cada escena debe avanzar el conflicto hacia la resolución.\n"
            "DIÁLOGOS: escribe los diálogos desde cero, coherentes con la sinopsis y el estilo."
        )
    elif es_segunda_parte:
        # Construir bloque "ESTO YA PASÓ" con los últimos planos del video anterior
        _planos_ficha_sp = ficha.get("planos") or []
        _ultimos_planos = _planos_ficha_sp[-5:] if _planos_ficha_sp else []
        _remate = (
            (ficha.get("estructura_narrativa") or {}).get("remate")
            or (ficha.get("estructura_narrativa") or {}).get("desenlace")
            or ""
        )
        _ya_ocurrio_lineas = [
            f"  - {pl.get('inicio','')}-{pl.get('fin','')}: {str(pl.get('accion',''))[:100]}"
            for pl in _ultimos_planos
        ]
        _ya_ocurrio_txt = "\n".join(_ya_ocurrio_lineas) if _ya_ocurrio_lineas else "  (ver sinopsis de la versión)"
        _remate_linea = f"\n  Remate del video anterior: {_remate}" if _remate else ""
        # Cliffhanger fiable: nunca cae a hook_texto
        _cliff_desglose = resolver_cliffhanger(ficha)
        regla_planos = (
            "ESCENAS: crea las escenas desde cero. Esta es la CONTINUACIÓN, no una repetición.\n"
            "ESTO YA PASÓ (no repitas, no menciones como nuevo):\n"
            f"{_ya_ocurrio_txt}{_remate_linea}\n"
            f"  Cliffhanger de inicio: {_cliff_desglose}\n"
            "Las nuevas escenas empiezan JUSTO DESPUÉS del último evento listado arriba.\n"
            "DIÁLOGOS: escríbelos desde cero coherentes con la sinopsis de continuación."
        )
    else:
        regla_planos = (
            "PLANOS: si hay planos de referencia, agrúpalos en escenas respetando el orden, "
            "personajes_present y encuadre originales.\n"
            "DIÁLOGOS: copia los textos originales del audio_timeline en los dialogues de cada escena."
        )

    # Continuidad entre partes
    continuidad_sistema = ""
    continuidad_usuario = ""
    if total_partes > 1:
        continuidad_sistema = (
            f"\nEsta es la PARTE {num_parte} de {total_partes}. "
            f"Cada parte debe tener su propio arco completo (apertura, conflicto, resolución). "
            f"La última escena de cada parte termina con un gancho que invite a la siguiente."
        )
        if num_parte > 1:
            # Buscar las últimas 2-3 escenas de la parte anterior para dar contexto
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
                        f"\nCONTINUIDAD: esta es la parte {num_parte} de {total_partes}. "
                        f"El espectador ya vio las partes anteriores.\n\n"
                        f"ÚLTIMAS ESCENAS DE LA PARTE {num_parte - 1}:\n{_resumen_prev}\n\n"
                        f"Comienza esta parte con una escena de reanudación breve que conecte directamente "
                        f"con el final anterior (donde quedó el conflicto). "
                        f"Los personajes y el escenario son los mismos.\n"
                    )
                else:
                    # Fallback si la parte anterior no tiene escenas
                    continuidad_usuario = (
                        f"\nCONTINUIDAD: esta es la parte {num_parte}. "
                        f"El espectador ya vio las partes anteriores. "
                        f"Comienza con una escena de reanudación breve (recuerda dónde quedó el conflicto). "
                        f"Los personajes y el escenario son los mismos que en la parte anterior.\n"
                    )
            else:
                # Fallback si no hay breakdown previo guardado
                continuidad_usuario = (
                    f"\nCONTINUIDAD: esta es la parte {num_parte}. "
                    f"El espectador ya vio las partes anteriores. "
                    f"Comienza con una escena de reanudación breve (recuerda dónde quedó el conflicto). "
                    f"Los personajes y el escenario son los mismos que en la parte anterior.\n"
                )

    negativas_desglose = _negative_rules_lineas(estilo_data)
    sistema = (
        f"Eres un showrunner experto. Genera el desglose escena por escena en {idioma}.\n"
        f"FORMATO FIJO OBLIGATORIO: Vertical 9:16 (1080×1920 px). Escribe acciones pensadas para encuadre móvil "
        f"(personajes próximos en zona segura vertical, sin separaciones horizontales extremas).\n"
        f"Estilo visual: {estilo_nombre}. Reglas: {estilo_prompt}\n"
        + (f"TONO NARRATIVO OBLIGATORIO: {tono_ver}. Modula el ritmo, las expresiones, los gags físicos o la tensión psicológica según este tono — no lo suavices.\n" if tono_ver else "")
        + (f"⚠️ CAMBIO CRÍTICO EN ESTA VERSIÓN (obligatorio en TODAS las escenas): {que_cambia}\n"
           f"Ángulo narrativo: {angulo_ver}\n"
           f"Este cambio debe verse en CADA escena: acciones, diálogos y descripciones deben reflejarlo consistentemente. "
           f"NO uses el mecanismo/regla original que fue reemplazado.\n" if que_cambia else "")
        + f"⚠️ ESPECIES DE PERSONAJES (OBLIGATORIO):\n"
        f"Usa EXACTAMENTE las especies listadas abajo. NO inventes sinónimos ni cambies términos.\n"
        f"Ejemplo: si el personaje es 'delfín', NO escribas 'cetáceo' ni 'pez'. Si es 'pulpo', NO escribas 'cefalópodo'.\n"
        f"Copia la especie TAL CUAL aparece en la lista de personajes.\n\n"
        + negativas_desglose
        + f"⚠️ NÚMERO DE ESCENAS OBLIGATORIO: Debes generar EXACTAMENTE {num_escenas} escenas (tolerancia ±1).\n"
        f"Duración total objetivo: {duracion_s}s. Cada escena debe durar entre 6-8s (ideal 6-7s).\n"
        f"CRÍTICO: NO generes menos de {max(4, num_escenas - 1)} ni más de {min(36, num_escenas + 1)} escenas.\n"
        f"DURACIÓN ESTRICTA: cada 'duration_sec' entre 6 y 8 segundos (ideal 6-7s). "
        f"Solo usa 9-10s si la escena genuinamente necesita más tiempo (diálogo largo, acción compleja). "
        f"La SUMA debe estar entre {duracion_s} y {duracion_s + 10}s.\n"
        f"SUGERENCIA DE DURACIÓN REAL: además de cumplir la suma objetivo ({duracion_s}s), si al escribir los diálogos reales "
        f"notas que el guion respiraría mucho mejor con un ajuste moderado (entre {max(20, duracion_s - 10)}s y {duracion_s + 15}s), "
        f"devuelve opcionalmente 'duracion_sugerida_s' (entero) y 'duracion_motivo' (máx 15 palabras).\n"
        f"PERSONAJES: usa EXACTAMENTE los IDs y nombres dados. "
        f"NO inventes edades ni cambies el tipo visual (usa el campo tipo).\n"
        f"DIÁLOGOS: réplicas habladas naturales, con subtexto, tensión o humor; evita frases robóticas o explicativas.\n"
        f"RESTRICCIÓN DE PALABRAS POR ESCENA: cada escena de {6}s admite ~15 palabras (2.5 palabras/s), "
        f"cada escena de {8}s admite ~20 palabras. Si una escena necesita más diálogo, aumenta 'duration_sec' proporcionalmente. "
        f"NUNCA escribas 25+ palabras en una escena de 6-7s — el audio no cabrá.\n"
        f"ACTUACIÓN FÍSICA: cada escena debe incluir una acción concreta con utilería, gesto o reacción corporal (nunca cabezas parlantes estáticas); el antagonista impone presión física o verbal acorde a su rol.\n"
        f"HOOK: usa el texto y categoría dados; no cambies la categoría ni inventes uno genérico.\n"
        f"{regla_planos}\n"
        + (f"{continuidad_sistema}\n" if continuidad_sistema else "")
        + "Devuelve ÚNICAMENTE JSON válido conforme al schema."
    )

    if es_nueva_historia:
        beats_txt = "\n".join(
            f"- Beat {pl.get('id','?')}: {str(pl.get('accion', pl.get('descripcion', '')))[:120]}"
            for pl in beats_ficha
        )
        beats_bloque = (
            f"Beats de la historia (úsalos como guía de ritmo):\n"
            f"{beats_txt or '(sin beats previos, crea las escenas desde la sinopsis)'}\n\n"
        )
        dialogos_bloque = (
            "Diálogos: escríbelos desde cero coherentes con la sinopsis.\n\n"
        )
    elif es_segunda_parte:
        beats_bloque = ""
        dialogos_bloque = "Diálogos: escríbelos desde cero coherentes con la sinopsis de continuación.\n\n"
    else:
        beats_bloque = (
            f"Planos del video original (cubre los más importantes dentro del objetivo de {duracion_s}s):\n"
            f"{planos_txt or '(sin planos previos, créalos desde la sinopsis)'}\n\n"
        )
        dialogos_bloque = (
            f"Diálogos originales (copia los textos exactos en los dialogues de cada escena):\n"
            f"{dialogos_txt or '(sin audio_timeline)'}\n\n"
        )

    usuario = (
        f"Tesis central: {tesis}\n"
        + (f"⚠️ CAMBIO CRÍTICO: {que_cambia}\n"
           f"Ángulo de esta versión: {angulo_ver}\n\n" if que_cambia else "")
        + f"Sinopsis de la versión elegida: {sinopsis}\n\n"
        f"{continuidad_usuario}"
        f"Personajes (usa exactamente estos IDs, nombres y tipo visual):\n{personajes_txt}\n\n"
        f"Hook de apertura (usa este, categoría={hook_categoria}): {hook_texto}\n\n"
        + beats_bloque
        + dialogos_bloque
        + f"⚠️ IMPORTANTE: Genera el desglose con EXACTAMENTE {num_escenas} escenas (ni más ni menos, tolerancia ±1). "
        f"Cada escena cubre una parte de la historia. Total: {num_escenas} escenas cubriendo toda la historia, "
        f"3 opciones de hook y diálogos para cada escena.\n\n"
        f"EJEMPLO DE ESCENA CORRECTA (SIGUE ESTE FORMATO):\n"
        f"{{\n"
        f'  "id": 1,\n'
        f'  "duration_sec": 7,\n'
        f'  "action": "P1 (delfín) nada en círculos nerviosos mientras observa a P2 (tiburón) acercarse con una sonrisa ladina",\n'
        f'  "characters": [\n'
        f'    {{"id": "P1", "species": "delfín", "action": "nada nervioso"}},\n'
        f'    {{"id": "P2", "species": "tiburón", "action": "se acerca amenazante"}}\n'
        f'  ],\n'
        f'  "dialogues": [\n'
        f'    {{"speaker": "P1", "text": "¿Qué haces aquí?", "emotion": "nervioso"}},\n'
        f'    {{"speaker": "P2", "text": "Vine a cobrar", "emotion": "siniestro"}}\n'
        f'  ]\n'
        f"}}\n\n"
        f"⚠️ NOTA: En el ejemplo, P1 es 'delfín' y P2 es 'tiburón' — copia las especies EXACTAMENTE de la lista de personajes arriba.\n"
        f"Los diálogos suman ~10 palabras (4s a 2.5 palabras/s), cabe perfecto en 7s con acción visual."
    )
    return LLMRequest(
        system=sistema, prompt=usuario,
        step_name="desglose", json_schema=SCHEMA_DESGLOSE,
        temperature=0.65,
        max_output_tokens=4000 if provider == "gemini" else (950 if provider == "groq" else 2500),
    )


# ---------------------------------------------------------------------------
# PASO 4 -- Personajes
# SCHEMA_PERSONAJES importado de pasos_llm (fuente canónica)


def build_personajes_request(
    proyecto: dict[str, Any],
    provider: str = "gemini",
) -> LLMRequest:
    ficha = proyecto.get("ficha_maestra") or {}
    version = proyecto.get("version_elegida") or {}
    breakdown = proyecto.get("breakdown") or {}
    estilo_data = proyecto.get("estilo_data") or {}
    idioma = str(proyecto.get("idioma") or "es-419")

    estilo_nombre = estilo_data.get("nombre") or "Estilo elegido"
    estilo_prompt = estilo_data.get("style_prompt") or ""
    tesis = str(version.get("tesis_central") or ficha.get("tesis_central") or "")
    sinopsis_char = str(version.get("sinopsis") or "").strip()
    ambientacion_char = str(version.get("ambientacion") or "").strip()
    tono_char = str(version.get("tono") or "").strip()

    personajes_base = (
        breakdown.get("characters")
        or version.get("personajes")
        or ficha.get("personajes") or []
    )
    escenas_txt = "\n".join(
        f"- Escena {s.get('id','?')} ({s.get('titulo','')}): {str(s.get('action',''))[:100]}"
        for s in (breakdown.get("scenes") or [])[:10]
    )

    paleta_char = str(estilo_data.get("paleta_sugerida") or "").strip()
    ilum_char = str(estilo_data.get("iluminacion_escena") or "").strip()
    negativas_char = _negative_rules_lineas(estilo_data)

    sistema = (
        f"Eres un Director de Arte y Character Designer para videos cortos con IA ({estilo_nombre}).\n"
        f"FORMATO FIJO VERTICAL 9:16 (1080×1920 px): diseña siluetas, rasgos faciales y detalles de vestuario que se lean con claridad en plano medio móvil.\n"
        f"Genera fichas de personajes precisas y coherentes en {idioma}.\n"
        f"Reglas visuales del estilo: {estilo_prompt}\n"
        + (f"Tono narrativo de la historia: {tono_char}. Modula la expresión base, mirada y vibra de cada personaje acorde a este tono.\n" if tono_char else "")
        + (f"Paleta sugerida del estilo: {paleta_char}\n" if paleta_char else "")
        + (f"Iluminación de referencia: {ilum_char}\n" if ilum_char else "")
        + negativas_char
        + f"{_casting_rule_char(estilo_data)}"
        "ESPECIE Y CONTINUIDAD (estricto):\n"
        "- Respeta EXACTAMENTE la especie/tipo asignada a cada ID en la lista de personajes. PROHIBIDO intercambiar especies entre personajes.\n"
        "DISEÑO CREATIVO POR ROL EN ESTA HISTORIA (obligatorio):\n"
        "- ANTAGONISTA / VILLANO: diséñalo con lenguaje visual de villano memorable adaptado a ESTA historia y al estilo elegido — "
        "silueta más imponente o angular, paleta de contraste dominante o acento oscuro/llamativo, mirada calculada/entrecerrada o sonrisa ladina/arrogante, "
        "postura segura o invasiva, y 1 accesorio o marca simbólica ligada a su trampa o poder en la trama.\n"
        "- PROTAGONISTA: silueta abierta y expresiva, ojos grandes donde se lea vulnerabilidad o determinación, detalle de vestuario/utilería conectado con su conflicto.\n"
        "- SECUNDARIO / NARRADOR: contraste inmediato de estatura, color o textura frente a P1 y P2 para que sea inconfundible en pantalla móvil 9:16.\n"
        "REGLAS DE EXPRESIVIDAD (estrictas):\n"
        "- Cada personaje debe tener una personalidad legible en la cara: expresión concreta "
        "(sonrisa ladina, ceño aburrido, entusiasmo glamoroso), cejas gruesas, ojos grandes y expresivos.\n"
        "- Nada de poses neutras ni caras vacías: el personaje debe verse animado, como de película.\n"
        "Devuelve ÚNICAMENTE JSON válido conforme al schema."
    )
    _instr = str(proyecto.get("regen_instruccion") or "").strip()
    if _instr:
        sistema += (
            "\n\nINSTRUCCIÓN DEL USUARIO (PRIORIDAD MÁXIMA: manda sobre TODAS las reglas "
            "anteriores, incluida la coherencia familiar por defecto y la especie original "
            "del personaje. Puede cambiar la especie, el cuerpo o cualquier rasgo):\n"
            f"{_instr}\n"
        )

    def _linea_char_req(p: dict[str, Any]) -> str:
        base_desc = str(
            p.get("descripcion_completa")
            or p.get("rasgo_visual")
            or p.get("descripcion_visual")
            or ""
        )[:260]
        esp_p = str(p.get("especie") or p.get("especie_o_tipo") or p.get("tipo") or "").strip()
        extras = [
            f"especie={esp_p}" if esp_p else "",
            f"arquetipo={p['arquetipo']}" if p.get("arquetipo") else "",
            f"personalidad={p['personalidad']}" if p.get("personalidad") else "",
            f"motivación/miedo={p['motivacion_y_miedo']}" if p.get("motivacion_y_miedo") else "",
            f"contraste={p['contraste_visual_rol']}" if p.get("contraste_visual_rol") else "",
            f"tics={p['tics_o_gestos_clave']}" if p.get("tics_o_gestos_clave") else "",
            f"rasgo_memorable={p['rasgo_memorable']}" if p.get("rasgo_memorable") else "",
        ]
        extras_txt = " | " + "; ".join(x for x in extras if x) if any(extras) else ""
        return f"- {p.get('id','?')}: {p.get('nombre','')} ({p.get('rol','')}) — {base_desc}{extras_txt}"

    usuario = (
        f"Historia (tesis): {tesis}\n"
        + (f"Sinopsis: {sinopsis_char}\n" if sinopsis_char else "")
        + (f"Ambientación: {ambientacion_char}\n" if ambientacion_char else "")
        + "\nPersonajes a fichar (usa exactamente estos IDs):\n"
        + "\n".join(_linea_char_req(p) for p in personajes_base[:6])
        + f"\n\nEscenas donde aparecen:\n{escenas_txt}\n\n"
        "Genera la ficha completa de cada personaje con paleta_colores específica, expresiones detalladas, "
        "ancla_consistencia (45-70 palabras con materiales, colores, silueta y rasgo único del rol) "
        "y prompt_visual_final listo para generador de imágenes 9:16 (1080×1920)."
    )
    return LLMRequest(
        system=sistema, prompt=usuario,
        step_name="personajes", json_schema=SCHEMA_PERSONAJES,
        temperature=0.60,
        max_output_tokens=950 if provider == "groq" else 3200,  # Groq free: 1000 output/min
    )


# ---------------------------------------------------------------------------
# PASO 7 -- Títulos y Portada
# ---------------------------------------------------------------------------

SCHEMA_TITULOS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "titulo_1":           {"type": "string"},
        "titulo_2":           {"type": "string"},
        "titulo_3":           {"type": "string"},
        "descripcion_portada":{"type": "string"},
        "hashtags":           {"type": "array","items":{"type":"string"}},
    },
    "required": ["titulo_1","titulo_2","titulo_3","descripcion_portada","hashtags"],
}


def build_titulos_request(
    proyecto: dict[str, Any],
    provider: str = "groq",
) -> LLMRequest:
    version = proyecto.get("version_elegida") or {}
    estilo_data = proyecto.get("estilo_data") or {}
    idioma = str(proyecto.get("idioma") or "es-419")

    tesis = str(
        proyecto.get("tesis_editada")
        or version.get("tesis_central")
        or (proyecto.get("ficha_maestra") or {}).get("tesis_central")
        or "Historia viral"
    )
    estilo_nombre = estilo_data.get("nombre") or ""
    sinopsis = str(version.get("sinopsis") or "")[:300]

    sistema = (
        f"Eres un estratega creativo de retención viral para TikTok en {idioma} (formato vertical 9:16, 1080×1920).\n"
        "Genera 3 títulos claramente distintos usando ángulos psicológicos diferentes:\n"
        "- titulo_1: Curiosity gap o pregunta abierta que obligue a quedarse hasta el remate.\n"
        "- titulo_2: Conflicto directo o contraste emocional entre lo esperado y lo que ocurre.\n"
        "- titulo_3: Giro o revelación específica (nombra un detalle concreto de la historia, sin spoiler completo).\n"
        "Genera además `descripcion_portada` (texto corto de alto impacto pensado para leerse sobre miniatura 9:16) y 4-6 hashtags relevantes.\n"
        "Devuelve ÚNICAMENTE JSON válido."
    )
    usuario = (
        f"Estilo visual: {estilo_nombre}\n"
        f"Tesis central: {tesis}\n"
        f"Sinopsis: {sinopsis}\n"
        "Genera los 3 títulos, la descripción de portada y los hashtags."
    )
    return LLMRequest(
        system=sistema, prompt=usuario,
        step_name="titulos", json_schema=SCHEMA_TITULOS,
        temperature=0.75, max_output_tokens=512,
    )

# ---------------------------------------------------------------------------
# PASO 3b -- Revisar desglose por PARCHES (salida corta, sin JSON completo)
# ---------------------------------------------------------------------------

CAMPOS_REVISABLES: tuple[str, ...] = ("titulo", "action", "escenario", "duration_sec")

SCHEMA_REVISAR_PATCHES: dict[str, Any] = {
    "type": "object",
    "properties": {
        "cambios": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "scene_id": {"type": "string"},
                    "campo":    {"type": "string"},
                    "valor":    {"type": "string"},
                    # P3 FIX: Cohere agrega 'dialogues' estructurado; permitirlo como opcional
                    "dialogues": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "speaker": {"type": "string"},
                                "text": {"type": "string"},
                            },
                        },
                    },
                },
                "required": ["scene_id", "campo", "valor"],
                # P3 FIX: Removido additionalProperties: False para tolerar campos extras
            },
        }
    },
    "required": ["cambios"],
}


def build_revisar_desglose_request(
    breakdown_actual: dict[str, Any],
    correcciones: str,
    proyecto: dict[str, Any],
) -> LLMRequest:
    """Petición de revisión que devuelve SOLO parches, no el desglose completo.

    El LLM responde {"cambios": [{scene_id, campo, valor}]} y el código aplica
    los parches sobre el desglose actual. Así la salida mide decenas de tokens
    en lugar de miles: no se corta por techo de tokens ni arrastra respaldo.
    """
    estilo = proyecto.get("estilo_data") or {}
    escenas = breakdown_actual.get("scenes") or []
    indice = "\n".join(
        f"- scene_id={str(s.get('id'))}: titulo={s.get('titulo')!r}"
        for s in escenas
    )
    sistema = (
        "Eres un script supervisor que aplica correcciones puntuales.\n"
        "RESPONDE ÚNICAMENTE con un objeto JSON de parches con esta forma exacta:\n"
        '{"cambios": [{"scene_id": "<id de la escena>", "campo": "<nombre>", "valor": "<texto nuevo>"}]}\n'
        f"CAMPOS PERMITIDOS en 'campo': {', '.join(CAMPOS_REVISABLES)}.\n"
        "REGLA CRÍTICA: incluye un parche solo para lo pedido por el usuario; "
        "lo que no se pide no se toca. 'scene_id' debe ser el id exacto de una "
        "escena del desglose. 'valor' es siempre texto; para duration_sec usa dígitos.\n"
        "Si la corrección no corresponde a ningún campo permitido, devuelve "
        '{"cambios": []}.'
    )
    usuario = (
        f"Estilo visual: {estilo.get('nombre', '')} ({estilo.get('style_prompt') or ''})\n"
        f"Desglose actual en JSON:\n{json.dumps(breakdown_actual, ensure_ascii=False)}\n\n"
        f"Índice de escenas (scene_id -> titulo):\n{indice}\n\n"
        f"Correcciones solicitadas:\n{correcciones.strip()}\n\n"
        "Devuelve solo el objeto de parches."
    )
    return LLMRequest(
        system=sistema, prompt=usuario,
        step_name="revisar_desglose", json_schema=SCHEMA_REVISAR_PATCHES,
        temperature=0.1, max_output_tokens=800,
    )

# ---------------------------------------------------------------------------
# PASO 5 -- Enriquecer escenarios
# SCHEMA_ESCENARIOS_ENRIQUECIDOS importado de pasos_llm (fuente canónica)


def build_escenarios_request(
    escenarios_base: list[dict[str, Any]],
    estilo_data: dict[str, Any] | None,
    idioma: str = "es-419",
    contexto_historia: str = "",
    personajes_fichas: list[dict[str, Any]] | None = None,
    tono: str = "",
) -> LLMRequest:
    est = estilo_data or {}
    estilo_nombre = str(est.get("nombre") or "estilo cinematográfico 3D")
    style_prompt = str(est.get("style_prompt") or "")
    iluminacion = str(est.get("iluminacion_escena") or "")
    paleta = str(est.get("paleta_sugerida") or "")
    riesgos = str(est.get("riesgos") or "")
    negativas = _negative_rules_lineas(est)
    char_by_id = {
        str(p.get("id") or "").upper(): f"{p.get('nombre','')} ({p.get('rol','')})"
        for p in (personajes_fichas or [])
        if p.get("id") and p.get("nombre")
    }

    def _resumen_esc(e: dict[str, Any]) -> str:
        presentes_ids = [str(x).upper() for x in (e.get("characters_present") or [])]
        presentes_txt = ", ".join(char_by_id.get(pid, pid) for pid in presentes_ids)
        partes = [
            f"- {e['id']}: {e.get('nombre', e.get('descripcion', 'sin nombre'))} (planos {e.get('planos_que_lo_usan', '?')})",
        ]
        if presentes_txt:
            partes.append(f"personajes presentes: {presentes_txt}")
        if e.get("encuadre"):
            partes.append(f"encuadre: {e['encuadre']}")
        partes.append(f"acción/lugar: {e.get('descripcion_visual','')}")
        if e.get("capas_profundidad"):
            partes.append(f"capas: {e['capas_profundidad']}")
        if e.get("temperatura_emocional"):
            partes.append(f"temperatura: {e['temperatura_emocional']}")
        return " | ".join(partes)

    resumen_esc = "\n".join(_resumen_esc(e) for e in escenarios_base)
    sistema = (
        f"Eres un director de fotografía y diseñador de producción experto en {estilo_nombre}.\n"
        f"FORMATO FIJO OBLIGATORIO: Vertical 9:16 (1080×1920 px). Diseña la composición pensando en pantalla móvil: "
        f"profundidad en 3 capas (primer plano desenfocado o utilería clave, zona media despejada para los personajes evitando bordes superior/inferior de UI de TikTok, fondo atmosférico).\n"
        f"REGLA DE ORO DE PERSONAJES Y ACCIÓN (ESTRICTA):\n"
        f"- PROHIBIDO inventar, sustituir o añadir personajes o especies que NO estén en la lista 'personajes presentes' de cada escena.\n"
        f"- Si mencionas un personaje en 'descripcion_visual' o 'prompt_visual_final', usa EXCLUSIVAMENTE su nombre, especie, color y vestuario exactos de Paso 4.\n"
        f"- NO cambies ni reemplaces la acción/lugar de la escena; enriquécela respetando quién está presente y qué ocurre.\n"
        f"STORYTELLING AMBIENTAL: el decorado, la luz y las texturas deben amplificar el conflicto emocional de la historia (contraste luz cálida/fría, sombras dramáticas, objetos con intención).\n"
        + (f"TONO NARRATIVO ACTIVO ({tono}): modula luz y atmósfera acorde al tono (en comedia_negra conserva color pero con contraste satírico; en thriller_psicologico oscurece/enfría la luz y refleja desgaste o tensión creciente).\n" if tono else "")
        + f"Reglas visuales del estilo: {style_prompt}\n"
        + (f"Iluminación característica del estilo: {iluminacion}\n" if iluminacion else "")
        + (f"Paleta de color sugerida: {paleta}\n" if paleta else "")
        + (f"Riesgos visuales a evitar: {riesgos}\n" if riesgos else "")
        + negativas
        + f"Enriquece cada escenario con descripción visual vívida, iluminación exacta (key light, rim light, temperatura), textura/atmósfera y elementos clave concretos.\n"
        f"Idioma: {idioma}.\n"
        "Devuelve ÚNICAMENTE JSON válido con el array `escenarios`."
    )
    pers_esc_txt = "\n".join(
        f"- {p.get('id','?')}: {p.get('nombre','')} ({p.get('rol','')}): {str(p.get('ancla_consistencia') or p.get('apariencia') or '')[:220]}"
        for p in (personajes_fichas or [])[:6]
        if p.get("nombre")
    )
    usuario = (
        (f"Contexto de la historia: {contexto_historia}\n\n" if contexto_historia else "")
        + (f"Personajes ya definidos en Paso 4 (RESPETA exactamente su especie, color y aspecto; PROHIBIDO inventar otros):\n{pers_esc_txt}\n\n" if pers_esc_txt else "")
        + f"Escenarios a enriquecer:\n{resumen_esc}\n\n"
        "Para cada escenario genera: descripcion_visual, iluminacion, elementos_clave, prompt_visual_final (listo para generador de imágenes 9:16 1080×1920, sin inventar especies ni personajes)."
    )
    return LLMRequest(
        system=sistema, prompt=usuario,
        step_name="enriquecer_escenarios", json_schema=SCHEMA_ESCENARIOS_ENRIQUECIDOS,
        temperature=0.40, max_output_tokens=3200,
    )


# ---------------------------------------------------------------------------
# PASO 6 -- Enriquecer prompts de animación
# ---------------------------------------------------------------------------

SCHEMA_PROMPTS_ANIMACION: dict[str, Any] = {
    "type": "object",
    "properties": {
        "planos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id":              {"type": "integer"},
                    "prompt_completo": {"type": "string"},
                    "director_notes":  {"type": "string"},
                },
                "required": ["id", "prompt_completo", "director_notes"],
            },
        }
    },
    "required": ["planos"],
}


def build_animacion_request(
    planos: list[dict[str, Any]],
    estilo_data: dict[str, Any] | None,
    idioma: str = "es-419",
    contexto_historia: str = "",
    tono: str = "",
) -> LLMRequest:
    est = estilo_data or {}
    estilo_nombre = str(est.get("nombre") or "animación 3D")
    style_prompt = str(est.get("style_prompt") or "")
    veo_cfg = est.get("veo") or {}
    camera_policy = str(veo_cfg.get("camera_policy") or "")
    iluminacion = str(est.get("iluminacion_escena") or "")
    negativas = _negative_rules_lineas(est)
    resumen_planos = "\n".join(
        f"- Plano {p['id']} ({p.get('duracion_s', 6)}s): {p.get('prompt_completo', '')[:280]}"
        for p in planos
    )
    sistema = (
        f"Eres un director de animación y cámara experto en {estilo_nombre}.\n"
        f"FORMATO FIJO OBLIGATORIO: Vertical 9:16 (1080×1920 px). Mantén la acción centrada, expresiones faciales legibles en móvil y sin cortes por bordes.\n"
        f"Reglas visuales del estilo: {style_prompt}\n"
        + (f"Tono narrativo activo ({tono}): ajusta ritmo de corte, dureza de sombras y micro-expresiones (humor cruel/irónico en comedia_negra; frialdad/tensión en thriller_psicologico).\n" if tono else "")
        + (f"Iluminación base del estilo: {iluminacion}\n" if iluminacion else "")
        + (f"Política de cámara del estilo: {camera_policy}\n" if camera_policy else "")
        + negativas
        + f"Idioma: {idioma}.\n"
        "Para cada plano:\n"
        "- Reescribe `prompt_completo` (75-110 palabras): acción física concreta de manos/postura, micro-expresión facial coherente con el rol (mirada calculadora del villano, tensión o giro del protagonista), profundidad 9:16, luz y continuidad del estilo.\n"
        "- Agrega `director_notes` (1-2 líneas): intención emocional, ritmo de corte y transición visual.\n"
        "Devuelve ÚNICAMENTE JSON válido."
    )
    usuario = (
        (f"Contexto de la historia y personajes: {contexto_historia}\n\n" if contexto_historia else "")
        + f"Planos a enriquecer:\n{resumen_planos}\n\n"
        "Genera prompt_completo mejorado y director_notes para cada plano."
    )
    return LLMRequest(
        system=sistema, prompt=usuario,
        step_name="enriquecer_animacion", json_schema=SCHEMA_PROMPTS_ANIMACION,
        temperature=0.70, max_output_tokens=3500,
    )
