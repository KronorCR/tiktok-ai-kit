"""
produccion.py -- Lógica de backend de los Pasos 6-8 (Animación, Títulos, Kit).
Extraído de app_v2.py en Fase 5. No importa streamlit.
"""
from __future__ import annotations

import io
import json
import time
import zipfile
from typing import Any, Callable, Optional

from constants import (
    OLLAMA_MODEL_MAIN, OLLAMA_MAX_RETRIES, OLLAMA_KEEPALIVE_S,
)
from historia import _ollama_chat_con_timeout

SCHEMA_PROMPTS_ANIMACION: dict[str, Any] = {

    "type": "object",

    "properties": {

        "planos": {

            "type": "array",

            "items": {

                "type": "object",

                "properties": {

                    "id": {"type": "integer"},

                    "prompt_completo": {"type": "string"},

                    "director_notes": {"type": "string"},

                },

                "required": ["id", "prompt_completo", "director_notes"],

            },

        }

    },

    "required": ["planos"],

}


def enriquecer_prompts_animacion_ollama(

    planos: list[dict[str, Any]],

    estilo_data: Optional[dict[str, Any]],

    idioma: str = "es-419",

    chat_fn: Optional[Callable[..., Any]] = None,

) -> list[dict[str, Any]]:

    """

    Enriquece los prompts de animación con Ollama: añade notas de dirección,

    mejora la descripción visual y refina el prompt para generadores de imagen.

    """

    if chat_fn is None:

        from llm import orchestrator as _orch

        from llm.steps import build_animacion_request as _build

        _req = _build(planos, estilo_data, idioma)

        _resp = _orch.call("enriquecer_animacion", _req, ficha={})

        if not (isinstance(_resp.parsed_json, dict) and _resp.parsed_json.get("planos")):

            raise RuntimeError(f"Orquestador no devolvió planos de animación válidos: {_resp.parsed_json!r}")

        planos_llm = _resp.parsed_json["planos"]

        id_map = {str(p["id"]): p for p in planos}

        resultado = list(planos)

        for pl_llm in planos_llm:

            pid = str(pl_llm.get("id")) if pl_llm.get("id") is not None else ""

            if pid in id_map:

                idx = next(i for i, p in enumerate(resultado) if str(p["id"]) == pid)

                if pl_llm.get("prompt_completo"):

                    resultado[idx]["prompt_completo"] = str(pl_llm["prompt_completo"])

                if pl_llm.get("director_notes"):

                    resultado[idx]["director_notes"] = str(pl_llm["director_notes"])

        return resultado

    estilo_nombre = str((estilo_data or {}).get("nombre") or "animación 3D")

    style_prompt = str((estilo_data or {}).get("style_prompt") or "")

    resumen_planos = "\n".join(

        f"- Plano {p['id']} ({p.get('duracion_s',6)}s): {p.get('prompt_completo','')[:200]}"

        for p in planos

    )

    sistema = (

        f"Eres un director de animación experto en {estilo_nombre}.\n"

        f"Reglas visuales del estilo: {style_prompt}\n"

        f"Idioma: {idioma}.\n"

        "Para cada plano:\n"

        "1. Reescribe `prompt_completo` como un prompt de imagen profesional (60-100 palabras): personajes con sus anclas visuales, escenario exacto, acción, encuadre, iluminación, estilo.\n"

        "2. Agrega `director_notes`: 1-2 líneas de instrucción para el animador (movimiento de cámara, transición, énfasis emocional).\n"

        "Devuelve ÚNICAMENTE JSON válido."

    )

    usuario = (

        f"Planos a enriquecer:\n{resumen_planos}\n\n"

        "Genera el `prompt_completo` mejorado y las `director_notes` para cada plano."

    )

    kwargs: dict[str, Any] = {

        "model": OLLAMA_MODEL_MAIN,

        "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],

        "format": SCHEMA_PROMPTS_ANIMACION,

        "options": {"temperature": 0.3},

        "keep_alive": OLLAMA_KEEPALIVE_S,

    }

    ultimo_error: Optional[Exception] = None

    for intento in range(1, OLLAMA_MAX_RETRIES + 1):

        try:

            resp = chat_fn(**kwargs) if chat_fn is not None else _ollama_chat_con_timeout(kwargs)

            contenido = resp["message"]["content"] if isinstance(resp, dict) else resp.message.content

            crudo = json.loads(contenido)

            planos_llm = crudo.get("planos") or []

            id_map = {str(p["id"]): p for p in planos}

            resultado = list(planos)  # copia con todos los datos base

            for pl_llm in planos_llm:

                pid = str(pl_llm.get("id")) if pl_llm.get("id") is not None else ""

                if pid in id_map:

                    idx = next(i for i, p in enumerate(resultado) if str(p["id"]) == pid)

                    if pl_llm.get("prompt_completo"):

                        resultado[idx]["prompt_completo"] = str(pl_llm["prompt_completo"])

                    if pl_llm.get("director_notes"):

                        resultado[idx]["director_notes"] = str(pl_llm["director_notes"])

            return resultado

        except Exception as exc:  # noqa: BLE001

            ultimo_error = exc

            if intento < OLLAMA_MAX_RETRIES:

                time.sleep(0.5)

    raise RuntimeError(f"No se pudieron enriquecer los prompts de animación con Ollama: {ultimo_error}")


