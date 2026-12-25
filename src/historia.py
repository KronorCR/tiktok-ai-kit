"""
src/historia.py
Generación de versiones de historia (Ollama + orquestador LLM).
Extraído de app_v2.py para separar lógica de UI.

Uso:
    from historia import generar_3_versiones_ollama, sintetizar_versiones_base_desde_ficha
"""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path
from typing import Any, Callable, Optional

try:
    import ollama
except ImportError:
    ollama = None  # type: ignore[assignment]


from constants import (
    HOOK_CATEGORIAS_VALIDAS,
    OLLAMA_KEEPALIVE_S,
    OLLAMA_MAX_RETRIES,
    OLLAMA_MODEL_MAIN,
    OLLAMA_TIMEOUT_S,
    ROLES_VALIDOS,
)
from pipeline_utils import _normalizar_version_dict
from schemas_v2 import (
    SCHEMA_3_VERSIONES_OLLAMA,
    PersonajeVersion,
    VersionHistoria,
    _build_version_item_schema,
)
from telemetry import registrar_evento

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

    es_segunda_parte = str(modo or "") == "segunda_parte"

    planos_all = ficha_maestra.get("planos") or []

    if es_segunda_parte:
        # Últimos 5 planos para saber dónde quedó la historia
        planos_sel = planos_all[-5:] if len(planos_all) > 5 else planos_all
    else:
        planos_sel = planos_all[:8]

    planos_resumen = "\n".join(

        f"- {pl.get('inicio', '')}-{pl.get('fin', '')}: {pl.get('accion', '')[:120]}"

        for pl in planos_sel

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

            "REGLA ABSOLUTA: La historia emocional del video de referencia debe permanecer INTACTA — "

            "los mismos eventos, el mismo arco emocional, el mismo conflicto y resolución. "

            "El estilo visual SOLO cambia el ASPECTO de los personajes y escenarios (humanos → criaturas del estilo, "

            "hospitales → equivalentes del mundo del estilo), NUNCA la trama ni la tesis. "

            "Ejemplo: si un niño tiene cáncer y motociclistas lo apoyan, en estilo 'animales marinos' "

            "sería un pez pequeño con una aleta herida y rayas tatuadas que lo apoyan — misma emoción, otro aspecto."

        ),

        "segunda_parte": (

            "Continúa la historia DESPUÉS de los eventos del video de referencia. "

            "Mantén exactamente los mismos personajes (con su aspecto en el estilo elegido) y la continuidad emocional. "

            "El estilo visual cambia solo el aspecto, no la esencia de los personajes."

        ),

        "nueva_historia": (

            "Desarrolla una historia original inspirada en la tesis y el hook del video. "

            "Los personajes se ven según el estilo elegido, pero la trama es original y coherente."

        ),

    }.get(str(modo or ""), "Adapta el aspecto visual al estilo elegido sin cambiar la trama ni la tesis.")

    if es_segunda_parte:
        angulos_sistema = (
            "- version_1: Consecuencia directa — lo que ocurre justo después del cliffhanger, misma amenaza escalando.\n"
            "- version_2: Escalada inesperada — un elemento nuevo y concreto aparece que reencuadra la amenaza del cliffhanger.\n"
            "- version_3: Giro de expectativa — lo que se creía sobre el cliffhanger era incorrecto; la historia toma otra dirección.\n\n"
            "REGLA ABSOLUTA: NO menciones los eventos del video anterior como si fueran nuevos. "
            "La historia continúa desde donde terminó el cliffhanger, no repite lo ya ocurrido.\n"
        )
        tarea_intro = "El video anterior terminó en un cliffhanger. Escribe 3 versiones de lo que pasa a continuación.\n"
    else:
        angulos_sistema = (
            "- version_1: Adaptación fiel/dramática — preserva el arco emocional del video base aplicando el estilo visual.\n"
            "- version_2: Giro del mecanismo — el MISMO conflicto pero con el objeto o mecanismo clave reemplazado "
            "(el estilo visual sigue igual, solo cambia un elemento de la trama).\n"
            "- version_3: Cambio de regla central — el mismo conflicto con una condición diferente: '¿qué pasa si...?'.\n\n"
            "REGLA DE ORO: El estilo visual cambia CÓMO SE VEN los personajes y escenarios, NUNCA la historia emocional.\n"
        )
        tarea_intro = ""

    sistema = (

        "Eres un showrunner experto en guiones virales cortos para TikTok en español.\n"

        f"{tarea_intro}"

        "Debes devolver ÚNICAMENTE un JSON válido con 3 versiones distintas (version_1, version_2, version_3) "

        "que compartan EXACTAMENTE la misma tesis_central, pero cada una ataque un ángulo narrativo distinto:\n"

        f"{angulos_sistema}"

        "Reglas adicionales:\n"

        "1. Personajes: mantén el rol y la relación emocional del video; aplica el estilo solo al aspecto (rasgo_visual).\n"

        "2. Cada `sinopsis` debe ser un párrafo vívido en español con la misma tensión emocional del video original.\n"

        "3. `gancho_final` debe ser una pregunta o cliffhanger que refleje el conflicto real del video.\n"

        "4. `tesis_central` debe ser IDÉNTICA a la tesis indicada — cópiala exactamente.\n"

        f"{excluidos_txt}"

    )

    if es_segunda_parte:
        from llm.steps import resolver_cliffhanger as _resolver_cliffhanger
        remate = str((ficha_maestra.get("estructura_narrativa") or {}).get("remate") or "")
        gancho = _resolver_cliffhanger(ficha_maestra)
        eventos_bloque = (
            f"ESTADO FINAL DEL VIDEO ANTERIOR (continúa desde aquí, no repitas esto):\n"
            f"{planos_resumen or '(últimos eventos del video anterior)'}\n"
            + (f"Remate: {remate}\n" if remate else "")
            + f"Cliffhanger exacto: {gancho}\n"
        )
        cierre_usuario = (
            "Genera version_1, version_2 y version_3 en un solo JSON. "
            "Cada versión ocurre DESPUÉS del cliffhanger con un ángulo distinto."
        )
    else:
        eventos_bloque = (
            f"Eventos clave del video (arco emocional a preservar):\n"
            f"{planos_resumen or guion or '(historia basada en la tesis y el hook)'}\n"
        )
        cierre_usuario = (
            "Genera version_1, version_2 y version_3 en un solo JSON. "
            "Cada versión debe sentirse como el mismo video pero contado desde un ángulo distinto."
        )

    usuario = (

        f"Instrucción de modo: {modo_nota}\n\n"

        f"Estilo visual elegido: {estilo_nombre}\n"

        f"Reglas de aspecto del estilo (aplica SOLO a la apariencia, no a la trama): {estilo_prompt}\n\n"

        f"TESIS CENTRAL (copia exacta obligatoria en las 3 versiones): {tesis}\n"

        f"Hook del video original: {hook}\n\n"

        f"Personajes del video (mantén su rol y relación, cambia solo el aspecto al estilo):\n"

        f"{personajes_resumen or '(2-3 personajes con roles claros)'}\n\n"

        f"{eventos_bloque}\n"

        f"{cierre_usuario}"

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

    version: Optional[dict[str, Any]] = None,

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

                version=version or {},

            )

            _resp = _orch.call("historia", _req, ficha=ficha_maestra)

            parsed = _resp.parsed_json or {}

            versiones_raw = [parsed.get(f"version_{i}") for i in (1, 2, 3)]

            if all(isinstance(v, dict) for v in versiones_raw):

                tesis_base = str(ficha_maestra.get("tesis_central") or "")

                if str(modo or "") == "segunda_parte":
                    angulos_default = [
                        "Consecuencia directa del cliffhanger",
                        "Escalada inesperada con elemento nuevo",
                        "Giro de expectativa: el cliffhanger era engañoso",
                    ]
                else:
                    angulos_default = [
                        "Adaptación fiel/dramática",
                        "Giro del mecanismo",
                        "Cambio de regla central",
                    ]

                versiones = [

                    _normalizar_version_dict(

                        item, idx=i,

                        tesis_base=tesis_base,

                        angulo_default=angulos_default[i - 1],

                        motor=_resp.provider,

                    )

                    for i, item in enumerate(versiones_raw, start=1)

                    if isinstance(item, dict)

                ]

                # Fase 5: revisor como juez (Groq evalúa lo que generó Gemini)
                try:

                    from llm.revisor import revisar, MAX_REGEN_REVISOR

                    _ctx_rev = {
                        "tesis_central": tesis_base,
                        "estilo_nombre": str((estilo_data or {}).get("nombre") or ""),
                    }

                    _ok_rev, _inst_rev = revisar("historia", parsed, _ctx_rev, provider_generador=_resp.provider)

                    if not _ok_rev and _inst_rev:

                        import logging as _log
                        _log.getLogger(__name__).info(
                            "revisor historia: score bajo, regenerando con hint."
                        )

                        from llm.orchestrator import _with_hint as _wh

                        _req2 = _wh(_req, [_inst_rev])

                        _resp2 = _orch.call("historia", _req2, ficha=ficha_maestra)

                        _p2 = _resp2.parsed_json or {}

                        _vraw2 = [_p2.get(f"version_{i}") for i in (1, 2, 3)]

                        if all(isinstance(v, dict) for v in _vraw2):
                            # Re-evaluar para confirmar que mejoró
                            _ok_rev2, _ = revisar("historia", _p2, _ctx_rev, provider_generador=_resp2.provider)
                            if _ok_rev2:
                                versiones = [

                                    _normalizar_version_dict(

                                        item, idx=i,

                                        tesis_base=tesis_base,

                                        angulo_default=angulos_default[i - 1],

                                        motor=_resp2.provider,

                                    )

                                    for i, item in enumerate(_vraw2, start=1)

                                    if isinstance(item, dict)

                                ]

                except Exception as _rev_err:  # noqa: BLE001

                    import logging as _log
                    _log.getLogger(__name__).warning(
                        "revisor historia: fallo ignorado (%s: %s)",
                        type(_rev_err).__name__, _rev_err,
                    )

                return versiones

        except Exception as _orch_err:  # noqa: BLE001

            import logging as _log

            _usar_ollama_local = False
            if motor == "ollama" and ollama is not None:
                try:
                    import ollama_client as _oc
                    _usar_ollama_local = _oc.is_available(timeout_s=2.0)
                except Exception:
                    _usar_ollama_local = False

            if not _usar_ollama_local:
                raise RuntimeError(f"Orquestador historia: {type(_orch_err).__name__}: {_orch_err}") from _orch_err

            _log.getLogger(__name__).warning(
                "Orquestador historia falló (%s); usando Ollama local como respaldo.",
                _orch_err,
            )

    """

    Genera 3 versiones de historia (misma tesis, 3 ángulos distintos) en un solo llamado JSON

    usando Ollama `qwen3:4b`.

    """

    excluidos = list(excluded_angles or [])

    tesis_base = str(ficha_maestra.get("tesis_central") or "Historia viral para TikTok")

    mensajes = _construir_prompt_3_versiones(ficha_maestra, estilo_data, excluidos, modo=modo)

    if str(modo or "") == "segunda_parte":
        angulos_default = (
            "Consecuencia directa del cliffhanger",
            "Escalada inesperada con elemento nuevo",
            "Giro de expectativa: el cliffhanger era engañoso",
        )
    else:
        angulos_default = (
            "Adaptación fiel al concepto original con el estilo elegido",
            "Giro del mecanismo: cambia el objeto o detonante clave de la trama",
            "Cambio de regla o prueba central: ¿qué pasa si se invierte la regla?",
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

    modo: Optional[str] = None,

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

    if str(modo or "") == "segunda_parte":
        plantillas = [
            (
                1,
                f"Consecuencia directa → {estilo_nombre}",
                "Consecuencia directa del cliffhanger",
                f"En estética {estilo_nombre}, la historia continúa exactamente desde donde terminó: {resumen_accion}. La amenaza escala inmediatamente.",
                "¿Podrán enfrentar lo que viene sin tiempo para prepararse?",
            ),
            (
                2,
                f"Escalada inesperada → {estilo_nombre}",
                "Escalada inesperada con elemento nuevo",
                f"Con estética {estilo_nombre}, un elemento completamente nuevo aparece después del cliffhanger y reencuadra la amenaza: {resumen_accion}.",
                "¿Y si lo que creían entender era solo el principio?",
            ),
            (
                3,
                f"Giro de expectativa → {estilo_nombre}",
                "Giro de expectativa: el cliffhanger era engañoso",
                f"En el universo de {estilo_nombre}, lo que parecía el final verdadero era una ilusión. La historia toma otra dirección completamente distinta.",
                "¿Qué harías si descubrieras que todo lo anterior era una trampa?",
            ),
        ]
    else:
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
                "¿Y si ese cambio revela un secreto mucho mayor?",
            ),
            (
                3,
                f"Cambio de regla → {estilo_nombre}",
                "Cambio de regla o prueba central: ¿qué pasa si se invierte la situación?",
                f"En el universo de {estilo_nombre}, se invierte la regla principal: ahora quien tenía el control queda en evidencia frente a todos.",
                "¿Qué harías tú si las reglas cambiaran en el último segundo?",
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
    lugar: str = "",
) -> str:
    """Combina descripcion_visual + PLACE + reglas de ambiente general + formato 9:16.
    
    NO incluye style_prompt (diseñado para personajes).
    SÍ incluye paleta/iluminación general del estilo si aplica.
    
    Args:
        descripcion_visual: Descripción del escenario generada por LLM
        estilo_data: Datos del estilo (solo se usan reglas de ambiente general)
        lugar: Nombre del lugar/escenario
    
    Returns:
        Prompt completo para generador de imágenes de escenarios
    """
    desc = str(descripcion_visual or "").strip()
    lugar_str = str(lugar or "").strip()
    
    # Reglas visuales GENERALES del estilo (iluminación, atmósfera)
    # NO el style_prompt (es para personajes con especies, rasgos, etc.)
    paleta = str((estilo_data or {}).get("paleta_sugerida") or "").strip()
    iluminacion = str((estilo_data or {}).get("iluminacion_escena") or "").strip()
    
    formato = "Vertical 9:16 format, 1080x1920 px."
    place_block = f"PLACE\n{lugar_str}" if lugar_str else ""
    
    # Bloque de ambiente general (solo si el estilo tiene reglas de ambiente)
    ambiente_parts = []
    if paleta:
        ambiente_parts.append(f"Color palette: {paleta}")
    if iluminacion:
        ambiente_parts.append(f"Lighting: {iluminacion}")
    
    ambiente_block = "\n".join(ambiente_parts) if ambiente_parts else ""
    
    partes = [p for p in [desc, place_block, ambiente_block, formato] if p]
    return "\n\n".join(partes)


