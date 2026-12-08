"""
llm/steps.py -- Prompts, schemas y función de llamada para cada paso del flujo.

Cada función build_*_request() construye el LLMRequest listo para pasar al orquestador.
Los schemas son los mismos que ya usa app_v2.py, centralizados aquí.
"""
from __future__ import annotations

from typing import Any

from llm.types import LLMRequest

# ---------------------------------------------------------------------------
# PASO 2 -- Historia: 3 versiones
# ---------------------------------------------------------------------------

SCHEMA_3_VERSIONES: dict[str, Any] = {
    "type": "object",
    "properties": {
        "version_1": {"$ref": "#/$defs/Version"},
        "version_2": {"$ref": "#/$defs/Version"},
        "version_3": {"$ref": "#/$defs/Version"},
    },
    "required": ["version_1", "version_2", "version_3"],
    "$defs": {
        "Version": {
            "type": "object",
            "properties": {
                "titulo":        {"type": "string"},
                "angulo":        {"type": "string"},
                "personajes":    {"type": "array", "items": {
                    "type": "object",
                    "properties": {
                        "id":                  {"type": "string"},
                        "nombre":              {"type": "string"},
                        "rol":                 {"type": "string"},
                        "rasgo_visual":        {"type": "string"},
                        "descripcion_completa":{"type": "string"},
                    },
                    "required": ["id", "nombre", "rol", "rasgo_visual", "descripcion_completa"],
                }},
                "sinopsis":      {"type": "string"},
                "gancho_final":  {"type": "string"},
                "tesis_central": {"type": "string"},
                "hook_categoria":{"type": "string"},
                "source":        {"type": "string"},
            },
            "required": ["titulo", "angulo", "personajes", "sinopsis", "gancho_final", "tesis_central"],
        }
    },
}

# Schema plano para Groq y Ollama (sin $defs/$ref, compatible con json_object y Ollama 0.6.x)
_VERSION_ITEM: dict[str, Any] = {
    "type": "object",
    "properties": {
        "titulo":        {"type": "string"},
        "angulo":        {"type": "string"},
        "personajes": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "id":                   {"type": "string"},
                "nombre":               {"type": "string"},
                "rol":                  {"type": "string"},
                "rasgo_visual":         {"type": "string"},
                "descripcion_completa": {"type": "string"},
            },
            "required": ["id", "nombre", "rol", "rasgo_visual", "descripcion_completa"],
        }},
        "sinopsis":      {"type": "string"},
        "gancho_final":  {"type": "string"},
        "tesis_central": {"type": "string"},
        "hook_categoria":{"type": "string"},
    },
    "required": ["titulo", "angulo", "personajes", "sinopsis", "gancho_final", "tesis_central"],
}

SCHEMA_3_VERSIONES_GROQ: dict[str, Any] = {
    "type": "object",
    "properties": {
        "version_1": _VERSION_ITEM,
        "version_2": _VERSION_ITEM,
        "version_3": _VERSION_ITEM,
    },
    "required": ["version_1", "version_2", "version_3"],
}