def ensamblar_prompt_plano(

    escena: dict[str, Any],

    personajes_completos: list[dict[str, Any]],

    escenarios: list[dict[str, Any]],

    estilo_data: Optional[dict[str, Any]],

) -> str:

    """Ensambla el prompt completo de un plano a partir de anclas, escenario, acción, encuadre y estilo."""

    anclas = [

        str(p.get("ancla_consistencia") or "").strip()

        for p in personajes_completos

        if p.get("id") in (escena.get("characters_present") or [])

    ]

    esc_nombre = str(escena.get("escenario") or "").strip().lower()

    escenario_match = (

        next(

            (

                e

                for e in escenarios

                if esc_nombre in str(e.get("nombre") or "").lower()

                or str(e.get("nombre") or "").lower() in esc_nombre

            ),

            None,

        )

        if esc_nombre

        else None

    )

    desc_escenario = (

        str(escenario_match.get("descripcion_visual") or "").strip()

        if escenario_match is not None

        else str(escena.get("escenario") or "").strip()

    )

    partes = anclas + [

        desc_escenario,

        str(escena.get("action") or "").strip(),

        str(escena.get("encuadre") or "").strip(),

        str((estilo_data or {}).get("style_prompt") or "").strip(),

    ]

    return "\n\n".join(p.strip() for p in partes if p and p.strip())


def construir_planos_con_prompts(proyecto: dict[str, Any]) -> list[dict[str, Any]]:

    """Construye la lista de planos listos para revisión/animación (sin llamar a Ollama)."""

    scenes = (proyecto.get("breakdown") or {}).get("scenes") or []

    personajes = proyecto.get("personajes_completos") or []

    escenarios = proyecto.get("escenarios") or []

    estilo_data = proyecto.get("estilo_data") or {}

    return [

        {

            "id": s["id"],

            "titulo": s.get("titulo", ""),

            "prompt_completo": ensamblar_prompt_plano(s, personajes, escenarios, estilo_data),

            "duracion_s": s.get("duration_sec", 6),

            "estado": "pendiente",

            "characters_present": s.get("characters_present", []),

            "escenario": s.get("escenario", ""),

            "encuadre": s.get("encuadre", ""),

        }

        for s in scenes

    ]


SCHEMA_TITULOS: dict[str, Any] = {

    "type": "object",

    "properties": {

        "titulo_1": {"type": "string"},

        "titulo_2": {"type": "string"},

        "titulo_3": {"type": "string"},

        "descripcion_portada": {"type": "string"},

        "hashtags": {"type": "array", "items": {"type": "string"}},

    },

    "required": ["titulo_1", "titulo_2", "titulo_3", "descripcion_portada", "hashtags"],

}