# ---------------------------------------------------------------------------
# Veo / Google Flow: división en clips y ensamblado de prompts
# ---------------------------------------------------------------------------

def _contar_palabras(texto: str) -> int:
    """Cuenta palabras en un texto (split simple, robusto para español)."""
    return len(str(texto or "").split())


def dividir_dialogo_en_clips(
    lineas: list[dict[str, Any]],
    timing_seconds: float = 8.0,
    words_per_second: float = 2.75,
    max_words: int = 23,
) -> list[list[dict[str, Any]]]:
    """Divide líneas de diálogo en grupos que caben en un clip de Veo.

    Cada grupo cumple:
    - Total de palabras ≤ max_words
    - Duración estimada ≤ timing_seconds (a words_per_second + pausa 0.4s entre líneas)
    - Se corta en límite natural de línea (nunca parte una línea)

    Args:
        lineas: lista de dicts con al menos {"dialogo": str, "hablante": str}.
                Puede incluir {"dialogo_flow": str} para usar el texto recortado.
        timing_seconds: duración máxima de un clip en segundos.
        words_per_second: velocidad de habla objetivo.
        max_words: tope duro de palabras por clip.

    Returns:
        Lista de grupos; cada grupo es una lista de líneas que forman un clip.
        Un clip vacío (escena sin diálogo) devuelve [[]] con un elemento vacío.
    """
    PAUSA_ENTRE_LINEAS = 0.4  # segundos

    clips: list[list[dict[str, Any]]] = []
    grupo_actual: list[dict[str, Any]] = []
    palabras_acum = 0
    tiempo_acum = 0.0

    for linea in lineas:
        texto = str(
            linea.get("dialogo_flow") or linea.get("dialogo") or ""
        ).strip()
        if not texto:
            continue

        n_palabras = _contar_palabras(texto)
        t_linea = n_palabras / words_per_second
        pausa = PAUSA_ENTRE_LINEAS if grupo_actual else 0.0
        t_total = tiempo_acum + pausa + t_linea

        cabe = (
            palabras_acum + n_palabras <= max_words
            and t_total <= timing_seconds
        )

        if not cabe and grupo_actual:
            # Cierra el clip actual y empieza uno nuevo
            clips.append(grupo_actual)
            grupo_actual = []
            palabras_acum = 0
            tiempo_acum = 0.0
            pausa = 0.0
            t_total = t_linea

        grupo_actual.append(linea)
        palabras_acum += n_palabras
        tiempo_acum = t_total

    if grupo_actual:
        clips.append(grupo_actual)

    return clips if clips else [[]]


