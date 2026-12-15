"""
produccion.py -- Lógica de backend de los Pasos 6-8 (Animación, Títulos, Kit).
Extraído de app_v2.py en Fase 5. No importa streamlit.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable, Optional, Union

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

    contexto_historia: str = "",

    tono: str = "",

) -> list[dict[str, Any]]:

    """

    Enriquece los prompts de animación con Ollama: añade notas de dirección,

    mejora la descripción visual y refina el prompt para generadores de imagen.

    """

    if chat_fn is None:

        from llm import orchestrator as _orch

        from llm.steps import build_animacion_request as _build

        _req = _build(planos, estilo_data, idioma, contexto_historia=contexto_historia, tono=tono)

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

                    resultado[idx]["prompt_completo"] = _deduplicar_bloques_prompt(str(pl_llm["prompt_completo"]))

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


def _deduplicar_bloques_prompt(texto: str) -> str:
    """Elimina bloques STYLE, AVOID o formato 9:16 duplicados manteniendo el orden."""
    partes = [p.strip() for p in str(texto or "").split("\n\n") if p.strip()]
    vistos: set[str] = set()
    limpias: list[str] = []
    vio_style = False
    vio_avoid = False
    for bloque in partes:
        if bloque.startswith("STYLE\n"):
            if vio_style:
                continue
            vio_style = True
        elif bloque.startswith("AVOID\n"):
            if vio_avoid:
                continue
            vio_avoid = True
        clave = bloque.lower()
        if clave in vistos:
            continue
        vistos.add(clave)
        limpias.append(bloque)
    return "\n\n".join(limpias)


def ensamblar_prompt_plano(

    escena: dict[str, Any],

    personajes_completos: list[dict[str, Any]],

    escenarios: list[dict[str, Any]],

    estilo_data: Optional[dict[str, Any]],

) -> str:

    """Ensambla el prompt completo de un plano con estructura etiquetada."""

    ed = estilo_data or {}

    # --- CHARACTER REFS: anclas de los personajes presentes ---
    presentes_ids = [str(x) for x in (escena.get("characters_present") or [])]
    anclas: list[str] = []
    nombres_presentes: list[str] = []
    for p in personajes_completos:
        if str(p.get("id") or "") in presentes_ids:
            ancla = str(p.get("ancla_consistencia") or "").strip()
            nombre = str(p.get("nombre") or p.get("id") or "").strip()
            if ancla:
                anclas.append(f"{nombre}: {ancla}")
            nombres_presentes.append(nombre)

    # --- PLACE: escenario de esta escena ---
    esc_nombre = str(escena.get("escenario") or "").strip()
    escenario_match = next(
        (e for e in escenarios
         if str(e.get("escena_id") or "") == str(escena.get("id") or "")
         or esc_nombre.lower() in str(e.get("nombre") or "").lower()
         or str(e.get("lugar_base") or "").lower() == esc_nombre.lower()),
        None,
    ) if esc_nombre else None
    place = str(escenario_match.get("lugar_base") or escenario_match.get("nombre") or "") if escenario_match else esc_nombre

    # --- ACTION: qué ocurre ---
    action = str(escena.get("action") or "").strip()

    # --- DIALOGUE: líneas de esta escena ---
    dialogues = escena.get("dialogues") or []
    dialog_lines: list[str] = []
    char_map = {str(p.get("id") or ""): str(p.get("nombre") or p.get("id") or "") for p in personajes_completos}
    for d in dialogues:
        cid = str(d.get("character_id") or "")
        txt = str(d.get("text") or "").strip()
        if txt:
            speaker = char_map.get(cid, cid)
            dialog_lines.append(f'{speaker}: "{txt}"')

    # --- SHOT: encuadre ---
    shot = str(escena.get("encuadre") or "").strip()

    # --- STYLE + FORMAT + AVOID ---
    style_prompt = str(ed.get("style_prompt") or "").strip()
    negative = str(ed.get("negative_rules") or "").strip()
    formato = "Vertical 9:16 format, 1080x1920 px."
    avoid = f"\n\nAVOID\n{negative}" if negative else ""

    secciones: list[str] = []

    if anclas:
        ref_intro = (
            "Use the attached character sheet(s) as the exact visual reference — "
            "same species, skin color, face, outfit, render style:\n"
        )
        secciones.append("CHARACTER REFS\n" + ref_intro + "\n".join(anclas))

    if place:
        secciones.append(f"PLACE\n{place}")

    if action:
        secciones.append(f"ACTION\n{action}")

    # MOTION: lip-sync del diálogo (ACTION ya describe el movimiento físico)
    motion_parts: list[str] = []
    if dialog_lines:
        # Convierte el diálogo en instrucción de lip-sync explícita para Kling
        for line in dialog_lines:
            if ': "' in line:
                speaker_part, text_part = line.split(': "', 1)
                text_part = text_part.rstrip('"')
                motion_parts.append(
                    f'{speaker_part} opens mouth, moves lips naturally, '
                    f'and says out loud: "{text_part}"'
                )
            else:
                motion_parts.append(line)
    elif action:
        motion_parts.append(action)
    if motion_parts:
        secciones.append("MOTION\n" + "\n".join(motion_parts))

    if shot:
        secciones.append(f"SHOT\n{shot}")

    if style_prompt:
        secciones.append(f"STYLE\n{style_prompt}")

    secciones.append(formato)

    return _deduplicar_bloques_prompt("\n\n".join(secciones) + avoid)


def verificar_coherencia_imagen(
    ruta_imagen: Union[str, Path],
    tipo: str,
    descripcion_esperada: str,
    estilo_nombre: str = "",
) -> dict[str, Any]:
    """Verifica con Gemini Vision si la imagen pegada coincide con la ficha y estilo.

    Devuelve {"coherente": bool, "resumen": str, "problemas": list[str]}.
    """
    ruta = Path(ruta_imagen)
    if not ruta.is_file():
        return {"coherente": False, "resumen": "No se encontró el archivo de imagen.", "problemas": ["Archivo inexistente"]}

    from llm import config as _llm_cfg
    api_key = (_llm_cfg.GEMINI_API_KEY or "").strip()
    if not api_key:
        return {"coherente": False, "resumen": "Falta GEMINI_API_KEY para verificar imágenes.", "problemas": ["Sin GEMINI_API_KEY"]}

    ext = ruta.suffix.lower()
    mime = "image/jpeg" if ext in (".jpg", ".jpeg") else ("image/webp" if ext == ".webp" else "image/png")
    img_bytes = ruta.read_bytes()

    prompt = (
        f"Eres supervisor de continuidad visual para animación 9:16.\n"
        f"Evalúa si esta imagen de {tipo} coincide con la descripción esperada y el estilo '{estilo_nombre or 'elegido'}'.\n"
        f"DESCRIPCIÓN ESPERADA:\n{descripcion_esperada[:1200]}\n\n"
        f"Revisa especialmente: especie/sujeto correcto, vestuario/colores exactos, expresión y estilo visual.\n"
        f"Devuelve ÚNICAMENTE JSON válido con esta forma exacta:\n"
        f'{{"coherente": true | false, "resumen": "1 frase breve en español", "problemas": ["lista de fallos concretos o vacía"]}}'
    )

    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model=_llm_cfg.GEMINI_MODEL,
            contents=[
                types.Part.from_bytes(data=img_bytes, mime_type=mime),
                prompt,
            ],
            config=types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=400,
                response_mime_type="application/json",
            ),
        )
        raw_txt = (resp.text or "").strip()
        parsed = json.loads(raw_txt)
        return {
            "coherente": bool(parsed.get("coherente", False)),
            "resumen": str(parsed.get("resumen") or "").strip(),
            "problemas": [str(x).strip() for x in (parsed.get("problemas") or []) if str(x).strip()],
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "coherente": False,
            "resumen": f"No se pudo verificar con Gemini Vision: {exc}",
            "problemas": [str(exc)],
        }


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

                "titulo_2": str(crudo.get("titulo_2") or f"¿Qué pasó con {tesis[:50]}?").strip(),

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