def generar_titulos_ollama(

    proyecto: dict[str, Any],

    chat_fn: Optional[Callable[..., Any]] = None,

) -> dict[str, Any]:

    """Genera títulos y portada vía orquestador LLM (Groq -> Gemini -> Ollama)."""

    if chat_fn is None:

        from llm import orchestrator as _orch

        from llm.steps import build_titulos_request as _build

        _req = _build(proyecto, provider="groq")

        _resp = _orch.call("titulos", _req, ficha=proyecto.get("ficha_maestra") or {})

        if not (isinstance(_resp.parsed_json, dict) and _resp.parsed_json.get("titulo_1")):

            raise RuntimeError(f"Orquestador no devolvió títulos válidos: {_resp.parsed_json!r}")

        raw = _resp.parsed_json

        hashtags = [

            h if str(h).startswith("#") else f"#{str(h).strip()}"

            for h in (raw.get("hashtags") or []) if str(h).strip()

        ]

        return {

            "titulo_1": str(raw.get("titulo_1") or "").strip(),

            "titulo_2": str(raw.get("titulo_2") or "").strip(),

            "titulo_3": str(raw.get("titulo_3") or "").strip(),

            "descripcion_portada": str(raw.get("descripcion_portada") or "").strip(),

            "hashtags": hashtags or ["#tiktok", "#historia", "#viral"],

        }

    """Genera 3 títulos virales, descripción de portada y hashtags con `qwen3:4b`."""

    version = proyecto.get("version_elegida") or {}

    tesis = str(

        proyecto.get("tesis_editada")

        or version.get("tesis_central")

        or (proyecto.get("ficha_maestra") or {}).get("tesis_central")

        or "Historia viral para TikTok"

    )

    estilo_nombre = str((proyecto.get("estilo_data") or {}).get("nombre") or proyecto.get("estilo_id") or "")

    idioma = str(proyecto.get("idioma") or "es-419")

    sistema = (

        "Eres un especialista en títulos virales y retención para TikTok.\n"

        f"Genera 3 opciones de título distintas, una descripción de portada llamativa y 4-6 hashtags en {idioma}.\n"

        "Devuelve ÚNICAMENTE un JSON válido con `titulo_1`, `titulo_2`, `titulo_3`, `descripcion_portada` y `hashtags`."

    )

    usuario = (

        f"Idioma: {idioma}\n"

        f"Estilo visual: {estilo_nombre}\n"

        f"Tesis central: {tesis}\n"

        f"Sinopsis: {version.get('sinopsis', '')}\n"

        "Genera los 3 títulos, la descripción de portada y los hashtags."

    )

    mensajes = [

        {"role": "system", "content": sistema},

        {"role": "user", "content": usuario},

    ]

    ultimo_error: Optional[Exception] = None

    for intento in range(1, OLLAMA_MAX_RETRIES + 1):

        kwargs = {

            "model": OLLAMA_MODEL_MAIN,

            "messages": mensajes,

            "format": SCHEMA_TITULOS,

            "options": {"temperature": 0.4},

            "keep_alive": OLLAMA_KEEPALIVE_S,

        }

        try:

            resp = chat_fn(**kwargs) if chat_fn is not None else _ollama_chat_con_timeout(kwargs)

            contenido = (

                resp["message"]["content"]

                if isinstance(resp, dict)

                else resp.message.content

            )

            crudo = json.loads(contenido)

            if not isinstance(crudo, dict):

                raise ValueError("La respuesta de títulos no es un objeto JSON.")

            hashtags = [

                h if str(h).startswith("#") else f"#{str(h).strip()}"

                for h in (crudo.get("hashtags") or [])

                if str(h).strip()

            ]

            return {

                "titulo_1": str(crudo.get("titulo_1") or tesis[:80]).strip(),

                "titulo_2": str(crudo.get("titulo_2") or f"?Qué pasí con {tesis[:50]}?").strip(),

                "titulo_3": str(crudo.get("titulo_3") or f"No creerás esto: {tesis[:50]}").strip(),

                "descripcion_portada": str(crudo.get("descripcion_portada") or "").strip(),

                "hashtags": hashtags or ["#tiktok", "#historia", "#viral"],

            }

        except Exception as exc:  # noqa: BLE001

            ultimo_error = exc

            if intento < OLLAMA_MAX_RETRIES:

                time.sleep(0.5)

    raise RuntimeError(f"No se pudieron generar los títulos con Ollama: {ultimo_error}")


def generar_guion_md(proyecto: dict[str, Any]) -> str:

    """Genera el archivo `guion.md` completo con escenas, acciones y diálogos."""

    titulo = proyecto.get("titulo_elegido") or "Guion"

    duracion_default = (proyecto.get("breakdown") or {}).get("total_seconds", 72)

    lineas = [

        f"# {titulo}\n",

        f"**Estilo:** {proyecto.get('estilo_id', '')}  ",

        f"**Duración:** {proyecto.get('duracion_s', duracion_default)}s  ",

        f"**Idioma:** {proyecto.get('idioma', 'es-419')}\n",

        "---\n",

        f"**Tesis:** {(proyecto.get('version_elegida') or {}).get('tesis_central', '')}\n",

    ]

    for escena in (proyecto.get("breakdown") or {}).get("scenes", []):

        lineas.append(

            f"\n## ESCENA {escena['id']} · {escena.get('titulo', '')} ({escena.get('duration_sec', 0)}s)"

        )

        lineas.append(f"*{escena.get('action', '')}*\n")

        for d in escena.get("dialogues", []):

            lineas.append(f"**{d['character_id']}:** {d['text']}\n")

    return "\n".join(lineas)


def generar_zip_kit(proyecto: dict[str, Any]) -> io.BytesIO:

    """Empaqueta los 5 archivos del kit de producción en un ZIP en memoria."""

    buf = io.BytesIO()

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:

        zf.writestr("guion.md", generar_guion_md(proyecto))

        zf.writestr(

            "personajes.json",

            json.dumps(proyecto.get("personajes_completos", []), ensure_ascii=False, indent=2),

        )

        zf.writestr(

            "escenarios.json",

            json.dumps(proyecto.get("escenarios", []), ensure_ascii=False, indent=2),

        )

        zf.writestr(

            "planos.json",

            json.dumps(proyecto.get("planos_con_prompts", []), ensure_ascii=False, indent=2),

        )

        zf.writestr(

            "metadata.json",

            json.dumps(

                {

                    "titulo": proyecto.get("titulo_elegido", ""),

                    "descripcion_portada": proyecto.get("descripcion_portada", ""),

                    "hashtags": proyecto.get("hashtags", []),

                    "estilo": proyecto.get("estilo_id", ""),

                    "duracion_s": proyecto.get("duracion_s", 72),

                    "idioma": proyecto.get("idioma", "es-419"),

                    "session_id": proyecto.get("session_id", ""),

                },

                ensure_ascii=False,

                indent=2,

            ),

        )

    buf.seek(0)

    return buf