def _construir_identity_lock(
    personajes: list[dict[str, Any]],
    estilo_data: Optional[dict[str, Any]],
) -> str:
    """Construye el bloque IDENTITY LOCK desde identity_parts de cada personaje.

    Si un personaje no tiene identity_parts, usa el default del estilo (veo.identity_lock_default).
    Si ninguno tiene datos específicos, devuelve el default del estilo.
    """
    veo = (estilo_data or {}).get("veo") or {}
    default_lock = str(
        veo.get("identity_lock_default")
        or "Same character in every clip: same materials, proportions and outfit."
    )

    lineas: list[str] = []
    tiene_parts = False

    for p in personajes:
        nombre = str(p.get("nombre") or p.get("nombre_en") or "")
        parts: dict[str, str] = p.get("identity_parts") or {}
        if not parts:
            continue
        tiene_parts = True
        partes_txt = "; ".join(
            f"{parte}={material}" for parte, material in parts.items()
        )
        lineas.append(f"{nombre}: {partes_txt}.")

    if not tiene_parts:
        return default_lock

    # Párrafo de apertura desde el template del estilo (no texto fijo de gemas)
    identity_template = str(veo.get("identity_template") or default_lock)
    bloque = identity_template.rstrip(".\n") + ".\n"
    bloque += "\n".join(lineas)

    # Cierre con forbidden_features (unión de todos los personajes, sin duplicar)
    forbidden_set: set[str] = set()
    for p in personajes:
        ff = str(p.get("forbidden_features") or "").strip()
        if ff:
            for f in ff.split(","):
                f = f.strip()
                if f:
                    forbidden_set.add(f)

    defaults_forbidden = {
        "never human skin",
        "never flesh-colored skin",
        "never hair",
        "never human eyebrows",
        "never tattoos on skin",
    }
    todos_forbidden = forbidden_set | defaults_forbidden
    bloque += "\n" + "; ".join(sorted(todos_forbidden)) + "."

    # Nota de refuerzo desde el catálogo (no texto fijo de gemas)
    reinforce_note = str(
        veo.get("reinforce_note")
        or "Reinforce identical materials and outfit in the second half of the clip."
    )
    bloque += "\n" + reinforce_note

    return bloque