def build_historia_request(
    ficha: dict[str, Any],
    estilo_data: dict[str, Any],
    excluded_angles: list[str],
    modo: str,
    provider: str = "groq",
) -> LLMRequest:
    tesis = str(ficha.get("tesis_central") or "Historia viral original")
    hook = str(ficha.get("hook_texto") or "")
    estilo_nombre = estilo_data.get("nombre") or "Estilo elegido"
    estilo_prompt = estilo_data.get("style_prompt") or ""

    personajes_resumen = "\n".join(
        f"- {p.get('id','P?')}: {p.get('nombre','')} ({p.get('rol','personaje')}): "
        f"{str(p.get('descripcion_visual', p.get('descripcion','')))[:160]}"
        for p in (ficha.get("personajes") or [])[:6]
    )
    planos_resumen = "\n".join(
        f"- {pl.get('inicio','')}-{pl.get('fin','')}: {str(pl.get('accion',''))[:120]}"
        for pl in (ficha.get("planos") or [])[:8]
    )
    excluidos_txt = (
        "\nNO repitas estos títulos o giros:\n- " + "\n- ".join(excluded_angles)
        if excluded_angles else ""
    )
    modo_nota = {
        "remake": (
            "REGLA ABSOLUTA: La historia emocional del video permanece INTACTA. "
            "El estilo solo cambia el ASPECTO de los personajes y escenarios."
        ),
        "segunda_parte": "Continúa la historia DESPUÉS de los eventos del video. Mismos personajes, mismo aspecto en el estilo elegido.",
        "nueva_historia": "Desarrolla una historia original inspirada en la tesis y el hook.",
    }.get(modo, "Adapta el aspecto visual al estilo elegido sin cambiar la trama.")

    sistema = (
        "Eres un showrunner experto en guiones virales para TikTok en español.\n"
        "Devuelve ÚNICAMENTE un objeto JSON con exactamente estas claves: version_1, version_2, version_3.\n"
        "Cada clave es un OBJETO con estos campos OBLIGATORIOS:\n"
        "  - titulo: string (título del video, máx 8 palabras)\n"
        "  - angulo: string (el ángulo narrativo, 1 frase corta)\n"
        "  - personajes: array de OBJETOS, cada uno con id, nombre, rol, rasgo_visual, descripcion_completa\n"
        "  - sinopsis: string (resumen de la historia, MÁXIMO 60 PALABRAS)\n"
        "  - gancho_final: string (el gancho emocional, 1 frase)\n"
        "  - tesis_central: string (copia EXACTA de la tesis que se te dará)\n"
        "Ángulos: version_1=Adaptación fiel/dramática | version_2=Giro del mecanismo | version_3=Cambio de regla.\n"
        "REGLA: el estilo visual cambia CÓMO SE VEN los personajes, NUNCA la historia emocional."
        f"{excluidos_txt}"
    )
    usuario = (
        f"Instrucción de modo: {modo_nota}\n\n"
        f"Estilo visual: {estilo_nombre}\nReglas de aspecto: {estilo_prompt}\n\n"
        f"TESIS CENTRAL (copia exacta en campo tesis_central de las 3 versiones): {tesis}\n"
        f"Hook de gancho_final: {hook}\n\n"
        f"Personajes (incluye sus objetos en el array personajes):\n{personajes_resumen}\n\n"
        f"Eventos clave del video:\n{planos_resumen}\n\n"
        'Responde con JSON: {{"version_1": {{"titulo": "...", "angulo": "...", '
        '"personajes": [{{"id": "P1", "nombre": "...", "rol": "protagonista", '
        '"rasgo_visual": "...", "descripcion_completa": "..."}}], '
        '"sinopsis": "...(máx 60 palabras)...", "gancho_final": "...", "tesis_central": "..."}}, '
        '"version_2": {{...}}, "version_3": {{...}}}}'
    )
    # Groq usa schema simplificado (json_object); Gemini usa schema completo
    schema = SCHEMA_3_VERSIONES if provider == "gemini" else SCHEMA_3_VERSIONES_GROQ
    return LLMRequest(
        system=sistema, prompt=usuario,
        step_name="historia", json_schema=schema,
        temperature=0.7, max_output_tokens=900,  # Groq free tier: 1000 output/min
    )


# ---------------------------------------------------------------------------
# PASO 3 -- Desglose
# ---------------------------------------------------------------------------

SCHEMA_DESGLOSE: dict[str, Any] = {
    "type": "object",
    "properties": {
        "characters": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "id":            {"type": "string"},
                "nombre":        {"type": "string"},
                "rasgo":         {"type": "string"},
                "rol":           {"type": "string"},
                "edad_aparente": {"type": "string"},
            },
            "required": ["id","nombre","rasgo","rol","edad_aparente"],
        }},
        "hooks": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "id":            {"type": "string"},
                "categoria":     {"type": "string"},
                "texto_preview": {"type": "string"},
                "dialogues": {"type": "array", "items": {"type": "object", "properties": {"character_id": {"type": "string"}, "text": {"type": "string"}}, "required": ["character_id", "text"]}},
            },
            "required": ["id","categoria","texto_preview","dialogues"],
        }},
        "scenes": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "id":                 {"type": "integer"},
                "titulo":             {"type": "string"},
                "duration_sec":       {"type": "integer"},
                "characters_present": {"type": "array","items":{"type":"string"}},
                "action":             {"type": "string"},
                "encuadre":           {"type": "string"},
                "escenario":          {"type": "string"},
                "has_cta":            {"type": "boolean"},
                "dialogues":          {"type": "array","items":{
                    "type":"object",
                    "properties":{
                        "character_id":{"type":"string"},
                        "text":{"type":"string"},
                        "emocion":{"type":"string"},
                    },
                    "required":["character_id","text"],
                }},
            },
            "required": ["id","titulo","duration_sec","characters_present","action","dialogues","has_cta"],
        }},
        "selected_hook_id": {"type": "string"},
        "total_seconds":    {"type": "integer"},
    },
    "required": ["characters","hooks","scenes","selected_hook_id","total_seconds"],
}


