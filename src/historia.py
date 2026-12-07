"""
src/historia.py
Generación de versiones de historia (Ollama + orquestador LLM).
Extraído de app_v2.py para separar lógica de UI.

Uso:
    from historia import generar_3_versiones_ollama, sintetizar_versiones_base_desde_ficha
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any, Optional

import ollama

from llm import orchestrator as _orch
from llm.steps import build_historia_request as _build_hist

# Constantes de Ollama
from constants import OLLAMA_MODEL_MAIN, OLLAMA_TIMEOUT_S

def _build_version_item_schema() -> dict[str, Any]:

    """Schema JSON plano por versión (sin $defs ni $ref para Ollama 0.6.x)."""

    return {

        "type": "object",

        "properties": {

            "titulo": {"type": "string"},

            "angulo": {"type": "string"},

            "personajes": {

                "type": "array",

                "items": {

                    "type": "object",

                    "properties": {

                        "id": {"type": "string"},

                        "nombre": {"type": "string"},

                        "rol": {

                            "type": "string",

                            "enum": list(ROLES_VALIDOS),

                        },

                        "rasgo_visual": {"type": "string"},

                        "descripcion_completa": {"type": "string"},

                    },

                    "required": [

                        "id",

                        "nombre",

                        "rol",

                        "rasgo_visual",

                        "descripcion_completa",

                    ],

                },

            },

            "sinopsis": {"type": "string"},

            "gancho_final": {"type": "string"},

            "tesis_central": {"type": "string"},

            "hook_categoria": {

                "type": "string",

                "enum": list(HOOK_CATEGORIAS_VALIDAS),

            },

        },

        "required": [

            "titulo",

            "angulo",

            "personajes",

            "sinopsis",

            "gancho_final",

            "tesis_central",

            "hook_categoria",

        ],

    }

def _ollama_chat_con_timeout(kwargs: dict[str, Any], timeout_s: int = OLLAMA_TIMEOUT_S) -> Any:

    """Ejecuta `ollama.chat` en un hilo con timeout para no colgar la UI."""

    resultado: list[Any] = [None]

    excepcion: list[Optional[Exception]] = [None]

    def _run() -> None:

        try:

            resultado[0] = ollama.chat(**kwargs)

        except Exception as exc:  # noqa: BLE001

            excepcion[0] = exc

    hilo = threading.Thread(target=_run, daemon=True)

    hilo.start()

    hilo.join(timeout=timeout_s)

    if hilo.is_alive():

        raise TimeoutError(f"Ollama superó el tiempo límite de {timeout_s}s.")

    if excepcion[0] is not None:

        raise excepcion[0]

    return resultado[0]

    def _run() -> None:

        try:

            resultado[0] = ollama.chat(**kwargs)

        except Exception as exc:  # noqa: BLE001

            excepcion[0] = exc

def _construir_prompt_3_versiones(

    ficha_maestra: dict[str, Any],

    estilo_data: Optional[dict[str, Any]],

    excluded_angles: list[str],

    modo: Optional[str] = None,

) -> list[dict[str, str]]:

    """Arma el prompt para que el LLM genere 3 ángulos con la misma tesis en 1 llamado."""

    tesis = str(ficha_maestra.get("tesis_central") or "Historia viral original")

    hook = str(ficha_maestra.get("hook_texto") or "")

    guion = str(ficha_maestra.get("guion_completo_es") or "")[:900]

    personajes_resumen = "\n".join(

        f"- {p.get('id', 'Pé')}: {p.get('nombre', '')} ({p.get('rol', 'personaje')}): "

        f"{p.get('descripcion_visual', p.get('descripcion', ''))[:160]}"

        for p in (ficha_maestra.get("personajes") or [])[:6]

    )

    planos_resumen = "\n".join(

        f"- {pl.get('inicio', '')}-{pl.get('fin', '')}: {pl.get('accion', '')[:120]}"

        for pl in (ficha_maestra.get("planos") or [])[:8]

    )

    estilo_nombre = (estilo_data or {}).get("nombre") or "Estilo elegido"

    estilo_prompt = (estilo_data or {}).get("style_prompt") or (estilo_data or {}).get("descripcion") or ""

    custom_notas = (estilo_data or {}).get("custom_notas") or ""

    if custom_notas:

        estilo_prompt = f"{estilo_prompt} {custom_notas}".strip()

    excluidos_txt = (

        "\nNO repitas ni recicles ninguno de estos títulos o giros previos:\n- "

        + "\n- ".join(excluded_angles)

        if excluded_angles

        else ""

    )

    modo_nota = {

        "remake": (

            "REGLA ABSOLUTA: La historia emocional del video de referencia debe permanecer INTACTA ??????? "

            "los mismos eventos, el mismo arco emocional, el mismo conflicto y resolución. "

            "El estilo visual SOLO cambia el ASPECTO de los personajes y escenarios (humanos ??????? criaturas del estilo, "

            "hospitales ??????? equivalentes del mundo del estilo), NUNCA la trama ni la tesis. "

            "Ejemplo: si un niño tiene cáncer y motociclistas lo apoyan, en estilo 'animales marinos' "

            "sería un pez pequeño con una aleta herida y rayas tatuadas que lo apoyan — misma emoción, otro aspecto."

        ),

        "segunda_parte": (

            "Continúa la historia DESPU????S de los eventos del video de referencia. "

            "Mantén exactamente los mismos personajes (con su aspecto en el estilo elegido) y la continuidad emocional. "

            "El estilo visual cambia solo el aspecto, no la esencia de los personajes."

        ),

        "nueva_historia": (

            "Desarrolla una historia original inspirada en la tesis y el hook del video. "

            "Los personajes se ven según el estilo elegido, pero la trama es original y coherente."

        ),

    }.get(str(modo or ""), "Adapta el aspecto visual al estilo elegido sin cambiar la trama ni la tesis.")

    sistema = (

        "Eres un showrunner experto en guiones virales cortos para TikTok en español.\n"

        "Debes devolver ÚNICAMENTE un JSON válido con 3 versiones distintas (version_1, version_2, version_3) "

        "que compartan EXACTAMENTE la misma tesis_central, pero cada una ataque un ángulo narrativo distinto:\n"

        "- version_1: Adaptación fiel/dramática ??????? preserva el arco emocional del video base aplicando el estilo visual.\n"

        "- version_2: Giro del mecanismo ??????? el MISMO conflicto pero con el objeto o mecanismo clave reemplazado "

        "(el estilo visual sigue igual, solo cambia un elemento de la trama).\n"

        "- version_3: Cambio de regla central ??????? el mismo conflicto con una condición diferente: '?qué pasa si...?'.\n\n"

        "REGLA DE ORO: El estilo visual cambia C????MO SE VEN los personajes y escenarios, NUNCA la historia emocional.\n"

        "Reglas adicionales:\n"

        "1. Personajes: mantén el rol y la relación emocional del video; aplica el estilo solo al aspecto (rasgo_visual).\n"

        "2. Cada `sinopsis` debe ser un párrafo vívido en español con la misma tensión emocional del video original.\n"

        "3. `gancho_final` debe ser una pregunta o cliffhanger que refleje el conflicto real del video.\n"

        "4. `tesis_central` debe ser IDÉNTICA a la tesis indicada — cópiala exactamente.\n"

        f"{excluidos_txt}"

    )

    usuario = (

        f"Instrucción de modo: {modo_nota}\n\n"

        f"Estilo visual elegido: {estilo_nombre}\n"

        f"Reglas de aspecto del estilo (aplica SOLO a la apariencia, no a la trama): {estilo_prompt}\n\n"

        f"TESIS CENTRAL (copia exacta obligatoria en las 3 versiones): {tesis}\n"

        f"Hook del video original: {hook}\n\n"

        f"Personajes del video (mantén su rol y relación, cambia solo el aspecto al estilo):\n"

        f"{personajes_resumen or '(2-3 personajes con roles claros)'}\n\n"

        f"Eventos clave del video (arco emocional a preservar):\n"

        f"{planos_resumen or guion or '(historia basada en la tesis y el hook)'}\n\n"

        "Genera version_1, version_2 y version_3 en un solo JSON. "

        "Cada versión debe sentirse como el mismo video pero contado desde un ángulo distinto."

    )

    return [

        {"role": "system", "content": sistema},

        {"role": "user", "content": usuario},

    ]

def generar_3_versiones_ollama(

    ficha_maestra: dict[str, Any],

    estilo_data: Optional[dict[str, Any]],

    excluded_angles: Optional[list[str]] = None,

    motor: str = "ollama",

    modo: Optional[str] = None,

    chat_fn: Optional[Callable[..., Any]] = None,

) -> list[dict[str, Any]]:

    """Genera 3 versiones vía orquestador LLM (Groq -> Gemini -> Ollama)."""

    # Intentar con el orquestador si no se fuerza un chat_fn de test

    if chat_fn is None:

        try:

            from llm import orchestrator as _orch

            from llm.steps import build_historia_request as _build_hist

            _req = _build_hist(

                ficha=ficha_maestra,

                estilo_data=estilo_data or {},

                excluded_angles=list(excluded_angles or []),

                modo=str(modo or "nueva_historia"),

                provider="groq",  # schema para Groq (el orquestador maneja la cadena)

            )

            _resp = _orch.call("historia", _req, ficha=ficha_maestra)

            parsed = _resp.parsed_json or {}

            versiones_raw = [parsed.get(f"version_{i}") for i in (1, 2, 3)]

            if all(isinstance(v, dict) for v in versiones_raw):

                tesis_base = str(ficha_maestra.get("tesis_central") or "")

                angulos_default = [

                    "Adaptación fiel/dramática",

                    "Giro del mecanismo",

                    "Cambio de regla central",

                ]

                return [

                    _normalizar_version_dict(

                        item, idx=i,

                        tesis_base=tesis_base,

                        angulo_default=angulos_default[i - 1],

                        motor=_resp.provider,

                    )

                    for i, item in enumerate(versiones_raw, start=1)

                    if isinstance(item, dict)

                ]

        except Exception as _orch_err:  # noqa: BLE001

            import logging

            raise RuntimeError(f"Orquestador historia: {type(_orch_err).__name__}: {_orch_err}") from _orch_err

    """

    Genera 3 versiones de historia (misma tesis, 3 ángulos distintos) en un solo llamado JSON

    usando Ollama `qwen3:4b`.

    """

    excluidos = list(excluded_angles or [])

    tesis_base = str(ficha_maestra.get("tesis_central") or "Historia viral para TikTok")

    mensajes = _construir_prompt_3_versiones(ficha_maestra, estilo_data, excluidos, modo=modo)

    angulos_default = (

        "Adaptación fiel al concepto original con el estilo elegido",

        "Giro del mecanismo: cambia el objeto o detonante clave de la trama",

        "Cambio de regla o prueba central: ?qué pasa si se invierte la regla?",

    )

    ultimo_error: Optional[Exception] = None

    for intento in range(1, OLLAMA_MAX_RETRIES + 1):

        kwargs = {

            "model": OLLAMA_MODEL_MAIN,

            "messages": mensajes,

            "format": SCHEMA_3_VERSIONES_OLLAMA,

            "options": {"temperature": 0.35},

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

            if isinstance(crudo, dict) and isinstance(crudo.get("versiones"), list):

                lista_raw = crudo["versiones"][:3]

            else:

                lista_raw = [

                    crudo["version_1"],

                    crudo["version_2"],

                    crudo["version_3"],

                ]

            if len(lista_raw) != 3:

                raise ValueError(f"Se esperaban 3 versiones y llegaron {len(lista_raw)}")

            return [

                _normalizar_version_dict(

                    item,

                    idx=i,

                    tesis_base=tesis_base,

                    angulo_default=angulos_default[i - 1],

                    motor=motor,

                )

                for i, item in enumerate(lista_raw, start=1)

            ]

        except Exception as exc:  # noqa: BLE001

            ultimo_error = exc

            if intento < OLLAMA_MAX_RETRIES:

                time.sleep(0.5)

    raise RuntimeError(f"No se pudieron generar las 3 versiones con Ollama: {ultimo_error}")

def sintetizar_versiones_base_desde_ficha(

    ficha_maestra: dict[str, Any],

    estilo_data: Optional[dict[str, Any]],

    motor: str = "gemini",

) -> list[dict[str, Any]]:

    """

    Plan de contingencia cuando Ollama no responde tras validar la ficha de Gemini:

    construye 3 versiones iniciales estructuradas a partir de la ficha maestra y el estilo

    para que el usuario no pierda su trabajo y pueda editar o regenerar.

    """

    tesis = str(ficha_maestra.get("tesis_central") or "Historia principal del video")

    hook_cat = str(ficha_maestra.get("hook_categoria") or "conflicto")

    if hook_cat not in HOOK_CATEGORIAS_VALIDAS:

        hook_cat = "conflicto"

    estilo_nombre = str((estilo_data or {}).get("nombre") or "estilo elegido")

    estilo_prompt = str((estilo_data or {}).get("style_prompt") or "estética visual consistente")

    personajes_base = []

    for i, p in enumerate(ficha_maestra.get("personajes") or [], start=1):

        desc_vis = str(p.get("descripcion_visual") or p.get("descripcion") or "personaje expresivo")

        vest = str(p.get("vestuario") or "").strip()

        personajes_base.append(

            {

                "id": str(p.get("id") or f"P{i}"),

                "nombre": str(p.get("nombre") or f"Personaje {i}"),

                "rol": str(p.get("rol") or ("protagonista" if i == 1 else "secundario")),

                "rasgo_visual": f"{desc_vis[:60]} ({estilo_nombre})",

                "descripcion_completa": f"{estilo_nombre}. {desc_vis}. {vest}. {estilo_prompt}".strip(),

            }

        )

    if not personajes_base:

        personajes_base.append(

            {

                "id": "P1",

                "nombre": "Protagonista",

                "rol": "protagonista",

                "rasgo_visual": f"diseño {estilo_nombre}",

                "descripcion_completa": f"Personaje principal en estilo {estilo_nombre}. {estilo_prompt}",

            }

        )

    planos = ficha_maestra.get("planos") or []

    resumen_accion = " ".join(str(pl.get("accion") or "") for pl in planos[:3]).strip()

    if not resumen_accion:

        resumen_accion = str(ficha_maestra.get("hook_texto") or tesis)

    plantillas = [

        (

            1,

            f"Adaptación fiel → {estilo_nombre}",

            "Adaptación fiel al video original con el estilo elegido",

            f"En estética {estilo_nombre}, la historia sigue fielmente el conflicto central: {resumen_accion}. Todo escala hacia una revelación inesperada ligada a la idea central.",

            "¿Podrán enfrentar la verdad antes de que termine el tiempo?",

        ),

        (

            2,

            f"Giro del mecanismo → {estilo_nombre}",

            "Giro del mecanismo: cambia el objeto o detonante clave de la trama",

            f"Con estética {estilo_nombre}, el detonante de '{tesis}' cambia por un objeto imprevisto que obliga a los personajes a improvisar sobre la marcha.",

            "?Y si ese cambio revela un secreto mucho mayor?",

        ),

        (

            3,

            f"Cambio de regla → {estilo_nombre}",

            "Cambio de regla o prueba central: ?qué pasa si se invierte la situación?",

            f"En el universo de {estilo_nombre}, se invierte la regla principal: ahora quien tenía el control queda en evidencia frente a todos.",

            "?Qué harías t? si las reglas cambiaran en el último segundo?",

        ),

    ]

    return [

        VersionHistoria(

            id=vid,

            titulo=titulo,

            angulo=angulo,

            source=motor if motor in ("ollama", "gemini", "manual") else "gemini",

            personajes=[PersonajeVersion(**p) for p in personajes_base],

            sinopsis=sinopsis,

            gancho_final=gancho,

            tesis_central=tesis,

            hook_categoria=hook_cat,  # type: ignore[arg-type]

        ).model_dump()

        for vid, titulo, angulo, sinopsis, gancho in plantillas

    ]

def ensamblar_prompt_escenario(

    descripcion_visual: str,

    estilo_data: Optional[dict[str, Any]],

) -> str:

    """Combina `descripcion_visual` + `estilo.style_prompt`."""

    desc = str(descripcion_visual or "").strip()

    style_prompt = str((estilo_data or {}).get("style_prompt") or "").strip()

    if desc and style_prompt:

        return f"{desc}\n\n{style_prompt}"

    return desc or style_prompt