def _generar_3_ideas(estilo_nombre: str = "animales marinos") -> list[str]:
    """Genera 3 premisas cortas para inspirar al usuario. Usa Groq directo."""
    mensajes = [
        {
            "role": "system",
            "content": (
                "Eres un creador de contenido viral para TikTok. "
                "Devuelve ÚNICAMENTE un JSON con la clave 'ideas': lista de 3 strings. "
                "Cada idea es una premisa de 10-15 palabras en español, "
                "con un personaje del estilo indicado y un conflicto concreto."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Estilo visual: {estilo_nombre}. "
                "Dame 3 ideas originales, cada una con un conflicto distinto "
                "(familiar, laboral, de amistad). Sin texto extra, solo el JSON."
            ),
        },
    ]
    texto = ""
    try:
        from llm import orchestrator as _orch
        from llm.types import LLMRequest
        _sys_msg = next((m["content"] for m in mensajes if m["role"] == "system"), "")
        _usr_msg = next((m["content"] for m in mensajes if m["role"] == "user"), "")
        req = LLMRequest(
            step_name="sugerir_ideas",
            system=_sys_msg,
            prompt=_usr_msg,
            json_schema={
                "type": "object",
                "required": ["ideas"],
                "properties": {
                    "ideas": {"type": "array", "items": {"type": "string"}, "minItems": 3, "maxItems": 3}
                },
            },
            max_output_tokens=800,
            temperature=0.9,
        )
        resp = _orch.call("sugerir_ideas", req)
        texto = resp.text if resp else ""
    except Exception as _e:
        import logging as _log
        _log.getLogger(__name__).warning("_generar_3_ideas: orquestador fallo: %s", _e)

    if not texto:
        raise RuntimeError("No se pudieron generar ideas (todos los providers fallaron)")

    try:
        datos = json.loads(texto)
    except (TypeError, ValueError):
        raise RuntimeError("El modelo respondió sin ideas utilizables.")
    crudas = datos.get("ideas") if isinstance(datos, dict) else None
    ideas = [str(i).strip() for i in (crudas if isinstance(crudas, list) else []) if str(i).strip()]
    if not ideas:
        raise RuntimeError("El modelo respondió sin ideas utilizables.")
    return ideas[:3]


def _llamar_llm_ficha(mensajes: list[dict[str, str]], schema: dict[str, Any]) -> str:
    """Llama al orquestador (Gemini->Groq) y devuelve el texto JSON o '' si todo falla."""
    texto = ""
    # Intentar con el orquestador LLM
    try:
        from llm import orchestrator as _orch
        from llm.types import LLMRequest

        _sys = next((m["content"] for m in mensajes if m["role"] == "system"), "")
        _usr = next((m["content"] for m in mensajes if m["role"] == "user"), "")
        req = LLMRequest(
            step_name="ficha_desde_idea",
            system=_sys,
            prompt=_usr,
            json_schema=schema,
            max_output_tokens=1200,
            temperature=0.4,
        )
        resp = _orch.call("ficha_desde_idea", req)
        texto = resp.text if resp else ""
    except Exception as _e:
        import logging as _log
        _log.getLogger(__name__).warning("_llamar_llm_ficha: orquestador fallo: %s", _e)

    return texto