def build_desglose_request(
    proyecto: dict[str, Any],
    provider: str = "gemini",
) -> LLMRequest:
    version = proyecto.get("version_elegida") or {}
    ficha = proyecto.get("ficha_maestra") or {}
    estilo_data = proyecto.get("estilo_data") or {}
    idioma = str(proyecto.get("idioma") or "es-419")
    duracion_s = int(proyecto.get("duracion_s") or 72)
    num_escenas = max(4, min(12, duracion_s // 8))

    tesis = str(version.get("tesis_central") or ficha.get("tesis_central") or "Historia viral")
    sinopsis = str(version.get("sinopsis") or "")
    personajes_version = version.get("personajes") or ficha.get("personajes") or []
    estilo_nombre = estilo_data.get("nombre") or "Estilo elegido"
    estilo_prompt = estilo_data.get("style_prompt") or ""
    hook_texto = str(ficha.get("hook_texto") or version.get("gancho_final") or "")

    personajes_txt = "\n".join(
        f"- {p.get('id','P?')}: {p.get('nombre','')} ({p.get('rol','personaje')}): "
        f"{str(p.get('descripcion_completa', p.get('rasgo_visual', p.get('descripcion_visual',''))))[:200]}"
        for p in personajes_version[:6]
    )
    planos_txt = "\n".join(
        f"- Plano {pl.get('id','?')} ({pl.get('inicio','')}-{pl.get('fin','')}): "
        f"{str(pl.get('accion',''))[:120]}"
        for pl in (ficha.get("planos") or [])[:14]
    )
    dialogos_txt = "\n".join(
        f"- [{a.get('timestamp','')}] {a.get('hablante','')}: {str(a.get('dialogo',''))[:100]}"
        for a in (ficha.get("audio_timeline") or [])[:20]
    )

    sistema = (
        f"Eres un showrunner experto. Genera el desglose escena por escena en {idioma}.\n"
        f"Estilo visual: {estilo_nombre}. Reglas: {estilo_prompt}\n"
        f"Duración total objetivo: {duracion_s}s. Número de escenas: {num_escenas}.\n"
        "Devuelve ÚNICAMENTE JSON válido conforme al schema."
    )
    usuario = (
        f"Tesis central: {tesis}\n"
        f"Sinopsis de la versión elegida: {sinopsis}\n\n"
        f"Personajes (usa exactamente estos IDs y nombres):\n{personajes_txt}\n\n"
        f"Hook de apertura: {hook_texto}\n\n"
        f"Planos del video original (guía de ritmo):\n{planos_txt}\n\n"
        f"Diálogos originales (adapta al estilo, no copies literalmente):\n{dialogos_txt}\n\n"
        f"Genera el desglose completo con {num_escenas} escenas, 3 opciones de hook y diálogos para cada escena."
    )
    return LLMRequest(
        system=sistema, prompt=usuario,
        step_name="desglose", json_schema=SCHEMA_DESGLOSE,
        temperature=0.35,
        max_output_tokens=950 if provider == "groq" else 2500,  # Groq free: 1000 output/min
    )


# ---------------------------------------------------------------------------
# PASO 4 -- Personajes
# ---------------------------------------------------------------------------

SCHEMA_PERSONAJES: dict[str, Any] = {
    "type": "object",
    "properties": {
        "personajes": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "id":                  {"type": "string"},
                "nombre":              {"type": "string"},
                "rol":                 {"type": "string"},
                "edad_aparente":       {"type": "string"},
                "resumen_narrativo":   {"type": "string"},
                "apariencia":          {"type": "string"},
                "vestuario":           {"type": "string"},
                "expresiones":         {"type": "string"},
                "ancla_consistencia":  {"type": "string"},
                "prompt_visual_final": {"type": "string"},
                "paleta_colores":      {"type": "string"},
                "nota_coherencia_grupal": {"type": "string"},
                "reglas_continuidad":  {"type": "array","items":{"type":"string"}},
            },
            "required": ["id","nombre","rol","ancla_consistencia","prompt_visual_final"],
        }}
    },
    "required": ["personajes"],
}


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

    personajes_base = (
        breakdown.get("characters")
        or version.get("personajes")
        or ficha.get("personajes") or []
    )
    escenas_txt = "\n".join(
        f"- Escena {s.get('id','?')} ({s.get('titulo','')}): {str(s.get('action',''))[:100]}"
        for s in (breakdown.get("scenes") or [])[:10]
    )

    sistema = (
        f"Eres un Director de Arte y Character Designer para videos cortos con IA ({estilo_nombre}).\n"
        f"Genera fichas de personajes precisas y coherentes en {idioma}.\n"
        f"Reglas visuales del estilo: {estilo_prompt}\n"
        "Devuelve ÚNICAMENTE JSON válido conforme al schema."
    )
    usuario = (
        f"Historia: {tesis}\n\n"
        f"Personajes a fichar (usa exactamente estos IDs):\n"
        + "\n".join(
            f"- {p.get('id','?')}: {p.get('nombre','')} ({p.get('rol','')}) — "
            f"{str(p.get('descripcion_completa', p.get('rasgo_visual', p.get('descripcion_visual',''))))[:200]}"
            for p in personajes_base[:6]
        )
        + f"\n\nEscenas donde aparecen:\n{escenas_txt}\n\n"
        "Genera la ficha completa de cada personaje con ancla_consistencia (35-60 palabras) "
        "y prompt_visual_final listo para generador de imágenes."
    )
    return LLMRequest(
        system=sistema, prompt=usuario,
        step_name="personajes", json_schema=SCHEMA_PERSONAJES,
        temperature=0.3,
        max_output_tokens=950 if provider == "groq" else 2000,  # Groq free: 1000 output/min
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
        f"Eres un especialista en títulos virales y retención para TikTok en {idioma}.\n"
        "Genera 3 títulos distintos, una descripción de portada llamativa y 4-6 hashtags.\n"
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
        temperature=0.4, max_output_tokens=512,
    )