def completar_final_video(ficha: dict[str, Any]) -> dict[str, Any]:
    """Completa los campos de final en ``ficha["estructura_narrativa"]``.

    Hace una llamada barata al LLM (Gemini -> Groq) usando solo los últimos
    5 planos del video para inferir ``cliffhanger`` y ``remate_visual``.
    Devuelve la ficha actualizada con los campos completados (o la ficha
    original si el LLM no responde).

    Se usa cuando la ficha fue extraída antes de que el campo ``cliffhanger``
    existiera en el prompt de extracción, para que ``resolver_cliffhanger``
    tenga datos reales.
    """
    planos = ficha.get("planos") or []
    ultimos = planos[-5:] if planos else []

    if not ultimos:
        return ficha  # sin planos, nada que hacer

    planos_txt = "\n".join(
        f"- {p.get('descripcion') or p.get('description') or ''} "
        f"({p.get('dialogo') or p.get('dialogue') or ''})"
        for p in ultimos
    )

    _SCHEMA_FINAL = {
        "type": "object",
        "required": ["cliffhanger", "remate_visual"],
        "properties": {
            "cliffhanger": {
                "type": "string",
                "description": (
                    "Última frase o situación exacta donde termina el video — "
                    "punto de quiebre para una parte 2 (max 30 palabras)"
                ),
            },
            "remate_visual": {
                "type": "string",
                "description": "Golpe visual final del video (max 20 palabras)",
            },
        },
    }

    sistema = (
        "Eres un analista de guiones. Se te muestran los últimos planos de un video corto. "
        "Identifica el cliffhanger exacto (la última situación de tensión que deja al espectador "
        "con ganas de ver más) y el remate visual (lo último que se ve en pantalla). "
        "Responde SOLO con JSON, sin markdown."
    )
    usuario = (
        f"Últimos planos del video:\n{planos_txt}\n\n"
        "Devuelve JSON con 'cliffhanger' y 'remate_visual'."
    )

    texto = _llamar_llm_ficha(
        [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],
        _SCHEMA_FINAL,
    )

    if not texto:
        return ficha

    import json as _json
    try:
        datos = _json.loads(texto)
    except Exception:
        # Intentar extraer JSON del texto si viene envuelto en markdown
        import re as _re
        m = _re.search(r"\{.*\}", texto, _re.DOTALL)
        if not m:
            return ficha
        try:
            datos = _json.loads(m.group(0))
        except Exception:
            return ficha

    cliffhanger = str(datos.get("cliffhanger") or "").strip()
    remate_visual = str(datos.get("remate_visual") or "").strip()

    if not cliffhanger:
        return ficha

    # Escribir en estructura_narrativa (crear si no existe)
    if "estructura_narrativa" not in ficha or not isinstance(ficha["estructura_narrativa"], dict):
        ficha["estructura_narrativa"] = {}
    if cliffhanger:
        ficha["estructura_narrativa"]["cliffhanger"] = cliffhanger
    if remate_visual:
        ficha["estructura_narrativa"]["remate_visual"] = remate_visual

    return ficha


# ========================================================================
# FASE 1: Completar version_elegida con cambios + heredados
# ========================================================================


def extraer_cambios_estructurados(que_cambia: str) -> dict[str, str]:
    """Parsea el texto libre 'que_cambia' y devuelve un dict campo→nuevo_valor.

    Busca patrones como:
      - protagonista: «Zara» → «Alex»
      - especie: de «tiburón» a «delfín»
      - escenas: agregar escena donde...
      - final: nuevo desenlace con...

    Devuelve {campo: nuevo_valor} para cada cambio detectado.
    """
    cambios = {}
    texto = que_cambia.strip().lower()
    lineas = [ln.strip() for ln in texto.split("\n") if ln.strip()]

    # Patrón: "protagonista: «X» → «Y»" o "protagonista: de X a Y"
    patron_flecha = re.compile(
        r"^(?P<campo>\w+):\s*(?:«|de\s+)?(?P<antes>.+?)(?:»)?\s*(?:→|a)\s*(?:«)?(?P<despues>.+?)(?:»)?$",
        re.IGNORECASE,
    )
    # Patrón: "protagonista: Y" (sin «antes»)
    patron_simple = re.compile(r"^(?P<campo>\w+):\s*(?P<valor>.+)$", re.IGNORECASE)

    for ln in lineas:
        # Intentar primero con flecha
        m = patron_flecha.match(ln)
        if m:
            campo = m.group("campo").strip()
            despues = m.group("despues").strip()
            # Mapear alias comunes
            if campo in ("protagonista", "personaje", "personaje_principal"):
                cambios["personaje_principal"] = despues
            elif campo in ("especie", "tipo"):
                cambios["especie_protagonista"] = despues
            elif campo in ("genero", "género", "tono"):
                cambios["genero"] = despues
            elif campo in ("duracion", "duración", "duracion_s"):
                # Intentar extraer número
                nums = re.findall(r"\d+", despues)
                if nums:
                    cambios["duracion_s"] = int(nums[0])
            elif campo in ("escenas", "estructura", "beats"):
                cambios["escenas"] = despues
            elif campo in ("final", "desenlace", "cliffhanger"):
                cambios["final"] = despues
            else:
                # Campo desconocido, guardar tal cual
                cambios[campo] = despues
            continue

        # Intentar patrón simple
        m = patron_simple.match(ln)
        if m:
            campo = m.group("campo").strip()
            valor = m.group("valor").strip()
            if campo in ("protagonista", "personaje", "personaje_principal"):
                cambios["personaje_principal"] = valor
            elif campo in ("especie", "tipo"):
                cambios["especie_protagonista"] = valor
            elif campo in ("genero", "género", "tono"):
                cambios["genero"] = valor
            elif campo in ("duracion", "duración", "duracion_s"):
                nums = re.findall(r"\d+", valor)
                if nums:
                    cambios["duracion_s"] = int(nums[0])
            elif campo in ("escenas", "estructura", "beats"):
                cambios["escenas"] = valor
            elif campo in ("final", "desenlace", "cliffhanger"):
                cambios["final"] = valor
            else:
                cambios[campo] = valor

    return cambios


def completar_version_canon(version: dict[str, Any], ficha: dict[str, Any]) -> None:
    """Rellena version_elegida con TODOS los campos necesarios (cambios + heredados).

    Args:
        version: dict version_elegida (mutado in-place)
        ficha: dict ficha_maestra con estructura completa

    Efecto:
        Actualiza version en-place con:
        - Lo que cambió (según que_cambia)
        - Lo que se hereda de ficha_maestra
        - Campos calculados (duracion_sugerida_s)

    Telemetría: registra evento con lista de campos heredados vs cambiados.
    """
    que_cambia = version.get("que_cambia") or ""
    cambios = extraer_cambios_estructurados(que_cambia)

    # Telemetría: campos antes de completar
    campos_antes = set(version.keys())

    # 1. Protagonista / especie
    if "personaje_principal" in cambios:
        version["personaje_principal"] = cambios["personaje_principal"]
    elif "personaje_principal" not in version and "personaje_principal" in ficha:
        version["personaje_principal"] = ficha["personaje_principal"]

    if "especie_protagonista" in cambios:
        version["especie_protagonista"] = cambios["especie_protagonista"]
    elif "especie_protagonista" not in version and "especie_protagonista" in ficha:
        version["especie_protagonista"] = ficha["especie_protagonista"]

    # 2. Género / tono
    if "genero" in cambios:
        version["genero"] = cambios["genero"]
    elif "genero" not in version and "genero" in ficha:
        version["genero"] = ficha["genero"]

    # 3. Duración
    if "duracion_s" in cambios:
        version["duracion_s"] = cambios["duracion_s"]
    elif "duracion_s" not in version and "duracion_s" in ficha:
        version["duracion_s"] = ficha["duracion_s"]

    # 4. Escenas / beats (heredar estructura_narrativa)
    if "escenas" in cambios:
        # Cambio estructural: crear nueva estructura_narrativa
        version["estructura_narrativa"] = {
            "beats_principales": [cambios["escenas"]],
            "cambio_estructural": True,
        }
    elif "estructura_narrativa" not in version and "estructura_narrativa" in ficha:
        version["estructura_narrativa"] = ficha["estructura_narrativa"].copy()

    # 5. Final / cliffhanger
    if "final" in cambios and "estructura_narrativa" in version:
        if isinstance(version["estructura_narrativa"], dict):
            version["estructura_narrativa"]["cliffhanger"] = cambios["final"]
    elif "estructura_narrativa" in version and "estructura_narrativa" in ficha:
        # Heredar cliffhanger si no hay cambio
        if isinstance(version["estructura_narrativa"], dict) and isinstance(
            ficha.get("estructura_narrativa"), dict
        ):
            if "cliffhanger" not in version["estructura_narrativa"] and "cliffhanger" in ficha[
                "estructura_narrativa"
            ]:
                version["estructura_narrativa"]["cliffhanger"] = ficha["estructura_narrativa"][
                    "cliffhanger"
                ]

    # 6. Duracion sugerida (calcular si no existe)
    if "duracion_sugerida_s" not in version:
        # Calcular según beats/escenas
        beats = []
        if "estructura_narrativa" in version and isinstance(version["estructura_narrativa"], dict):
            beats = version["estructura_narrativa"].get("beats_principales") or []
        elif "estructura_narrativa" in ficha and isinstance(ficha["estructura_narrativa"], dict):
            beats = ficha["estructura_narrativa"].get("beats_principales") or []

        num_beats = len(beats) if isinstance(beats, list) else 0
        if num_beats > 0:
            # Regla: 12s por beat + 5s buffer
            version["duracion_sugerida_s"] = num_beats * 12 + 5
        elif "duracion_s" in version:
            # Usar duración base + 10%
            version["duracion_sugerida_s"] = int(version["duracion_s"] * 1.1)
        elif "duracion_s" in ficha:
            version["duracion_sugerida_s"] = int(ficha["duracion_s"] * 1.1)
        else:
            version["duracion_sugerida_s"] = 60  # Fallback

    # Telemetría
    campos_despues = set(version.keys())
    heredados = list(campos_despues - campos_antes)
    registrar_evento(
        paso="completar_version_canon",
        accion="completar",
        datos={
            "cambios": list(cambios.keys()),
            "heredados": heredados,
            "duracion_sugerida": version.get("duracion_sugerida_s"),
        },
    )


def _resumir_tesis_corta(texto: str, max_chars: int = 200) -> str:
    """Devuelve una tesis corta (1 oración, <= max_chars) aunque el usuario pegue un brief largo."""
    limpio = " ".join(str(texto or "").split()).strip()
    if len(limpio) <= max_chars:
        return limpio
    # Tomar la primera oración significativa que no sea solo un encabezado corto
    for seg in limpio.replace("\n", ". ").split("."):
        cand = seg.strip(" :-•#")
        if len(cand) >= 25 and not cand[:2].isdigit():
            return cand[:max_chars].rstrip(" ,;") + ("." if not cand.endswith(".") else "")
    corte = limpio[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;.")
    return f"{corte}." if corte else limpio[:max_chars]


def generar_ficha_desde_idea(
    idea: str,
    estilo_data: Optional[dict[str, Any]] = None,
    duracion_s: int = 60,
) -> dict[str, Any]:
    """Convierte una premisa de texto en una ficha estructurada con tesis, arco,
    reparto (con especie), hook con categoría y 8-12 beats como planos.

    Usa Gemini vía el orquestador; Groq como respaldo. Devuelve un dict
    compatible con ficha_maestra para que los prompts de historia y desglose
    reciban datos reales en modo nueva_historia.
    """
    estilo_nombre = (estilo_data or {}).get("nombre") or "Estilo no especificado"
    estilo_prompt = (estilo_data or {}).get("style_prompt") or ""
    n_beats = max(8, min(12, duracion_s // 6))

    _SCHEMA_FICHA: dict[str, Any] = {
        "type": "object",
        "required": [
            "tesis_central", "arco_emocional", "mecanismo", "regla_central",
            "hook_texto", "hook_categoria", "personajes", "beats",
        ],
        "properties": {
            "tesis_central": {"type": "string", "description": "La idea central del video en 1 oración (max 90 palabras)"},
            "arco_emocional": {"type": "string", "description": "El viaje emocional del protagonista: inicio -> conflicto -> cambio"},
            "mecanismo": {"type": "string", "description": "El objeto, regla o situación que genera el conflicto"},
            "regla_central": {"type": "string", "description": "La condición que hace posible el conflicto"},
            "hook_texto": {"type": "string", "description": "Frase hablada de apertura que genera intriga (max 15 palabras)"},
            "hook_categoria": {
                "type": "string",
                "enum": list(HOOK_CATEGORIAS_VALIDAS),
            },
            "personajes": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["id", "nombre", "especie", "rol", "descripcion_visual"],
                    "properties": {
                        "id": {"type": "string", "pattern": "^P[0-9]+$"},
                        "nombre": {"type": "string"},
                        "especie": {"type": "string", "description": "Especie/tipo según el estilo elegido"},
                        "rol": {"type": "string", "enum": list(ROLES_VALIDOS)},
                        "descripcion_visual": {"type": "string", "description": "Apariencia en 1-2 oraciones según el estilo"},
                    },
                },
            },
            "beats": {
                "type": "array",
                "description": f"Lista de {n_beats} beats como planos del video",
                "items": {
                    "type": "object",
                    "required": ["orden", "accion", "duracion_s"],
                    "properties": {
                        "orden": {"type": "integer"},
                        "accion": {"type": "string", "description": "Qué ocurre en este plano (max 60 palabras)"},
                        "duracion_s": {"type": "integer", "enum": [4, 6, 8]},
                    },
                },
            },
        },
    }

    sistema = (
        "Eres un showrunner experto en guiones virales cortos para TikTok en español.\n"
        "Tu tarea: convertir una premisa en una ficha de producción estructurada.\n"
        "Devuelve ÚNICAMENTE JSON válido sin markdown ni texto adicional."
    )
    usuario = (
        f"Estilo visual elegido: {estilo_nombre}\n"
        f"Reglas de aspecto del estilo: {estilo_prompt}\n\n"
        f"Premisa del video: {idea}\n\n"
        f"Genera la ficha completa con {n_beats} beats. "
        "Los beats deben cubrir toda la historia con duraciones de 4, 6 u 8 s. "
        "El hook_texto es la primera frase hablada en el video, no la premisa. "
        "Los personajes deben tener especie y descripción visual según el estilo elegido."
    )

    mensajes = [
        {"role": "system", "content": sistema},
        {"role": "user", "content": usuario},
    ]

    texto_raw = _llamar_llm_ficha(mensajes, _SCHEMA_FICHA)

    if not texto_raw:
        raise RuntimeError("No se pudo generar la ficha desde la idea (Gemini y Groq fallaron)")

    datos = json.loads(texto_raw)

    # Convertir beats al formato de planos que espera el pipeline
    beats_raw = datos.get("beats") or []
    planos: list[dict[str, Any]] = []
    t = 0.0
    for b in beats_raw:
        dur = int(b.get("duracion_s") or 6)
        planos.append({
            "orden": b.get("orden", len(planos) + 1),
            "inicio": round(t, 1),
            "fin": round(t + dur, 1),
            "accion": str(b.get("accion") or ""),
            "duracion_s": dur,
        })
        t += dur

    return {
        "idioma": "es-419",
        "duracion_s": duracion_s,
        "total_planos": len(planos),
        "tesis_central": _resumir_tesis_corta(str(datos.get("tesis_central") or idea)),
        "arco_emocional": datos.get("arco_emocional") or "",
        "mecanismo": datos.get("mecanismo") or "",
        "regla_central": datos.get("regla_central") or "",
        "hook_texto": datos.get("hook_texto") or "",
        "hook_apertura": datos.get("hook_texto") or "",
        "hook_categoria": datos.get("hook_categoria") or "conflicto",
        "cta_texto": "Sígueme para la siguiente parte",
        "personajes": [
            {
                "id": p.get("id") or f"P{i+1}",
                "nombre": p.get("nombre") or "",
                "especie": p.get("especie") or "",
                "tipo": p.get("especie") or "",
                "rol": p.get("rol") or "protagonista",
                "descripcion_visual": p.get("descripcion_visual") or "",
            }
            for i, p in enumerate(datos.get("personajes") or [])
        ],
        "audio_timeline": [],
        "planos": planos,
        "_generada_desde_idea": True,
    }


def ensamblar_prompt_veo(
    clip: dict[str, Any],
    personajes: list[dict[str, Any]],
    escenario: dict[str, Any],
    estilo_data: Optional[dict[str, Any]],
) -> str:
    """Ensambla el prompt completo para Google Flow / Veo siguiendo la estructura
    de 11 bloques: CHARACTER REFS / IDENTITY LOCK / PLACE / FRAMING /
    ACTION AND TIMING / PERFORMANCE / CAMERA / DIALOGUE / AUDIO / STYLE / KEEP.

    Args:
        clip: dict con campos opcionales:
            - "framing": str (plano, encuadre)
            - "action_and_timing": str (beats por segundos)
            - "beats": list[{"t": float, "accion": str}]
            - "gag_visual": str
            - "reaccion_del_afectado": str
            - "audio_en": str
            - "nota_imagen_inicial": str
            - "lineas": list[{"hablante": str, "dialogo_flow": str, "voz": str}]
        personajes: fichas completas de los personajes en este clip.
        escenario: ficha del escenario.
        estilo_data: dict del estilo con campos style_prompt, negative_rules, veo{}.

    Returns:
        Texto del prompt listo para pegar en Google Flow / Veo.
    """
    veo = (estilo_data or {}).get("veo") or {}
    style_prompt = str((estilo_data or {}).get("style_prompt") or "").strip()
    keep_base = str(
        veo.get("keep_base")
        or "Same character materials and outfit in every clip. "
           "Well-formed hands with five fingers each. No text or watermark."
    )
    camera_lock = str(
        veo.get("camera_lock")
        or "Fixed tripod camera, no zoom, no push-in, no pan, no cuts. "
           "End framing identical to start framing."
    )
    performance_note = str(
        veo.get("performance_note")
        or "Clear expressive acting. All characters act continuously until last frame."
    )

    bloques: list[str] = []

    # --- CHARACTER REFS ---
    refs: list[str] = []
    for p in personajes:
        nombre = str(p.get("nombre") or p.get("nombre_en") or "")
        ancla = str(
            p.get("ancla_consistencia")
            or p.get("descripcion_en")
            or ""
        ).strip()
        look_id = str((clip.get("look_ids") or ["L1"])[0]) if clip.get("look_ids") else "L1"
        look_txt = ""
        for lk in (p.get("looks") or []):
            if str(lk.get("id") or "") == look_id:
                partes_look = [
                    lk.get("prenda_superior"), lk.get("prenda_inferior"),
                    lk.get("calzado"), lk.get("accesorios"),
                ]
                look_txt = ", ".join(str(x) for x in partes_look if x)
                break
        linea_ref = f"{nombre}: {ancla}"
        if look_txt:
            linea_ref += f" Outfit: {look_txt}."
        refs.append(linea_ref)
    if refs:
        bloques.append("CHARACTER REFS\n" + "\n".join(refs))

    # --- IDENTITY LOCK ---
    identity = _construir_identity_lock(personajes, estilo_data)
    bloques.append("IDENTITY LOCK\n" + identity)

    # --- PLACE ---
    lugar = str(escenario.get("nombre") or "").strip()
    scene_desc = str(escenario.get("atmosfera") or escenario.get("iluminacion") or "").strip()
    objeto_clave = str(escenario.get("objeto_clave_visible") or escenario.get("utileria_clave") or "").strip()
    place_parts = [p for p in [lugar, scene_desc] if p]
    if objeto_clave:
        place_parts.append(f"{objeto_clave} visible in frame.")
    if place_parts:
        bloques.append("PLACE\n" + ". ".join(p.rstrip(".") for p in place_parts) + ".")

    # --- FRAMING ---
    framing = str(clip.get("framing") or clip.get("encuadre") or "").strip()
    if not framing:
        n = len(personajes)
        if n == 1:
            framing = "Medium shot. Character face fully readable at all times."
        elif n == 2:
            framing = "Medium two-shot. Both faces readable at all times."
        else:
            framing = "Wide medium shot. All characters from knees up. All faces readable."
    bloques.append("FRAMING\n" + framing)

    # --- ACTION AND TIMING ---
    action = str(clip.get("action_and_timing") or "").strip()
    if not action:
        # Construir desde beats[] si existen
        beats = clip.get("beats") or []
        if beats:
            beat_lines = [
                f"{b.get('t', '?')}s: {b.get('accion', '')}" for b in beats
            ]
            action = "\n".join(beat_lines)
    gag = str(clip.get("gag_visual") or "").strip()
    reaccion = str(clip.get("reaccion_del_afectado") or "").strip()
    if gag:
        action += f"\nGag visual: {gag}"
    if reaccion:
        action += f"\nReaction (last second): {reaccion}"
    if action:
        bloques.append("ACTION AND TIMING\n" + action)

    # --- PERFORMANCE ---
    bloques.append("PERFORMANCE\n" + performance_note)

    # --- CAMERA ---
    bloques.append("CAMERA\n" + camera_lock)

    # --- DIALOGUE ---
    lineas_dialogo = clip.get("lineas") or []
    if lineas_dialogo:
        dial_parts: list[str] = []
        for ln in lineas_dialogo:
            hablante = str(ln.get("hablante") or "").strip()
            texto = str(
                ln.get("dialogo_flow") or ln.get("dialogo") or ""
            ).strip()
            voz = str(ln.get("voz") or "").strip()
            if texto:
                linea_d = f'{hablante} opens mouth, moves lips naturally, says out loud: "{texto}"'
                if voz:
                    linea_d += f"  [{voz}]"
                dial_parts.append(linea_d)
        if dial_parts:
            bloques.append("DIALOGUE\n" + "\n".join(dial_parts))

    # --- AUDIO ---
    audio = str(clip.get("audio_en") or "").strip()
    if not audio:
        # Usar solo campos de audio específicos, no la descripción visual del escenario
        sfx = str(escenario.get("sonido_ambiente") or escenario.get("audio") or "").strip()
        audio = sfx if sfx else "Ambient audio matching the scene."
    bloques.append("AUDIO\n" + audio)

    # --- STYLE ---
    if style_prompt:
        bloques.append("STYLE\n" + style_prompt + "\n\nVertical 9:16 format, 1080×1920 px.")
    else:
        bloques.append(
            "STYLE\n"
            "Animated characters in a stylized world. "
            "Vertical 9:16, 1080×1920 px."
        )

    # --- KEEP ---
    keep_extra: list[str] = []
    for p in personajes:
        nombre = str(p.get("nombre") or p.get("nombre_en") or "")
        parts: dict[str, str] = p.get("identity_parts") or {}
        if parts:
            # Usa el template del estilo si existe; de lo contrario frase genérica
            keep_extra_tmpl = str(
                veo.get("keep_extra_template")
                or "{nombre} keeps the same materials and outfit across all clips."
            )
            # Si el template referencia {head_mat}, intenta resolverlo
            head_mat = parts.get("head", "").strip()
            if "{head_mat}" in keep_extra_tmpl and head_mat:
                keep_extra.append(keep_extra_tmpl.format(nombre=nombre, head_mat=head_mat))
            else:
                keep_extra.append(keep_extra_tmpl.replace("{head_mat}", "material").format(nombre=nombre))
    nota_img = str(clip.get("nota_imagen_inicial") or "").strip()
    keep_full = keep_base
    if keep_extra:
        keep_full += " " + " ".join(keep_extra)
    if nota_img:
        keep_full += f"\nFirst frame note: {nota_img}"
    bloques.append("KEEP\n" + keep_full)

    return "\n\n".join(bloques)
