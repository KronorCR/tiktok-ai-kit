"""
pasos_llm.py -- Lógica de backend de los Pasos 3-5 (Desglose, Personajes, Escenarios).
Extraído de app_v2.py en Fase 5. No importa streamlit.
"""
from __future__ import annotations

import copy
import json
import time
from typing import Any, Callable, Optional

from constants import (
    OLLAMA_MODEL_MAIN, OLLAMA_MAX_RETRIES, OLLAMA_KEEPALIVE_S,
    DURACION_DEFAULT_S, ROLES_VALIDOS,
)
from historia import _ollama_chat_con_timeout, ensamblar_prompt_escenario
from ollama_client import is_available as _ollama_disponible


SCHEMA_DESGLOSE: dict[str, Any] = {

    "type": "object",

    "properties": {

        "characters": {

            "type": "array",

            "items": {

                "type": "object",

                "properties": {

                    "id": {"type": "string"},

                    "nombre": {"type": "string"},

                    "rasgo": {"type": "string"},

                    "rol": {

                        "type": "string",

                        "enum": ["protagonista", "antagonista", "secundario", "narrador"],

                    },

                    "edad_aparente": {"type": "string"},

                },

                "required": ["id", "nombre", "rasgo", "rol", "edad_aparente"],

            },

        },

        "hooks": {

            "type": "array",

            "items": {

                "type": "object",

                "properties": {

                    "id": {"type": "string"},

                    "categoria": {"type": "string"},

                    "texto_preview": {"type": "string"},

                    "dialogues": {

                        "type": "array",

                        "items": {

                            "type": "object",

                            "properties": {

                                "character_id": {"type": "string"},

                                "text": {"type": "string"},

                            },

                            "required": ["character_id", "text"],

                        },

                    },

                },

                "required": ["id", "categoria", "texto_preview", "dialogues"],

            },

        },

        "scenes": {

            "type": "array",

            "items": {

                "type": "object",

                "properties": {

                    "id": {"type": "integer"},

                    "titulo": {"type": "string"},

                    "duration_sec": {"type": "integer"},

                    "characters_present": {"type": "array", "items": {"type": "string"}},

                    "action": {"type": "string"},

                    "encuadre": {"type": "string"},

                    "escenario": {"type": "string"},

                    "dialogues": {

                        "type": "array",

                        "items": {

                            "type": "object",

                            "properties": {

                                "character_id": {"type": "string"},

                                "text": {"type": "string"},

                                "emocion": {"type": "string"},

                            },

                            "required": ["character_id", "text"],

                        },

                    },

                },

                "required": [

                    "id",

                    "titulo",

                    "duration_sec",

                    "characters_present",

                    "action",

                    "encuadre",

                    "escenario",

                    "dialogues",

                ],

            },

        },

        "has_cta": {"type": "boolean"},

        "selected_hook_id": {"type": "string"},

        "total_seconds": {"type": "integer"},

        "duracion_sugerida_s": {"type": "integer"},

        "duracion_motivo": {"type": "string"},

    },

    "required": ["characters", "hooks", "scenes", "selected_hook_id", "has_cta", "total_seconds"],

}


# ---------------------------------------------------------------------------
# Partición de desgloses largos en partes
# ---------------------------------------------------------------------------

def _calcular_partes(
    material_s: float,
    objetivo_s: float,
    tolerancia: float = 0.15,
) -> int:
    """Calcula cuántas partes necesita un desglose.

    Args:
        material_s: duración total del material (segundos).
        objetivo_s: duración objetivo por parte (segundos).
        tolerancia: fracción de objetivo por encima de la cual se añade una parte.
                    Por ejemplo con tolerancia=0.15 y objetivo=60s, hasta 69s cabe
                    en una sola parte; 70s ya requiere dos.

    Returns:
        Número de partes ≥ 1.

    Examples:
        >>> _calcular_partes(60, 60)       # exacto
        1
        >>> _calcular_partes(69, 60)       # dentro de la tolerancia
        1
        >>> _calcular_partes(70, 60)       # supera objetivo * (1 + tolerancia)
        2
        >>> _calcular_partes(180, 60)      # 3 partes iguales
        3
        >>> _calcular_partes(138, 60)      # 138 / 69 = 2.0 exacto → 2
        2
    """
    if objetivo_s <= 0:
        return 1
    umbral = objetivo_s * (1.0 + tolerancia)
    if material_s <= umbral:
        return 1
    # ceil(material_s / objetivo_s)
    return int(-(-material_s // objetivo_s))


def _tiempo_a_segundos(valor: Any, default: float = 0.0) -> float:
    """Convierte segundos numéricos o timestamps 'MM:SS.d' / 'HH:MM:SS.d' a float."""
    if valor is None or valor == "":
        return default
    if isinstance(valor, (int, float)):
        return float(valor)
    txt = str(valor).strip()
    if not txt:
        return default
    try:
        return float(txt)
    except ValueError:
        pass
    partes = txt.split(":")
    try:
        nums = [float(p.strip()) for p in partes]
    except ValueError:
        return default
    if len(nums) == 2:
        return nums[0] * 60.0 + nums[1]
    if len(nums) == 3:
        return nums[0] * 3600.0 + nums[1] * 60.0 + nums[2]
    return default


def _cortar_escenas_en_partes(
    scenes: list[dict],
    num_partes: int,
    planos_ficha: list[dict] | None = None,
) -> list[list[dict]]:
    """Divide una lista de escenas en ``num_partes`` partes de tamaño similar.

    El corte siempre ocurre en una frontera de escena. Si hay ``planos_ficha``
    con timestamps (inicio/fin), el corte se hace en la escena cuyo ``inicio``
    esté más cerca del punto de corte ideal; en caso contrario, se usa el índice
    de la lista.

    Args:
        scenes: lista de escenas del breakdown normalizado.
        num_partes: número de partes deseadas (≥ 1).
        planos_ficha: planos de la ficha maestra (pueden tener ``inicio``/``fin``).

    Returns:
        Lista de ``num_partes`` sublistas de escenas. Si ``num_partes == 1``
        devuelve ``[scenes]``.  Si ``num_partes > len(scenes)`` devuelve una
        sublista por escena.
    """
    if num_partes <= 1 or not scenes:
        return [scenes]

    # Construir mapa de duración acumulada por índice de escena
    durs = [max(4, int(s.get("duration_sec") or 6)) for s in scenes]
    total = sum(durs) or 1

    # Si los planos de la ficha tienen timestamps, usarlos para duraciones más precisas
    if planos_ficha:
        tiempos: list[float] = []
        for p in planos_ficha:
            fin = p.get("fin") or p.get("end")
            ini = p.get("inicio") or p.get("start") or 0
            if fin is not None:
                tiempos.append(_tiempo_a_segundos(fin) - _tiempo_a_segundos(ini))
        if tiempos and len(tiempos) == len(scenes):
            durs = [max(1.0, t) for t in tiempos]
            total = sum(durs) or 1

    # Calcular puntos de corte ideales (segundos acumulados)
    objetivo_por_parte = total / num_partes
    cortes_ideales = [objetivo_por_parte * i for i in range(1, num_partes)]

    # Acumulados por escena
    acumulados: list[float] = []
    acc = 0.0
    for d in durs:
        acc += d
        acumulados.append(acc)

    # Para cada corte ideal, elegir el índice de la frontera de escena más cercana
    indices_corte: list[int] = []
    for ideal in cortes_ideales:
        mejor_idx = min(range(len(acumulados)), key=lambda i: abs(acumulados[i] - ideal))
        # Evitar índices duplicados y el último (que dividiría en parte vacía)
        if mejor_idx not in indices_corte and mejor_idx < len(scenes) - 1:
            indices_corte.append(mejor_idx)

    # Construir sublistas
    indices_corte_sorted = sorted(set(indices_corte))
    partes: list[list[dict]] = []
    inicio = 0
    for idx in indices_corte_sorted:
        partes.append(scenes[inicio: idx + 1])
        inicio = idx + 1
    partes.append(scenes[inicio:])

    # Filtrar partes vacías
    partes = [p for p in partes if p]
    return partes


def regenerar_parte(proyecto: dict[str, Any], num_parte: int) -> dict[str, Any]:
    """
    Genera o regenera una parte específica del desglose multipart.
    
    Args:
        proyecto: Proyecto con breakdown que tiene partes pendientes
        num_parte: Número de parte a generar (1-based: 1, 2, 3...)
    
    Returns:
        dict con el breakdown de esa parte normalizado
    
    Raises:
        ValueError si la parte no existe o no hay grupos de planos guardados
    """
    breakdown = proyecto.get("breakdown")
    if not isinstance(breakdown, dict):
        raise ValueError("El proyecto no tiene un breakdown válido.")
    
    partes = breakdown.get("partes") or []
    num_partes = int(breakdown.get("num_partes", 1))
    
    if num_parte < 1 or num_parte > num_partes:
        raise ValueError(f"Parte {num_parte} inválida. El desglose tiene {num_partes} partes.")
    
    # Obtener grupos de planos guardados
    grupos_planos = breakdown.get("_grupos_planos")
    if not grupos_planos or len(grupos_planos) < num_parte:
        raise ValueError(
            f"No se encontraron los planos para la parte {num_parte}. "
            f"El desglose original debe regenerarse completamente."
        )
    
    planos_i = grupos_planos[num_parte - 1]
    
    # Calcular duración total del material original
    _planos_orq = breakdown.get("_planos_originales", [])
    if not _planos_orq:
        _planos_orq = proyecto.get("ficha_maestra", {}).get("planos", [])
    
    _material_s = sum(
        _tiempo_a_segundos(p.get("fin") or p.get("duracion_s"), 6.0) -
        _tiempo_a_segundos(p.get("inicio"), 0.0)
        for p in _planos_orq
    )
    if _material_s <= 0:
        _material_s = len(_planos_orq) * 6.0
    
    # Preparar request para esta parte específica
    from llm import orchestrator as _orch
    from llm.steps import build_desglose_request as _build, escenas_esperadas as _escenas_esperadas
    
    # FASE 1: Completar version_elegida antes de construir el request
    from historia import completar_version_canon
    _version_regen = proyecto.get("version_elegida") or {}
    if _version_regen:
        completar_version_canon(_version_regen, proyecto.get("ficha_maestra") or {})
    
    _ficha_orq = proyecto.get("ficha_maestra") or {}
    _dur_orq = int(proyecto.get("duracion_s") or 0) or None
    _estilo_veo_orq = (proyecto.get("estilo_data") or {}).get("veo") or {}
    _max_palabras_orq = _estilo_veo_orq.get("max_words_per_clip") or None
    _modo_orq = str(proyecto.get("modo") or "")
    _proyecto_id = proyecto.get("session_id")
    _session_id = proyecto.get("session_id")
    
    # Calcular duración por parte basada en MATERIAL real (no objetivo del usuario)
    _dur_por_parte = int(_material_s / num_partes) if num_partes > 0 else (_dur_orq or 72)
    _dur_por_parte = max(_dur_por_parte, 40)  # Mínimo 40s por parte
    
    _num_esc_i = _escenas_esperadas(_modo_orq, _dur_por_parte, planos_i)
    _dur_parte = max(_num_esc_i * 4, min(_dur_por_parte, _num_esc_i * 8))
    
    _req_i = _build(
        proyecto,
        provider="gemini",
        planos_parte=planos_i,
        num_parte=num_parte,
        total_partes=num_partes,
    )
    
    import logging as _log
    _log.getLogger(__name__).info(
        "Regenerando parte %d/%d con %d planos...",
        num_parte, num_partes, len(planos_i)
    )
    
    _resp_i = _orch.call(
        "desglose", _req_i,
        ficha=_ficha_orq,
        version=proyecto.get("version_elegida") or {},
        duracion_objetivo_s=_dur_parte,
        num_escenas_esperado=_num_esc_i,
        max_palabras_dialogo=_max_palabras_orq,
        modo=_modo_orq,
        planos_originales=planos_i,
        proyecto_id=_proyecto_id,
        session_id=_session_id,
    )
    
    if not isinstance(_resp_i.parsed_json, dict) or not _resp_i.parsed_json.get("scenes"):
        raise ValueError(
            f"La parte {num_parte} no pudo generarse. "
            f"El LLM no devolvió escenas válidas."
        )
    
    # FASE 2: Validar cambios aplicados ANTES de normalizar
    from llm.validators import validar_cambios_aplicados, formatear_divergencias_para_log
    _version_regen = proyecto.get("version_elegida") or {}
    _divergencias_regen = validar_cambios_aplicados(_version_regen, _resp_i.parsed_json, _modo_orq)
    if _divergencias_regen:
        _log.getLogger(__name__).warning(
            "Divergencias en Parte %d regenerada:\n%s",
            num_parte,
            formatear_divergencias_para_log(_divergencias_regen)
        )
        from telemetry import registrar_evento
        registrar_evento(
            paso="_regenerar_parte_orq",
            accion="validar_cambios",
            datos={
                "parte": num_parte,
                "num_divergencias": len(_divergencias_regen),
                "tipos": list(set(d["tipo"] for d in _divergencias_regen)),
            },
        )
    
    _bd_i = _normalizar_desglose(
        _resp_i.parsed_json,
        version_elegida=proyecto.get("version_elegida"),
        duracion_objetivo_s=_dur_parte,
        idioma=_detectar_idioma(proyecto),
    )
    
    # Re-numerar IDs de escena con offset acumulado
    _id_offset = 0
    for idx in range(num_parte - 1):
        parte_prev = partes[idx] if idx < len(partes) else {}
        _id_offset += len(parte_prev.get("scenes", []))
    
    for _sc in _bd_i.get("scenes", []):
        _sc["id"] = _id_offset + int(_sc.get("id", 1))
    
    _log.getLogger(__name__).info(
        "Parte %d/%d generada exitosamente con %d escenas.",
        num_parte, num_partes, len(_bd_i.get("scenes", []))
    )
    
    return _bd_i


def _detectar_idioma(proyecto: dict[str, Any]) -> str:
    """Detecta el idioma del proyecto inspeccionando sus campos de texto.

    Heuristica ligera: si cualquier campo de texto contiene caracteres
    exclusivos del español (tildes, ñ, ¿, ¡) se asume español. En caso
    contrario se devuelve "en" (inglés) para usar hooks en inglés.
    Devuelve "es" o "en".
    """
    import re
    _PATRON_ES = re.compile(r"[áéíóúüñÁÉÍÓÚÜÑ¿¡]")
    campos = []
    version = proyecto.get("version_elegida") or {}
    ficha = proyecto.get("ficha_maestra") or {}
    for src in (version, ficha):
        for v in src.values():
            if isinstance(v, str):
                campos.append(v)
    texto = " ".join(campos)
    return "es" if _PATRON_ES.search(texto) else "en"


_HOOKS_FALLBACK: dict[str, list[dict]] = {
    "es": [
        {"id": "H1", "categoria": "reproche/aviso",
         "texto_preview": "¿Qué está pasando aquí?"},
        {"id": "H2", "categoria": "pregunta/amenaza",
         "texto_preview": "¿Qué harías si te pasara justo hoy?"},
        {"id": "H3", "categoria": "revelación/cuestión",
         "texto_preview": "Nadie esperaba lo que ocurrió después."},
    ],
    "en": [
        {"id": "H1", "categoria": "hook/question",
         "texto_preview": "Wait — what just happened?"},
        {"id": "H2", "categoria": "challenge/threat",
         "texto_preview": "What would you do if this happened to you today?"},
        {"id": "H3", "categoria": "reveal/twist",
         "texto_preview": "Nobody saw this coming."},
    ],
}


def _normalizar_desglose(

    raw: dict[str, Any],

    version_elegida: Optional[dict[str, Any]] = None,

    selected_hook_id: Optional[str] = None,

    duracion_objetivo_s: Optional[int] = None,

    idioma: str = "es",

    preserve_from: Optional[dict[str, Any]] = None,

) -> dict[str, Any]:

    """Normaliza la respuesta del LLM al contrato de `breakdown` del SPEC UI V2.
    
    Args:
        preserve_from: breakdown original del que preservar campos multipart
                       (partes, num_partes, parte_activa).
    """
    
    # Guard defensivo: validar que raw sea un dict válido
    if not isinstance(raw, dict):
        raise ValueError(
            f"_normalizar_desglose recibió un argumento inválido (tipo: {type(raw).__name__}). "
            f"Se esperaba un dict con estructura de desglose."
        )
    
    if not raw.get("scenes"):
        raise ValueError(
            f"_normalizar_desglose recibió un dict sin 'scenes'. "
            f"Claves presentes: {list(raw.keys())}. "
            f"El desglose no puede normalizarse sin escenas."
        )

    chars_raw = raw.get("characters") or []

    characters: list[dict[str, str]] = []
    
    # P4 FIX: Construir mapa de especies desde version_elegida para preservarlas
    especies_map: dict[str, str] = {}
    if isinstance(version_elegida, dict):
        for p in (version_elegida.get("personajes") or []):
            pid = str(p.get("id") or "").strip().upper()
            # Prioridad: especie_o_tipo > especie > tipo_personaje
            especie = (
                p.get("especie_o_tipo")
                or p.get("especie")
                or p.get("tipo_personaje")
                or ""
            )
            if pid and especie:
                especies_map[pid] = str(especie).strip()

    for idx, ch in enumerate(chars_raw, start=1):

        if not isinstance(ch, dict):

            continue

        rol = str(ch.get("rol") or "secundario").strip().lower()

        if rol not in ROLES_VALIDOS:

            rol = "protagonista" if idx == 1 else "secundario"
        
        # P4 FIX: Preservar especie de version_elegida si el LLM no la devolvió o devolvió "N/A"
        char_id = str(ch.get("id") or f"P{idx}").strip().upper()
        especie_llm = str(ch.get("especie") or ch.get("species") or ch.get("type") or "").strip()
        
        if not especie_llm or especie_llm.upper() == "N/A":
            # LLM no devolvió especie válida, usar la de version_elegida
            especie_final = especies_map.get(char_id, "N/A")
        else:
            especie_final = especie_llm

        characters.append(

            {

                "id": str(ch.get("id") or f"P{idx}").strip(),

                "nombre": str(ch.get("nombre") or f"Personaje {idx}").strip(),

                "rasgo": str(ch.get("rasgo") or "rasgo distintivo").strip(),

                "rol": rol,

                "edad_aparente": str(ch.get("edad_aparente") or "25 años").strip(),
                
                # P4 FIX: Agregar campo especie preservado
                "especie": especie_final,

            }

        )

    if not characters and isinstance(version_elegida, dict):

        for idx, p in enumerate(version_elegida.get("personajes") or [], start=1):

            rol = str(p.get("rol") or "protagonista").strip().lower()

            if rol not in ROLES_VALIDOS:

                rol = "secundario"
            
            # P4 FIX: Preservar especie también en fallback
            especie = (
                p.get("especie_o_tipo")
                or p.get("especie")
                or p.get("tipo_personaje")
                or "N/A"
            )

            characters.append(

                {

                    "id": str(p.get("id") or f"P{idx}").strip(),

                    "nombre": str(p.get("nombre") or f"Personaje {idx}").strip(),

                    "rasgo": str(p.get("rasgo_visual") or "rasgo principal").strip(),

                    "rol": rol,

                    "edad_aparente": "25 años",
                    
                    "especie": str(especie).strip(),

                }

            )

    char_default_id = characters[0]["id"] if characters else "P1"

    hooks: list[dict[str, Any]] = []

    cats_default = ("reproche/aviso", "pregunta/amenaza", "revelación/cuestión")

    for idx, hk in enumerate(raw.get("hooks") or [], start=1):

        if not isinstance(hk, dict):

            continue

        dlgs_hk: list[dict[str, str]] = []

        for d in hk.get("dialogues") or []:

            if isinstance(d, dict) and str(d.get("text") or "").strip():

                dlgs_hk.append(

                    {

                        "character_id": str(d.get("character_id") or char_default_id).strip(),

                        "text": str(d.get("text") or "").strip(),

                    }

                )

        preview = str(hk.get("texto_preview") or "").strip()

        if not dlgs_hk and preview:

            dlgs_hk = [{"character_id": char_default_id, "text": preview}]

        if not preview and dlgs_hk:

            preview = dlgs_hk[0]["text"]

        hooks.append(

            {

                "id": str(hk.get("id") or f"H{idx}").strip(),

                "categoria": str(

                    hk.get("categoria") or cats_default[(idx - 1) % len(cats_default)]

                ).strip(),

                "texto_preview": preview or f"Gancho {idx}",

                "dialogues": dlgs_hk,

            }

        )

    if not hooks:

        gancho = str((version_elegida or {}).get("gancho_final") or (
            "¿Qué está pasando aquí?" if idioma == "es" else "Wait — what just happened?"
        ))

        _base_hooks = _HOOKS_FALLBACK.get(idioma, _HOOKS_FALLBACK["es"])
        hooks = [
            {
                "id": h["id"],
                "categoria": h["categoria"],
                "texto_preview": gancho if h["id"] == "H1" else h["texto_preview"],
                "dialogues": [{"character_id": char_default_id,
                                "text": gancho if h["id"] == "H1" else h["texto_preview"]}],
            }
            for h in _base_hooks
        ]

    hook_ids = [h["id"] for h in hooks]

    hook_elegido_id = (

        selected_hook_id

        if selected_hook_id in hook_ids

        else (str(raw.get("selected_hook_id") or "") if str(raw.get("selected_hook_id") or "") in hook_ids else hooks[0]["id"])

    )

    scenes: list[dict[str, Any]] = []

    for idx, sc in enumerate(raw.get("scenes") or [], start=1):

        if not isinstance(sc, dict):

            continue

        try:

            dur = int(sc.get("duration_sec") or 8)

        except (TypeError, ValueError):

            dur = 8

        dur = max(4, min(15, dur))

        presentes = [str(x).strip() for x in (sc.get("characters_present") or []) if str(x).strip()]

        if not presentes:

            presentes = [char_default_id]

        dlgs = [

            {

                "character_id": str(d.get("character_id") or presentes[0]).strip(),

                "text": str(d.get("text") or "").strip(),

            }

            for d in (sc.get("dialogues") or [])

            if isinstance(d, dict)

        ]

        scenes.append(

            {

                "id": idx,

                "titulo": str(sc.get("titulo") or f"Escena {idx}").strip(),

                "duration_sec": dur,

                "characters_present": presentes,

                "action": str(sc.get("action") or "Acción en escena.").strip(),

                "encuadre": str(sc.get("encuadre") or "plano medio").strip(),

                "escenario": str(sc.get("escenario") or "Escenario principal").strip(),

                "dialogues": dlgs,

            }

        )

    if not scenes:

        hook_sel = next((h for h in hooks if h["id"] == hook_elegido_id), hooks[0])

        scenes = [

            {

                "id": 1,

                "titulo": "Apertura",

                "duration_sec": 8,

                "characters_present": [char_default_id],

                "action": str((version_elegida or {}).get("sinopsis") or "Inicio de la escena."),

                "encuadre": "primer plano",

                "escenario": "Escenario principal",

                "dialogues": copy.deepcopy(hook_sel["dialogues"]),

            }

        ]

    elif not scenes[0]["dialogues"]:

        hook_sel = next((h for h in hooks if h["id"] == hook_elegido_id), hooks[0])

        scenes[0]["dialogues"] = copy.deepcopy(hook_sel["dialogues"])

    total_sec = sum(s["duration_sec"] for s in scenes)
    total_sec_original = total_sec  # para el aviso multipart (antes del guard)

    # Guard de duración bidireccional: re-escala si el total se aleja más del 15% del objetivo.
    # Luego aplica el tope duro de 8s; si una escena lo supera, la marca como recortada.
    if duracion_objetivo_s and scenes:
        objetivo = int(duracion_objetivo_s)
        if total_sec > 0 and not (objetivo * 0.85 <= total_sec <= objetivo * 1.15):
            factor = objetivo / total_sec
            for s in scenes:
                s["duration_sec"] = max(4, int(round(s["duration_sec"] * factor)))
            total_sec = sum(s["duration_sec"] for s in scenes)
    # Tope duro de 8s por escena. Si el LLM devolvió más, marcar la escena.
    for s in scenes:
        raw_dur = int(s.get("duration_sec") or 6)
        if raw_dur > 8:
            s["duration_sec"] = 8
            s["_recortada"] = True   # señal para el chat y el revisor
        else:
            s["duration_sec"] = max(4, raw_dur)
    total_sec = sum(s["duration_sec"] for s in scenes)

    # ✅ AUTO-AJUSTE: Si el desglose es muy corto, escalar duraciones proporcionalmente
    aviso_tope_corto: Optional[str] = None
    if duracion_objetivo_s and scenes:
        _obj = int(duracion_objetivo_s)
        if _obj > 0 and total_sec < _obj * 0.85:
            _deficit = _obj - total_sec
            # Calcular factor de escalado para alcanzar el objetivo
            _factor = min(_obj / total_sec if total_sec > 0 else 1.5, 1.5)  # máx 1.5x
            
            # Escalar cada escena proporcionalmente
            for s in scenes:
                _dur_original = s["duration_sec"]
                _dur_escalada = int(round(_dur_original * _factor))
                # Respetar límites: mín 6s, máx 10s
                s["duration_sec"] = max(6, min(10, _dur_escalada))
                s["_ajustada"] = True  # Marcar que fue ajustada
            
            # Recalcular total después del ajuste
            _total_ajustado = sum(s["duration_sec"] for s in scenes)
            _mejora = _total_ajustado - total_sec
            
            if _total_ajustado >= _obj * 0.90:
                # Ajuste exitoso: alcanzó el 90% del objetivo
                aviso_tope_corto = (
                    f"ℹ️ Ajuste automático: las {len(scenes)} escenas se escalaron de {total_sec}s "
                    f"a {_total_ajustado}s (objetivo: {_obj}s, factor: {_factor:.2f}x). "
                    f"Puedes editar duraciones individuales si lo necesitas."
                )
            else:
                # Ajuste insuficiente: necesita más escenas
                aviso_tope_corto = (
                    f"⚠️ Ajuste limitado: se escaló de {total_sec}s a {_total_ajustado}s "
                    f"(objetivo: {_obj}s, déficit: {_obj - _total_ajustado}s). "
                    f"El límite de 10s/escena impidió alcanzar el objetivo. "
                    f"Recomendación: regenera con más escenas o ajusta el objetivo."
                )
            
            # Actualizar total_sec con el valor ajustado
            total_sec = _total_ajustado

    seq_summary = " → ".join(f"Escena {s['id']}" for s in scenes)

    # Advertencia de multipart: si el total ORIGINAL supera el objetivo en más del 15%.
    # Usa total_sec_original (antes del guard) para que el aviso refleje el material real.
    partes_sugeridas: int = 1
    aviso_multipart: Optional[str] = None
    
    # ✅ MEJORA 2: Respetar elección del usuario en Paso 0 (prioridad máxima)
    partes_previas = (preserve_from or {}).get("num_partes")
    
    if partes_previas and partes_previas > 1:
        # Usuario ya eligió en Paso 0 basándose en duración objetivo
        partes_sugeridas = partes_previas
        aviso_multipart = (
            f"✅ Manteniendo {partes_previas} partes según tu configuración inicial "
            f"({duracion_objetivo_s or '?'}s objetivo). "
            f"Esta historia tiene {len(scenes)} escenas ({total_sec_original}s material real)."
        )
    
    # ✅ Calcular automáticamente solo si NO hay elección previa
    elif duracion_objetivo_s:
        _objetivo = int(duracion_objetivo_s)
        if _objetivo > 0 and total_sec_original > _objetivo * 1.15:
            partes_sugeridas = _calcular_partes(total_sec_original, _objetivo)
            aviso_multipart = (
                f"ℹ️ Esta historia tiene {len(scenes)} escenas "
                f"({total_sec_original}s duración total). "
                f"Tu objetivo es {_objetivo}s. "
                f"Se recomienda dividirla en {partes_sugeridas} partes con continuidad "
                f"para mantener escenas de 6-8s."
            )

    result = {

        "characters": characters,

        "hooks": hooks,

        "selected_hook_id": hook_elegido_id,

        "scenes": scenes,

        "has_cta": bool(raw.get("has_cta", True)),

        "total_seconds": total_sec,

        "sequence_summary": seq_summary,

        "partes_sugeridas": partes_sugeridas,

        "aviso_multipart": aviso_multipart,
        "aviso_tope_corto": aviso_tope_corto,
        "duracion_sugerida_s": (
            int(raw["duracion_sugerida_s"])
            if str(raw.get("duracion_sugerida_s") or "").strip().isdigit()
            and int(raw["duracion_sugerida_s"]) > 0
            else None
        ),
        "duracion_motivo": str(raw.get("duracion_motivo") or "").strip(),

    }

    # Preservar estado multipart del breakdown original si existe
    if preserve_from:
        for key in ("partes", "num_partes", "parte_activa"):
            if key in preserve_from:
                result[key] = preserve_from[key]

    return result


def _construir_prompt_desglose(proyecto: dict[str, Any]) -> list[dict[str, str]]:
    """Wrapper de compatibilidad: delega en build_desglose_request (fuente única).

    build_desglose_request es el constructor canónico del prompt de desglose.
    Esta función convierte su LLMRequest en el formato de mensajes que espera Ollama,
    para que el respaldo Ollama y el camino principal (orquestador Gemini) usen
    exactamente el mismo prompt.
    """
    from llm.steps import build_desglose_request as _build_desglose
    req = _build_desglose(proyecto, provider="ollama")
    return [
        {"role": "system", "content": req.system},
        {"role": "user",   "content": req.prompt},
    ]

def generar_desglose_ollama(

    proyecto: dict[str, Any],

    chat_fn: Optional[Callable[..., Any]] = None,

) -> dict[str, Any]:

    """Genera el desglose vía orquestador LLM (Gemini solo; output largo).

    Si el material supera el objetivo en más del 15%, calcula cuántas partes
    necesita y hace una llamada al LLM por parte, luego fusiona los resultados
    en un único breakdown con ``partes`` como lista de desgloses individuales.
    """

    if chat_fn is None:

        try:

            from llm import orchestrator as _orch

            from llm.steps import build_desglose_request as _build

            _ficha_orq = proyecto.get("ficha_maestra") or {}
            _planos_orq = _ficha_orq.get("planos") or []
            _dur_orq = int(proyecto.get("duracion_s") or 0) or None
            _estilo_veo_orq = (proyecto.get("estilo_data") or {}).get("veo") or {}
            _max_palabras_orq = _estilo_veo_orq.get("max_words_per_clip") or None

            # ── Calcular número de partes ──────────────────────────────────
            _num_partes = 1
            _modo_orq = str(proyecto.get("modo") or "")
            _sugerencia_duracion: dict[str, Any] | None = None
            
            if _dur_orq and _planos_orq and _modo_orq not in ("nueva_historia", "segunda_parte"):
                # segunda_parte y nueva_historia siempre generan escenas nuevas desde la
                # sinopsis (no desde los planos del video original), por lo que el material
                # del video anterior nunca determina el numero de partes.
                _material_s = sum(
                    _tiempo_a_segundos(p.get("fin") or p.get("duracion_s"), 6.0) -
                    _tiempo_a_segundos(p.get("inicio"), 0.0)
                    for p in _planos_orq
                )
                if _material_s <= 0:
                    _material_s = len(_planos_orq) * 6.0
                
                # NUEVO: Lógica inteligente de decisión
                _diferencia_s = abs(_material_s - float(_dur_orq))
                _diferencia_pct = (_diferencia_s / float(_dur_orq)) * 100 if _dur_orq > 0 else 0
                
                # Si la diferencia es < 50% del objetivo, intentar acomodar en 1 parte
                if _diferencia_pct < 50:
                    _num_partes = 1
                    # Guardar sugerencia para mostrar al usuario (opcional)
                    if _diferencia_pct > 20:
                        _sugerencia_duracion = {
                            "material_original_s": int(_material_s),
                            "duracion_seleccionada_s": _dur_orq,
                            "diferencia_s": int(_diferencia_s),
                            "diferencia_pct": round(_diferencia_pct, 1),
                            "recomendacion": "acomodar" if _material_s > _dur_orq else "usar_completo",
                            "mensaje": (
                                f"Tu video dura {int(_material_s)}s pero seleccionaste {_dur_orq}s. "
                                f"Se intentará acomodar el contenido (puede perder {'algunas escenas' if _material_s > _dur_orq else 'potencial'}). "
                                f"Sugerencia: {'usar ' + str(int(_material_s)) + 's completos' if _material_s > _dur_orq else 'considerar ' + str(int(_material_s)) + 's'}."
                            )
                        }
                else:
                    # Diferencia >= 50%: dividir en partes
                    _num_partes = _calcular_partes(_material_s, float(_dur_orq))
                    _sugerencia_duracion = {
                        "material_original_s": int(_material_s),
                        "duracion_seleccionada_s": _dur_orq,
                        "diferencia_s": int(_diferencia_s),
                        "diferencia_pct": round(_diferencia_pct, 1),
                        "recomendacion": "dividir",
                        "num_partes": _num_partes,
                        "mensaje": (
                            f"La diferencia entre tu video ({int(_material_s)}s) y la duración seleccionada ({_dur_orq}s) "
                            f"es muy grande ({round(_diferencia_pct, 1)}%). Se dividirá en {_num_partes} partes."
                        )
                    }
            # nueva_historia / segunda_parte: sin planos reales, siempre una parte

            if _num_partes <= 1:
                # ── Flujo original: una sola llamada ──────────────────────
                from llm.steps import escenas_esperadas as _escenas_esperadas
                
                # FASE 1: Completar version_elegida antes de construir el request
                from historia import completar_version_canon
                _version_orq = proyecto.get("version_elegida") or {}
                if _version_orq:
                    completar_version_canon(_version_orq, _ficha_orq)
                
                _num_escenas_orq = _escenas_esperadas(_modo_orq, _dur_orq or 72, _planos_orq) if _dur_orq else None
                _req = _build(proyecto, provider="gemini")
                
                # Contexto para métricas
                _proyecto_id = proyecto.get("session_id")
                _session_id = proyecto.get("session_id")
                
                _resp = _orch.call(
                    "desglose", _req,
                    ficha=_ficha_orq,
                    version=proyecto.get("version_elegida") or {},
                    duracion_objetivo_s=_dur_orq,
                    num_escenas_esperado=_num_escenas_orq,
                    max_palabras_dialogo=_max_palabras_orq,
                    modo=_modo_orq,
                    planos_originales=_planos_orq,
                    proyecto_id=_proyecto_id,
                    session_id=_session_id,
                )
                
                # Validar que el LLM devolvió un resultado válido
                if not isinstance(_resp.parsed_json, dict):
                    raise ValueError(
                        f"El LLM devolvió un resultado inválido (tipo: {type(_resp.parsed_json).__name__}). "
                        f"Provider usado: {_resp.provider}. Reintenta o cambia de modelo."
                    )
                
                if not _resp.parsed_json.get("scenes"):
                    raise ValueError(
                        f"El LLM no devolvió escenas en el desglose. "
                        f"Provider usado: {_resp.provider}. "
                        f"Respuesta recibida: {list(_resp.parsed_json.keys()) if isinstance(_resp.parsed_json, dict) else 'N/A'}. "
                        f"Reintenta o cambia de modelo en Configuración avanzada."
                    )
                
                _parsed_desg = _resp.parsed_json
                
                # FASE 5: Revisión completa con validación de especies
                try:
                    from llm.revisor import revisar_desglose_completo
                    _ver_d = proyecto.get("version_elegida") or {}
                    
                    _ok_d, _inst_d = revisar_desglose_completo(
                        _parsed_desg,
                        _ver_d,
                        provider_generador=_resp.provider
                    )
                    
                    if not _ok_d and _inst_d:
                        from llm.orchestrator import _with_hint as _wh
                        import logging as _log_rev
                        _log_rev.getLogger(__name__).info(
                            "FASE 5: Regenerando desglose con corrección automática: %s",
                            _inst_d[:100]
                        )
                        
                        _resp_d2 = _orch.call(
                            "desglose", _wh(_req, [_inst_d]),
                            ficha=_ficha_orq,
                            version=_ver_d,
                            duracion_objetivo_s=_dur_orq,
                            num_escenas_esperado=_num_escenas_orq,
                            max_palabras_dialogo=_max_palabras_orq,
                            modo=_modo_orq,
                            planos_originales=_planos_orq,
                            proyecto_id=_proyecto_id,
                            session_id=_session_id,
                        )
                        if isinstance(_resp_d2.parsed_json, dict) and _resp_d2.parsed_json.get("scenes"):
                            # Re-evaluar la segunda pasada
                            _ok_d2, _ = revisar_desglose_completo(
                                _resp_d2.parsed_json,
                                _ver_d,
                                provider_generador=_resp_d2.provider
                            )
                            if _ok_d2:
                                _parsed_desg = _resp_d2.parsed_json
                except Exception:  # noqa: BLE001
                    pass
                
                # FASE 2: Validar cambios aplicados ANTES de normalizar
                from llm.validators import validar_cambios_aplicados, formatear_divergencias_para_log
                _divergencias = validar_cambios_aplicados(_ver_d, _parsed_desg, _modo_orq)
                
                # FASE 4: Guardar divergencias en el breakdown para mostrar en UI
                _breakdown_con_warnings = _normalizar_desglose(
                    _parsed_desg,
                    version_elegida=proyecto.get("version_elegida"),
                    duracion_objetivo_s=_dur_orq,
                    idioma=_detectar_idioma(proyecto),
                )
                _breakdown_con_warnings["_divergencias"] = _divergencias
                
                # NUEVO: Agregar sugerencia de duración si existe
                if _sugerencia_duracion:
                    _breakdown_con_warnings["_sugerencia_duracion"] = _sugerencia_duracion
                
                if _divergencias:
                    import logging as _log_val
                    _log_val.getLogger(__name__).warning(
                        "Divergencias detectadas en desglose:\n%s",
                        formatear_divergencias_para_log(_divergencias)
                    )
                    # Registrar en telemetría
                    from telemetry import registrar_evento
                    registrar_evento(
                        paso="generar_desglose_ollama",
                        accion="validar_cambios",
                        datos={
                            "num_divergencias": len(_divergencias),
                            "tipos": list(set(d["tipo"] for d in _divergencias)),
                            "severidades": list(set(d["severidad"] for d in _divergencias)),
                        },
                    )
                
                return _breakdown_con_warnings

            else:
                # ── Flujo multipart: N llamadas, una por parte (PROGRESIVO) ─────────────
                import logging as _log
                _log.getLogger(__name__).info(
                    "generar_desglose_ollama: %d partes detectadas (%s planos). Generando solo Parte 1.",
                    _num_partes, len(_planos_orq),
                )

                # Crear escenas «fantasma» para que _cortar_escenas_en_partes
                # pueda usar los timestamps de los planos.
                _escenas_proxy = [
                    {"id": p.get("id", i), "duration_sec": max(4, int(
                        (_tiempo_a_segundos(p.get("fin"), 6.0) - _tiempo_a_segundos(p.get("inicio"), 0.0)) or 6
                    ))}
                    for i, p in enumerate(_planos_orq)
                ]
                _grupos_escenas = _cortar_escenas_en_partes(
                    _escenas_proxy, _num_partes, planos_ficha=_planos_orq
                )
                # Mapear grupos de escenas proxy → grupos de planos reales
                _grupos_planos: list[list[dict]] = []
                _idx = 0
                for grupo in _grupos_escenas:
                    _grupos_planos.append(_planos_orq[_idx: _idx + len(grupo)])
                    _idx += len(grupo)

                # CAMBIO: Solo generar Parte 1, las demás quedan pendientes
                _partes_breakdown: list[dict[str, Any]] = []
                _proyecto_id = proyecto.get("session_id")
                _session_id = proyecto.get("session_id")
                
                # Calcular duración real por parte basada en el MATERIAL (no el objetivo)
                _dur_por_parte = int(_material_s / _num_partes) if _num_partes > 0 else (_dur_orq or 72)
                # Asegurar mínimo de 40s por parte
                _dur_por_parte = max(_dur_por_parte, 40)
                
                # Solo procesar la primera parte
                _planos_i = _grupos_planos[0]
                _i = 1
                from llm.steps import escenas_esperadas as _escenas_esperadas
                
                # FASE 1: Completar version_elegida antes de construir el request
                from historia import completar_version_canon
                _version_orq_mp = proyecto.get("version_elegida") or {}
                if _version_orq_mp:
                    completar_version_canon(_version_orq_mp, _ficha_orq)
                
                _num_esc_i = _escenas_esperadas(_modo_orq, _dur_por_parte, _planos_i)
                _dur_parte = max(_num_esc_i * 4, min(_dur_por_parte, _num_esc_i * 8))  # max 8s por escena
                
                _req_i = _build(
                    proyecto,
                    provider="gemini",
                    planos_parte=_planos_i,
                    num_parte=_i,
                    total_partes=_num_partes,
                )
                try:
                    _resp_i = _orch.call(
                        "desglose", _req_i,
                        ficha=_ficha_orq,
                        version=proyecto.get("version_elegida") or {},
                        duracion_objetivo_s=_dur_parte,
                        num_escenas_esperado=_num_esc_i,
                        max_palabras_dialogo=_max_palabras_orq,
                        modo=_modo_orq,
                        planos_originales=_planos_i,
                        proyecto_id=_proyecto_id,
                        session_id=_session_id,
                    )
                    if isinstance(_resp_i.parsed_json, dict) and _resp_i.parsed_json.get("scenes"):
                        # FASE 2: Validar cambios aplicados ANTES de normalizar
                        from llm.validators import validar_cambios_aplicados, formatear_divergencias_para_log
                        _version_mp = proyecto.get("version_elegida") or {}
                        _divergencias_mp = validar_cambios_aplicados(_version_mp, _resp_i.parsed_json, _modo_orq)
                        if _divergencias_mp:
                            _log.getLogger(__name__).warning(
                                "Divergencias en Parte 1:\n%s",
                                formatear_divergencias_para_log(_divergencias_mp)
                            )
                            from telemetry import registrar_evento
                            registrar_evento(
                                paso="generar_desglose_ollama_multipart",
                                accion="validar_cambios",
                                datos={
                                    "parte": 1,
                                    "num_divergencias": len(_divergencias_mp),
                                    "tipos": list(set(d["tipo"] for d in _divergencias_mp)),
                                },
                            )
                        
                        _bd_i = _normalizar_desglose(
                            _resp_i.parsed_json,
                            version_elegida=proyecto.get("version_elegida"),
                            duracion_objetivo_s=_dur_parte,
                            idioma=_detectar_idioma(proyecto),
                        )
                        # FASE 4: Guardar divergencias en el breakdown
                        _bd_i["_divergencias"] = _divergencias_mp
                        _partes_breakdown.append(_bd_i)
                        
                        # Crear partes 2 y 3 como "pendientes" (sin escenas aún)
                        for _j in range(2, _num_partes + 1):
                            _partes_breakdown.append({
                                "scenes": [],
                                "_estado": "pendiente",
                                "_parte": _j,
                                "_planos": _grupos_planos[_j - 1],  # Guardar planos para generar luego
                            })
                        
                        _log.getLogger(__name__).info(
                            "Parte 1 generada exitosamente. Partes %d-%d marcadas como pendientes.",
                            2, _num_partes
                        )
                    else:
                        import logging as _log2
                        _log2.getLogger(__name__).warning(
                            "generar_desglose_ollama parte 1/%d: LLM no devolvió scenes.", _num_partes
                        )
                        _partes_breakdown.append({"scenes": [], "_estado": "fallida", "_parte": 1})
                except Exception as _err_i:  # noqa: BLE001
                    import logging as _log3
                    _log3.getLogger(__name__).warning(
                        "generar_desglose_ollama parte 1/%d falló: %s", _num_partes, _err_i
                    )
                    _partes_breakdown.append({"scenes": [], "_estado": "fallida", "_parte": 1, "_error": str(_err_i)})

                if _partes_breakdown and _partes_breakdown[0].get("scenes"):
                    # Parte 1 exitosa
                    _bd_parte1 = _partes_breakdown[0]
                    
                    # Re-numerar IDs solo de Parte 1
                    for _sc in _bd_parte1.get("scenes", []):
                        # IDs ya vienen correctos de _normalizar_desglose
                        pass
                    
                    # Preparar resultado con Parte 1 activa y resto pendiente
                    _partes_limpias = [
                        {k: v for k, v in bd.items() if k not in ("partes", "num_partes", "parte_activa")}
                        for bd in _partes_breakdown
                    ]
                    _resultado = copy.deepcopy(_partes_limpias[0])
                    _resultado["partes"] = _partes_limpias
                    _resultado["num_partes"] = _num_partes
                    _resultado["parte_activa"] = 1
                    _resultado["_grupos_planos"] = _grupos_planos  # Guardar para generación futura
                    return _resultado
                else:
                    raise ValueError(
                        f"La Parte 1 del desglose no pudo generarse. "
                        f"Verifica las API keys de los modelos LLM o reintenta."
                    )

        except Exception as _orch_err:  # noqa: BLE001

            import logging as _log
            _log.getLogger(__name__).warning(
                "generar_desglose_ollama: orquestador falló (%s: %s).",
                type(_orch_err).__name__, _orch_err,
            )
            raise RuntimeError(
                f"El desglose no pudo generarse: {type(_orch_err).__name__}: {_orch_err}. "
                "Revisa la conexión con el modelo y vuelve a intentarlo."
            ) from _orch_err

    # Generar sin orquestador (Ollama local)
    mensajes = _construir_prompt_desglose(proyecto)

    ultimo_error: Optional[Exception] = None

    for intento in range(1, OLLAMA_MAX_RETRIES + 1):

        kwargs = {

            "model": OLLAMA_MODEL_MAIN,

            "messages": mensajes,

            "format": SCHEMA_DESGLOSE,

            "options": {"temperature": 0.3},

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

                raise ValueError("El desglose devuelto no es un objeto JSON.")

            _bd_norm = _normalizar_desglose(crudo, version_elegida=proyecto.get("version_elegida"), duracion_objetivo_s=proyecto.get("duracion_s"), idioma=_detectar_idioma(proyecto))

            # Si el guard de duración dejó el total por debajo del 85% del objetivo,
            # reintentar con instrucción numérica (si quedan intentos).
            if _bd_norm.get("aviso_tope_corto") and intento < OLLAMA_MAX_RETRIES:
                _obj = int(proyecto.get("duracion_s") or 0)
                _total = int(_bd_norm.get("total_seconds") or 0)
                _deficit = _obj - _total
                _n_escenas_extra = max(1, (_deficit + 7) // 8)
                raise ValueError(
                    f"Desglose corto: suma {_total}s de objetivo {_obj}s. "
                    f"Faltan {_deficit}s: añade {_n_escenas_extra} escena(s) más."
                )

            return _bd_norm

        except Exception as exc:  # noqa: BLE001

            ultimo_error = exc

            if intento < OLLAMA_MAX_RETRIES:

                time.sleep(0.5)

    raise RuntimeError(f"No se pudo generar el desglose con Ollama: {ultimo_error}")


def regenerar_parte(proyecto: dict[str, Any], num_parte: int) -> dict[str, Any]:
    """Regenera una sola parte del desglose multipart y la devuelve normalizada.

    Llama al orquestador con los planos que corresponden a ``num_parte``,
    preservando los mismos argumentos que ``generar_desglose_ollama`` usa
    en el flujo multipart.  El caller es responsable de escribir el resultado
    en ``proyecto["breakdown"]["partes"][num_parte - 1]`` y persistir la sesión.

    Args:
        proyecto: diccionario de sesión con ``breakdown``, ``ficha_maestra``,
                  ``version_elegida``, ``estilo_data`` y ``duracion_s``.
        num_parte: índice 1-based de la parte a regenerar (1 = primera parte).

    Returns:
        Breakdown normalizado de la parte regenerada.

    Raises:
        ValueError: si ``num_parte`` está fuera de rango o no hay partes.
        RuntimeError: si el orquestador falla o el LLM no devuelve escenas.
    """
    from llm import orchestrator as _orch
    from llm.steps import build_desglose_request as _build, escenas_esperadas as _esc_esp

    breakdown = proyecto.get("breakdown") or {}
    partes = breakdown.get("partes") or []
    num_partes = int(breakdown.get("num_partes") or len(partes))

    if not partes:
        raise ValueError("El proyecto no tiene desglose multipart.")
    if num_parte < 1 or num_parte > num_partes:
        raise ValueError(f"num_parte={num_parte} fuera de rango (1–{num_partes}).")

    _ficha = proyecto.get("ficha_maestra") or {}
    _planos = _ficha.get("planos") or []
    _dur = int(proyecto.get("duracion_s") or 0) or None
    _modo = str(proyecto.get("modo") or "")
    _estilo_veo = (proyecto.get("estilo_data") or {}).get("veo") or {}
    _max_palabras = _estilo_veo.get("max_words_per_clip") or None

    # Recortar los planos que corresponden a esta parte usando el mismo
    # algoritmo de _cortar_escenas_en_partes que el flujo original.
    _escenas_proxy = [
        {"id": p.get("id", i), "duration_sec": max(4, int(
            (_tiempo_a_segundos(p.get("fin"), 6.0) - _tiempo_a_segundos(p.get("inicio"), 0.0)) or 6
        ))}
        for i, p in enumerate(_planos)
    ]
    _grupos_escenas = _cortar_escenas_en_partes(
        _escenas_proxy, num_partes, planos_ficha=_planos
    )
    _grupos_planos: list[list[dict]] = []
    _idx = 0
    for grupo in _grupos_escenas:
        _grupos_planos.append(_planos[_idx: _idx + len(grupo)])
        _idx += len(grupo)

    _planos_parte = _grupos_planos[num_parte - 1] if _grupos_planos else _planos
    _dur_por_parte = (_dur or 72) // num_partes
    _num_esc = _esc_esp(_modo, _dur_por_parte, _planos_parte)
    _dur_parte = max(_num_esc * 4, min(_dur_por_parte, _num_esc * 6))

    _req = _build(
        proyecto,
        provider="gemini",
        planos_parte=_planos_parte,
        num_parte=num_parte,
        total_partes=num_partes,
    )
    _resp = _orch.call(
        "desglose", _req,
        ficha=_ficha,
        version=proyecto.get("version_elegida") or {},
        duracion_objetivo_s=_dur_parte,
        num_escenas_esperado=_num_esc,
        max_palabras_dialogo=_max_palabras,
        modo=_modo,
        planos_originales=_planos_parte,
        proyecto_id=proyecto.get("session_id"),
        session_id=proyecto.get("session_id"),
    )
    if not (isinstance(_resp.parsed_json, dict) and _resp.parsed_json.get("scenes")):
        raise RuntimeError(
            f"El LLM no devolvió escenas válidas para la Parte {num_parte}. "
            "Vuelve a intentarlo."
        )

    _bd = _normalizar_desglose(
        _resp.parsed_json,
        version_elegida=proyecto.get("version_elegida"),
        duracion_objetivo_s=_dur_parte,
        idioma=_detectar_idioma(proyecto),
    )

    # Reasignar IDs con el mismo offset que tenía esta parte originalmente
    _id_offset = sum(
        len((partes[i].get("scenes") or []))
        for i in range(num_parte - 1)
        if partes[i].get("_estado") != "fallida"
    )
    # Para partes fallidas el offset se calcula desde las partes anteriores exitosas.
    # Usamos el id mínimo de la parte anterior exitosa más su tamaño como referencia.
    _prev_ok = [p for p in partes[:num_parte - 1] if p.get("scenes")]
    if _prev_ok:
        _last_prev = _prev_ok[-1]
        _last_id = max((int(s.get("id") or 1) for s in _last_prev["scenes"]), default=0)
        _id_offset = _last_id
    else:
        _id_offset = 0

    for _sc in (_bd.get("scenes") or []):
        _sc["id"] = _id_offset + int(_sc.get("id") or 1)

    return _bd


def _aplicar_patches_desglose(
    breakdown: dict[str, Any],
    cambios: list[dict[str, Any]],
) -> dict[str, Any]:
    """Aplica parches {scene_id, campo, valor} sobre una copia del desglose.

    Solo toca las escenas pedidas: el resto queda igual. Campos válidos:
    titulo, action, escenario, duration_sec.
    """
    import copy as _copy

    nuevo_bd = _copy.deepcopy(breakdown)
    escenas = nuevo_bd.get("scenes") or []
    for cambio in cambios or []:
        sid = str(cambio.get("scene_id") or "")
        campo = str(cambio.get("campo") or "")
        valor = str(cambio.get("valor") or "").strip()
        if not sid or not valor:
            continue
        for escena in escenas:
            if str(escena.get("id")) != sid:
                continue
            if campo == "duration_sec" and valor.isdigit():
                escena["duration_sec"] = int(valor)
            elif campo in ("titulo", "action", "escenario"):
                escena[campo] = valor
            break
    return nuevo_bd


def revisar_desglose_ollama(
    breakdown_actual: dict[str, Any],
    correcciones: str,
    proyecto: dict[str, Any],
    chat_fn: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Aplica una revisión parcial al desglose conservando intacto lo no mencionado.

    Ruta normal: orquestador con salida por PARCHES ({cambios: [...]}) y esta
    función los aplica sobre el desglose actual. La salida del LLM mide decenas
    de tokens: no se trunca por techo ni arrastra al respaldo.
    Ruta chat_fn: compatibilidad con el flujo por línea de comandos y tests,
    que devuelven el desglose completo.
    """
    if chat_fn is not None:
        estilo = proyecto.get("estilo_data") or {}
        sistema = (
            "Eres un script supervisor aplicando correcciones puntuales sobre un desglose existente.\n"
            "REGLA CRÍTICA: realiza ÚNICAMENTE los cambios pedidos por el usuario y conserva "
            "INTACTOS todos los personajes, hooks, escenas, escenarios y diálogos que no fueron mencionados.\n"
            "Devuelve el JSON completo actualizado con `characters`, `hooks`, `scenes`, `has_cta`, "
            "`total_seconds` y `selected_hook_id`."
        )
        usuario = (
            f"Estilo visual: {estilo.get('nombre', '')} ({estilo.get('style_prompt') or ''})\n"
            f"Desglose actual en JSON:\n{json.dumps(breakdown_actual, ensure_ascii=False)}\n\n"
            f"Correcciones solicitadas por el usuario:\n{correcciones.strip()}\n\n"
            "Aplica únicamente esas correcciones y conserva intacto todo lo demás."
        )
        kwargs = {
            "model": OLLAMA_MODEL_MAIN,
            "messages": [
                {"role": "system", "content": sistema},
                {"role": "user", "content": usuario},
            ],
            "format": SCHEMA_DESGLOSE,
            "options": {"temperature": 0.2},
            "keep_alive": OLLAMA_KEEPALIVE_S,
        }
        resp = chat_fn(**kwargs)
        contenido = (
            resp["message"]["content"]
            if isinstance(resp, dict)
            else resp.message.content
        )
        crudo = json.loads(contenido)
        if not isinstance(crudo, dict):
            raise ValueError("La revisión devuelta no es un objeto JSON.")
        return _normalizar_desglose(
            crudo,
            version_elegida=proyecto.get("version_elegida"),
            selected_hook_id=breakdown_actual.get("selected_hook_id"),
            duracion_objetivo_s=proyecto.get("duracion_s"),
            idioma=_detectar_idioma(proyecto),
            preserve_from=breakdown_actual,
        )

    from llm import orchestrator as _orch
    from llm.steps import build_revisar_desglose_request as _build

    _req = _build(breakdown_actual, correcciones, proyecto)
    _resp = _orch.call(
        "revisar_desglose", _req,
        ficha=proyecto.get("ficha_maestra") or {},
        version=proyecto.get("version_elegida") or {},
        proyecto_id=proyecto.get("session_id"),
        session_id=proyecto.get("session_id"),
    )
    parsed = _resp.parsed_json
    if not isinstance(parsed, dict) or not isinstance(parsed.get("cambios"), list):
        raise RuntimeError(
            f"Orquestador no devolvió parches de revisión válidos: {parsed!r}"
        )
    revisado = _aplicar_patches_desglose(breakdown_actual, parsed["cambios"])
    return _normalizar_desglose(
        revisado,
        version_elegida=proyecto.get("version_elegida"),
        selected_hook_id=breakdown_actual.get("selected_hook_id"),
        duracion_objetivo_s=proyecto.get("duracion_s"),
        idioma=_detectar_idioma(proyecto),
        preserve_from=breakdown_actual,
    )


SCHEMA_PERSONAJES: dict[str, Any] = {

    "type": "object",

    "properties": {

        "personajes": {

            "type": "array",

            "items": {

                "type": "object",

                "properties": {

                    "id": {"type": "string"},

                    "nombre": {"type": "string"},

                    "rol": {"type": "string"},

                    "resumen_narrativo": {"type": "string"},

                    "apariencia": {"type": "string"},

                    "vestuario": {"type": "string"},

                    "paleta_colores": {"type": "string"},

                    "expresiones": {"type": "string"},

                    "ancla_consistencia": {"type": "string"},

                    "reglas_continuidad": {"type": "array", "items": {"type": "string"}},

                    "prompt_visual_final": {"type": "string"},

                },

                "required": [

                    "id",

                    "nombre",

                    "rol",

                    "resumen_narrativo",

                    "apariencia",

                    "vestuario",

                    "expresiones",

                    "ancla_consistencia",

                    "reglas_continuidad",

                    "prompt_visual_final",

                ],

            },

        },

        "nota_coherencia_grupal": {"type": "string"},

    },

    "required": ["personajes", "nota_coherencia_grupal"],

}


def _valor_a_texto(valor: Any) -> str:
    """Convierte un valor del LLM (str, list, dict o None) a texto plano."""

    if valor is None:
        return ""

    if isinstance(valor, str):
        return valor.strip()

    if isinstance(valor, list):
        return " · ".join(
            _valor_a_texto(v) for v in valor if _valor_a_texto(v)
        )

    if isinstance(valor, dict):
        partes: list[str] = []
        for clave, contenido in valor.items():
            texto = _valor_a_texto(contenido)
            if texto:
                partes.append(f"{clave}: {texto}" if len(texto) > 40 else texto)
        return " · ".join(partes)

    return str(valor).strip()


def ensamblar_prompt_personaje(

    ancla_consistencia: str,

    estilo_data: Optional[dict[str, Any]],

    personaje_data: Optional[dict[str, Any]] = None,

) -> str:

    """Ensambla el prompt de hoja de referencia con estructura profesional.

    Estructura: encabezado · STYLE · CHARACTER CONCEPT · WHO THEY ARE · POSE · AVOID
    Compatible con ChatGPT, Nano Banana y Gemini Images.
    """

    ancla = str(ancla_consistencia or "").strip()

    ed = estilo_data or {}

    style_prompt = str(ed.get("style_prompt") or "").strip()

    negative_rules = str(ed.get("negative_rules") or "").strip()

    tipo_personaje = str(ed.get("tipo_personaje") or "").strip()

    # Fallback legacy: si no hay estructura, usa el formato anterior
    if not style_prompt:
        return ancla

    # Encabezado fijo (plantilla ganadora del usuario, 2026-12-08)
    encabezado = (
        "Full-body character reference sheet of a single character, centered, "
        "standing on a seamless pure white background with a soft contact shadow "
        "under the feet. Vertical 9:16 composition, 1080x1920 px."
    )

    # Bloque WHO THEY ARE: datos del personaje si están disponibles
    who_lines: list[str] = []
    if personaje_data:
        p = personaje_data
        nombre = str(p.get("nombre") or "").strip()
        rol = str(p.get("rol") or "").strip()
        desc = str(p.get("descripcion_visual") or p.get("descripcion") or "").strip()
        vestuario = str(p.get("vestuario") or "").strip()
        paleta_col = str(p.get("paleta_colores") or "").strip()
        expresiones_p = str(p.get("expresiones") or "").strip()
        resumen_nar = str(p.get("resumen_narrativo") or "").strip()
        if nombre:
            who_lines.append(f"Name: {nombre}.")
        if rol:
            who_lines.append(f"Story role: {rol}.")
        if desc:
            who_lines.append(desc)
        if resumen_nar:
            who_lines.append(f"Character essence: {resumen_nar}")
        if paleta_col:
            who_lines.append(f"Color palette: {paleta_col}")
        if expresiones_p:
            who_lines.append(f"Signature expressions: {expresiones_p}")
        if vestuario:
            who_lines.append(f"Outfit: {vestuario}")

    pose_block = (
        "Upright, facing the viewer, calm neutral reference pose, feet slightly apart, "
        "arms relaxed at the sides. Whole body in frame: head, fins or crest if any, "
        "hands, accessory and shoes fully visible, with generous margin above the head "
        "and below the feet. Nothing cropped."
    )

    # AVOID base (plantilla ganadora) + reglas del estilo, sin duplicar frases
    evitar: list[str] = [
        "No text, no watermark, no deformed hands, no extra fingers",
        "no flat 2D look, no extra characters, no background props",
        "adult body only",
    ]
    if tipo_personaje == "antropomorfico":
        evitar.insert(
            1,
            "No human head, no land animals, no realistic animal photography, "
            "no horror or scary look, no translucent or glowing skin",
        )
    elif tipo_personaje in ("humano_real", "humano_realista", "humano_estilizado"):
        evitar.insert(1, "No fruit head, no fruit with a face or limbs")
    elif tipo_personaje in ("cabeza_objeto", "cabeza_de_objeto"):
        evitar.insert(1, "No realistic human head, no duplicated eyes or mouths")

    frases: list[str] = []
    for trozo in evitar + ([negative_rules] if negative_rules else []):
        for frase in str(trozo).split("."):
            frase = frase.strip()
            if frase and frase.lower() not in {f.lower() for f in frases}:
                frases.append(frase)
    avoid_full = ". ".join(frases) + "."

    secciones: list[str] = [encabezado, f"STYLE\n{style_prompt}"]

    if ancla:
        secciones.append(f"CHARACTER CONCEPT\n{ancla}")

    if who_lines:
        secciones.append("WHO THEY ARE\n" + "\n".join(who_lines))

    secciones.append(f"POSE\n{pose_block}")
    secciones.append(f"AVOID\n{avoid_full}")

    return "\n\n".join(secciones)


def ensamblar_prompt_escena(

    prompt_completo: str,

    personajes_refs: Optional[list[str]] = None,

    estilo_data: Optional[dict[str, Any]] = None,

) -> str:

    """Ensambla el prompt de escena/plano con estructura profesional.

    Estructura: referencia(s) de personaje · descripción de escena · encuadre · iluminación · formato
    Compatible con ChatGPT, Nano Banana y Gemini Images (con refs).
    """

    prompt = str(prompt_completo or "").strip()

    if not prompt:
        return ""

    ed = estilo_data or {}

    iluminacion = str(ed.get("iluminacion_escena") or "").strip()

    # Encabezado de referencia de personajes
    if personajes_refs:
        nombres = " and ".join(personajes_refs)
        ref_line = (
            f"Use the attached character sheet(s) as the exact reference: "
            f"same face, hair, outfit, colors and render style for {nombres}."
        )
    else:
        ref_line = (
            "Keep all character faces, hair, outfits, colors and render style "
            "consistent with the established character design."
        )

    # Bloque de formato fijo TikTok — solo dimensiones, el STYLE del catálogo ya tiene la calidad
    formato = "Vertical 9:16 format, 1080x1920 px."

    # Iluminación del estilo (si existe)
    ilum_block = f"\n\nLIGHTING\n{iluminacion}" if iluminacion else ""

    # AVOID del estilo (si existe)
    negative = str(ed.get("negative_rules") or "").strip()
    avoid = f"\n\nAVOID\n{negative}" if negative else ""

    style_prompt = str(ed.get("style_prompt") or "").strip()
    # Evitar doble envoltura si el prompt ya trae STYLE/AVOID/formato ensamblados
    if "STYLE\n" in prompt or "AVOID\n" in prompt or formato in prompt:
        return prompt
    style_block = f"STYLE\n{style_prompt}\n\n" if style_prompt else ""

    return f"{style_block}{ref_line}\n\n{prompt}{ilum_block}\n\n{formato}{avoid}"


def _normalizar_personajes_resultado(

    raw: dict[str, Any],

    characters_base: list[dict[str, Any]],

    estilo_data: Optional[dict[str, Any]],

) -> tuple[list[dict[str, Any]], str]:

    """Normaliza la lista de fichas completas de personajes y ensambla `prompt_visual_final`."""

    lista_raw = raw.get("personajes") or []

    base_por_id = {str(c.get("id") or ""): c for c in characters_base}

    normalizados: list[dict[str, Any]] = []

    for idx, p in enumerate(lista_raw, start=1):

        if not isinstance(p, dict):

            continue

        pid = str(p.get("id") or f"P{idx}").strip()

        ref = base_por_id.get(pid) or (

            characters_base[idx - 1] if idx - 1 < len(characters_base) else {}

        )

        ancla = _valor_a_texto(p.get("ancla_consistencia")) or (
            str(ref.get("character_concept_en") or "").strip()
            or f"{p.get('nombre', ref.get('nombre', 'Personaje'))}, {ref.get('rasgo', '')}.".strip()
        )

        reglas_raw = p.get("reglas_continuidad") or []

        if isinstance(reglas_raw, str):

            reglas = [ln.strip() for ln in reglas_raw.splitlines() if ln.strip()]

        else:

            reglas = [str(r).strip() for r in reglas_raw if str(r).strip()]

        normalizados.append(

            {

                "id": pid,

                "nombre": str(p.get("nombre") or ref.get("nombre") or f"Personaje {idx}").strip(),

                "rol": (
                    str(p.get("rol") or ref.get("rol") or "protagonista").strip()
                    if str(p.get("rol") or ref.get("rol") or "protagonista").strip() in ROLES_VALIDOS
                    else ("protagonista" if idx == 1 else "secundario")
                ),

                "resumen_narrativo": _valor_a_texto(p.get("resumen_narrativo")),

                "apariencia": _valor_a_texto(p.get("apariencia")),

                "vestuario": _valor_a_texto(p.get("vestuario")),

                "paleta_colores": _valor_a_texto(p.get("paleta_colores")),

                "expresiones": _valor_a_texto(p.get("expresiones")),

                "ancla_consistencia": ancla,

                "reglas_continuidad": reglas,

                "prompt_visual_final": ensamblar_prompt_personaje(ancla, estilo_data, p),

            }

        )

    nota = str(raw.get("nota_coherencia_grupal") or "").strip()

    return normalizados, nota


def generar_personajes_ollama(

    proyecto: dict[str, Any],

    chat_fn: Optional[Callable[..., Any]] = None,

) -> tuple[list[dict[str, Any]], str]:

    """Genera fichas de personajes vía orquestador LLM (Gemini solo; output largo)."""

    if chat_fn is None:

        try:

            from llm import orchestrator as _orch

            from llm.steps import build_personajes_request as _build

            _req = _build(proyecto, provider="gemini")

            _resp = _orch.call(
                "personajes", _req,
                ficha=proyecto.get("ficha_maestra") or {},
                version=proyecto.get("version_elegida") or {},
                modo=proyecto.get("modo") or None,
                proyecto_id=proyecto.get("session_id"),
                session_id=proyecto.get("session_id"),
            )

            if isinstance(_resp.parsed_json, dict) and _resp.parsed_json.get("personajes"):
                characters_base = (
                    (proyecto.get("breakdown") or {}).get("characters")
                    or (proyecto.get("version_elegida") or {}).get("personajes")
                    or (proyecto.get("ficha_maestra") or {}).get("personajes")
                    or []
                )
                fichas, nota = _normalizar_personajes_resultado(
                    _resp.parsed_json,
                    characters_base,
                    proyecto.get("estilo_data"),
                )
                if fichas:
                    # Fase 5: revisor como juez
                    try:
                        from llm.revisor import revisar
                        _ctx_rev = {
                            "tesis_central": str(
                                (proyecto.get("version_elegida") or {}).get("tesis_central")
                                or (proyecto.get("ficha_maestra") or {}).get("tesis_central") or ""
                            ),
                            "estilo_nombre": str((proyecto.get("estilo_data") or {}).get("nombre") or ""),
                        }
                        _ok_rev, _inst_rev = revisar("personajes", _resp.parsed_json, _ctx_rev, provider_generador=_resp.provider)
                        if not _ok_rev and _inst_rev:
                            import logging as _log
                            _log.getLogger(__name__).info(
                                "revisor personajes: score bajo, regenerando con hint."
                            )
                            from llm.orchestrator import _with_hint as _wh
                            _req2 = _wh(_req, [_inst_rev])
                            _resp2 = _orch.call(
                                "personajes", _req2,
                                ficha=proyecto.get("ficha_maestra") or {},
                                version=proyecto.get("version_elegida") or {},
                                modo=proyecto.get("modo") or None,
                                proyecto_id=proyecto.get("session_id"),
                                session_id=proyecto.get("session_id"),
                            )
                            if isinstance(_resp2.parsed_json, dict) and _resp2.parsed_json.get("personajes"):
                                fichas2, nota2 = _normalizar_personajes_resultado(
                                    _resp2.parsed_json, characters_base, proyecto.get("estilo_data"),
                                )
                                if fichas2:
                                    # Re-evaluar para confirmar que mejoró
                                    _ok_rev2, _ = revisar("personajes", _resp2.parsed_json, _ctx_rev, provider_generador=_resp2.provider)
                                    if _ok_rev2:
                                        fichas, nota = fichas2, nota2
                    except Exception as _rev_err:  # noqa: BLE001
                        import logging as _log
                        _log.getLogger(__name__).warning(
                            "revisor personajes: fallo ignorado (%s: %s)",
                            type(_rev_err).__name__, _rev_err,
                        )
                    
                    # Enriquecer perfiles de voz para Flow/Veo (mejora especificidad)
                    try:
                        from voice_profiles import enriquecer_voces_proyecto
                        _proyecto_temp = {"personajes_completos": fichas, "idioma": proyecto.get("idioma")}
                        enriquecer_voces_proyecto(_proyecto_temp, forzar=False)
                        fichas = _proyecto_temp["personajes_completos"]
                    except Exception as _voz_err:  # noqa: BLE001
                        import logging as _log
                        _log.getLogger(__name__).warning(
                            "enriquecer_voces: fallo ignorado (%s: %s)",
                            type(_voz_err).__name__, _voz_err,
                        )
                    
                    return fichas, nota

        except Exception as _orch_err:  # noqa: BLE001
            import logging as _log
            _log.getLogger(__name__).warning(
                "generar_personajes_ollama: orquestador falló (%s: %s), sin bypass disponible.",
                type(_orch_err).__name__, _orch_err,
            )
            raise

    """Genera las fichas visuales completas de personajes con `qwen3:4b`."""

    breakdown = proyecto.get("breakdown") or {}

    characters = breakdown.get("characters") or []

    version = proyecto.get("version_elegida") or {}

    estilo = proyecto.get("estilo_data") or {}

    idioma = str(proyecto.get("idioma") or "es-419")

    chars_txt = "\n".join(

        f"- {c.get('id', '')}: {c.get('nombre', '')} | rol={c.get('rol', '')} | "

        f"rasgo={c.get('rasgo', '')} | edad={c.get('edad_aparente', '')}"

        for c in characters

    )

    sistema = (

        "Eres un diseñador de personajes y supervisor de continuidad visual para animación 3D/TikTok.\n"

        f"Genera una ficha visual completa por cada personaje en idioma {idioma} (con términos claros).\n"

        "Reglas:\n"

        "1. Respeta exactamente los IDs y nombres de la lista de personajes del desglose.\n"

        "2. `ancla_consistencia`: bloque compacto de 35-60 palabras con rasgos físicos fijos, vestuario e iluminación.\n"

        "3. `reglas_continuidad`: 2-4 elementos invariables entre planos.\n"

        "4. `nota_coherencia_grupal`: cómo dialogan visualmente los personajes entre sí y con el estilo.\n"

        "5. COHERENCIA FAMILIAR: personajes emparentados (madre/hijo, esposos, hermanos) deben ser "

        "de la MISMA especie y compartir rasgos heredados visibles (misma base de color, mismo tipo de piel); "

        "solo cambian edad, complexión y ropa. La relación debe verse en `apariencia` y en `ancla_consistencia`.\n"

        "6. EXPRESIVIDAD: cada personaje con personalidad legible en la cara (expresión concreta, cejas "

        "gruesas, ojos grandes y expresivos). Nada de caras neutras o vacías."

    )

    usuario = (

        f"Estilo visual: {estilo.get('nombre', '')}\n"

        f"Style prompt: {estilo.get('style_prompt') or estilo.get('descripcion') or ''}\n"

        f"Reglas negativas: {estilo.get('negative_rules') or ''}\n\n"

        f"Historia: {version.get('titulo', '')} … {version.get('sinopsis', '')}\n\n"

        f"Personajes a desarrollar:\n{chars_txt}\n\n"

        "Devuelve el JSON con `personajes` y `nota_coherencia_grupal`."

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

            "format": SCHEMA_PERSONAJES,

            "options": {"temperature": 0.3},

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

                raise ValueError("La respuesta de personajes no es un objeto JSON.")

            fichas, nota = _normalizar_personajes_resultado(crudo, characters, estilo)

            if not fichas:

                raise ValueError("El modelo devolvió una lista vacía de personajes.")

            return fichas, nota

        except Exception as exc:  # noqa: BLE001

            ultimo_error = exc

            if intento < OLLAMA_MAX_RETRIES:

                time.sleep(0.5)

    raise RuntimeError(f"No se pudieron generar los personajes con Ollama: {ultimo_error}")


SCHEMA_ESCENARIOS_ENRIQUECIDOS: dict[str, Any] = {

    "type": "object",

    "properties": {

        "escenarios": {

            "type": "array",

            "items": {

                "type": "object",

                "properties": {

                    "id": {"type": "string"},

                    "nombre": {"type": "string"},

                    "descripcion_visual": {"type": "string"},

                    "iluminacion": {"type": "string"},

                    "elementos_clave": {"type": "string"},

                    "prompt_visual_final": {"type": "string"},

                },

                "required": ["id", "nombre", "descripcion_visual", "iluminacion", "elementos_clave", "prompt_visual_final"],

            },

        }

    },

    "required": ["escenarios"],

}


def enriquecer_escenarios_ollama(

    escenarios_base: list[dict[str, Any]],

    estilo_data: Optional[dict[str, Any]],

    idioma: str = "es-419",

    chat_fn: Optional[Callable[..., Any]] = None,

    contexto_historia: str = "",

    personajes_fichas: Optional[list[dict[str, Any]]] = None,

    tono: str = "",

) -> list[dict[str, Any]]:

    """Enriquece cada escenario con Ollama: iluminación detallada, elementos clave y prompt visual completo."""

    if chat_fn is None:
        # Ollama no disponible o no pasado: usar orquestador (Gemini/Groq/OpenRouter)
        from llm import orchestrator as _orch
        from llm.steps import build_escenarios_request as _build
        from llm.types import AllProvidersFailedError
        _req = _build(escenarios_base, estilo_data, idioma, contexto_historia=contexto_historia, personajes_fichas=personajes_fichas, tono=tono)
        try:
            _resp = _orch.call(
                "enriquecer_escenarios", _req,
                ficha={},
                proyecto_id=None,  # No hay proyecto dict en esta función
                session_id=None,
            )
        except AllProvidersFailedError:
            # Sin claves API configuradas: devolver base sin enriquecer
            return escenarios_base
        if not (isinstance(_resp.parsed_json, dict) and _resp.parsed_json.get("escenarios")):
            # Fallback: devolver base sin enriquecer
            return escenarios_base
        _parsed_esc = _resp.parsed_json
        try:
            from llm.revisor import revisar
            _ctx_rev_e = {
                "tesis_central": contexto_historia,
                "estilo_nombre": str((estilo_data or {}).get("nombre") or ""),
            }
            _ok_e, _inst_e = revisar("escenarios", _parsed_esc, _ctx_rev_e, provider_generador=_resp.provider)
            if not _ok_e and _inst_e:
                from llm.orchestrator import _with_hint as _wh
                _resp_e2 = _orch.call(
                    "enriquecer_escenarios", _wh(_req, [_inst_e]),
                    ficha={},
                    proyecto_id=None,
                    session_id=None,
                )
                if isinstance(_resp_e2.parsed_json, dict) and _resp_e2.parsed_json.get("escenarios"):
                    # Re-evaluar para confirmar que mejoró
                    _ok_e2, _ = revisar("escenarios", _resp_e2.parsed_json, _ctx_rev_e, provider_generador=_resp_e2.provider)
                    if _ok_e2:
                        _parsed_esc = _resp_e2.parsed_json
        except Exception:  # noqa: BLE001
            pass
        enriquecidos = _parsed_esc["escenarios"]
        id_map = {e["id"]: e for e in escenarios_base}
        resultado = []
        for esc_llm in enriquecidos:
            base = id_map.get(str(esc_llm.get("id") or ""), {})
            merged = {**base, **{k: v for k, v in esc_llm.items() if v}}
            resultado.append(merged)
        ids_devueltos = {e.get("id") for e in resultado}
        for base in escenarios_base:
            if base["id"] not in ids_devueltos:
                resultado.append(base)
        return resultado

    estilo_nombre = str((estilo_data or {}).get("nombre") or "estilo cinematográfico 3D")

    style_prompt = str((estilo_data or {}).get("style_prompt") or "")

    resumen_esc = "\n".join(

        f"- {e['id']}: {e['nombre']} (planos {e['planos_que_lo_usan']}): {e.get('descripcion_visual','')}"

        for e in escenarios_base

    )

    sistema = (

        f"Eres un director de fotografía y diseñador de producción experto en animación {estilo_nombre}.\n"

        f"Enriquece cada escenario con descripción visual detallada, iluminación exacta y elementos clave.\n"

        f"Reglas visuales del estilo: {style_prompt}\n"

        f"Idioma de todos los textos: {idioma}.\n"

        "Devuelve ÚNICAMENTE JSON válido con el array `escenarios`."

    )

    usuario = (

        f"Escenarios a enriquecer:\n{resumen_esc}\n\n"

        "Para cada escenario genera:\n"

        "- descripcion_visual: descripción detallada del lugar (20-40 palabras)\n"

        "- iluminacion: tipo de luz, color, hora del día, dirección\n"

        "- elementos_clave: 3-5 objetos o detalles visuales fijos del escenario\n"

        "- prompt_visual_final: todo lo anterior + reglas del estilo en un bloque de 50-80 palabras listo para generador de imágenes"

    )

    kwargs: dict[str, Any] = {

        "model": OLLAMA_MODEL_MAIN,

        "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": usuario}],

        "format": SCHEMA_ESCENARIOS_ENRIQUECIDOS,

        "options": {"temperature": 0.3},

        "keep_alive": OLLAMA_KEEPALIVE_S,

    }

    ultimo_error: Optional[Exception] = None

    for intento in range(1, OLLAMA_MAX_RETRIES + 1):

        try:

            resp = chat_fn(**kwargs) if chat_fn is not None else _ollama_chat_con_timeout(kwargs)

            contenido = resp["message"]["content"] if isinstance(resp, dict) else resp.message.content

            crudo = json.loads(contenido)

            enriquecidos = crudo.get("escenarios") or []

            # Fusionar con los datos base (planos_que_lo_usan se conserva)

            id_map = {e["id"]: e for e in escenarios_base}

            resultado = []

            for esc_llm in enriquecidos:

                base = id_map.get(str(esc_llm.get("id") or ""), {})

                merged = {**base, **{k: v for k, v in esc_llm.items() if v}}

                resultado.append(merged)

            # Si el LLM no devolvió todos los escenarios, completar con los base

            ids_devueltos = {e.get("id") for e in resultado}

            for base in escenarios_base:

                if base["id"] not in ids_devueltos:

                    resultado.append(base)

            return resultado

        except Exception as exc:  # noqa: BLE001

            ultimo_error = exc

            if intento < OLLAMA_MAX_RETRIES:

                time.sleep(0.5)

    raise RuntimeError(f"No se pudieron enriquecer los escenarios con Ollama: {ultimo_error}")


def extraer_escenarios_unicos(

    scenes: list[dict[str, Any]],

    estilo_data: Optional[dict[str, Any]] = None,

) -> list[dict[str, Any]]:

    """Genera una entrada de escenario por ESCENA (no por lugar único).

    Cada escena tiene su propia descripción visual (acción + lugar).
    El campo `lugar_base` guarda el nombre del lugar para agrupar visualmente si se quiere.
    """

    resultado: list[dict[str, Any]] = []

    for idx, escena in enumerate(scenes, start=1):

        nombre_esc = str(escena.get("escenario") or "Escenario principal").strip()
        accion = str(escena.get("action") or "").strip()
        titulo = str(escena.get("titulo") or f"Escena {idx}").strip()
        dur = escena.get("duration_sec", 8)

        # Descripción visual = acción específica de esta escena + lugar
        desc = accion if accion else nombre_esc

        resultado.append({
            "id": f"E{idx}",
            "escena_id": escena.get("id", idx),
            "nombre": f"Escena {idx}: {titulo}",
            "lugar_base": nombre_esc,
            "duracion_s": dur,
            "descripcion_visual": desc,
            "characters_present": list(escena.get("characters_present") or []),
            "encuadre": str(escena.get("encuadre") or "").strip(),
            "prompt_visual_final": ensamblar_prompt_escenario(desc, estilo_data, lugar=nombre_esc)
            if estilo_data is not None
            else "",
            "planos_que_lo_usan": [escena.get("id", idx)],
        })

    return resultado


# ---------------------------------------------------------------------------
# Paso Veo: generación de beats y clips para Google Flow / Veo
# ---------------------------------------------------------------------------

SCHEMA_CLIPS_VEO: dict[str, Any] = {
    "type": "object",
    "properties": {
        "clips": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "clip_id":              {"type": "string"},
                    "framing":              {"type": "string"},
                    "beats": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "t":       {"type": "number"},
                                "accion":  {"type": "string"},
                            },
                            "required": ["t", "accion"],
                        },
                    },
                    "gag_visual":           {"type": "string"},
                    "reaccion_del_afectado":{"type": "string"},
                    "audio_en":             {"type": "string"},
                    "nota_imagen_inicial":  {"type": "string"},
                },
                "required": [
                    "clip_id", "framing", "beats",
                    "gag_visual", "reaccion_del_afectado",
                    "audio_en", "nota_imagen_inicial",
                ],
            },
        },
    },
    "required": ["clips"],
}


def _prompt_sistema_veo(estilo_data: Optional[dict[str, Any]] = None) -> str:
    est = estilo_data or {}
    estilo_nombre = str(est.get("nombre") or "el estilo visual elegido").strip()
    casting_rule = str(est.get("casting_rule") or "").strip()
    style_prompt = str(est.get("style_prompt") or "").strip()
    negativas = str(est.get("negative_rules") or "").strip()
    veo_cfg = est.get("veo") or {}
    camera_policy = str(veo_cfg.get("camera_policy") or "").strip()

    bloque_estilo = f"Estilo visual activo: {estilo_nombre}."
    if casting_rule:
        bloque_estilo += f" Regla de personajes: {casting_rule}"
    if style_prompt:
        bloque_estilo += f" Estética: {style_prompt}"

    return (
        "Eres director de animación y prompt engineer para Google Flow (Veo). "
        "Recibes la descripción de una escena de video TikTok en FORMATO FIJO VERTICAL 9:16 (1080×1920 px). "
        f"{bloque_estilo}\n"
        + (f"Política de cámara del estilo: {camera_policy}\n" if camera_policy else "")
        + (f"PROHIBIDO en este estilo: {negativas}\n" if negativas else "")
        + "Tu tarea es generar, para cada clip indicado, los beats de acción con tiempos en "
        "segundos, el gag visual, la reacción del afectado, el audio y la nota de imagen inicial. "
        "REGLAS OBLIGATORIAS:\n"
        "- Cada clip dura máx. 8 s. Distribuye los beats en ese rango (0 s a 8 s).\n"
        "- Composición 9:16 (1080×1920): acción y rostros centrados en zona segura vertical, nunca acciones separadas horizontalmente.\n"
        "- 3 o 4 beats por clip. Todos los personajes hacen algo en cada beat (quien escucha "
        "parpadea, respira, reacciona con intención emocional clara).\n"
        "- Una acción simple por mano. El objeto clave queda en la misma mano todo el clip.\n"
        "- El último beat (segundo 7-8) es SIEMPRE la reacción grande y expresiva del afectado.\n"
        "- framing: 'Medium shot' para 1 personaje, 'Medium two-shot' para 2, "
        "'Wide medium shot' para 3+. Siempre especifica quién se ve desde dónde.\n"
        "- gag_visual: el objeto o situación visible en cuadro que sostiene el chiste o tensión.\n"
        "- audio_en: ambiente + efectos de sonido específicos (no música).\n"
        "- nota_imagen_inicial: el frame de arranque ya en acción, objeto clave visible, "
        "personajes mirándose entre sí o al objeto, no a cámara.\n"
        "- Nunca uses 'igual que el clip anterior'. Cada clip es independiente.\n"
        "- Responde SOLO con JSON válido según el schema indicado."
    )


def _construir_prompt_usuario_veo(
    escenario: dict[str, Any],
    personajes_en_escena: list[dict[str, Any]],
    clips_input: list[dict[str, Any]],
    veo_config: dict[str, Any],
) -> str:
    """Construye el mensaje de usuario para el LLM de Veo."""
    timing_s = veo_config.get("timing_seconds", 8)
    max_words = veo_config.get("max_words_per_clip", 23)

    pers_txt = "\n".join(
        f"- {p.get('nombre') or p.get('nombre_en', '')}"
        + (f" ({p.get('rol')})" if p.get("rol") else "")
        + f": {p.get('ancla_consistencia') or p.get('descripcion_en', '')}"
        + (f" | expresiones: {p['expresiones']}" if p.get("expresiones") else "")
        + (f" | paleta: {p['paleta_colores']}" if p.get("paleta_colores") else "")
        for p in personajes_en_escena
    )
    esc_txt = (
        f"Escenario: {escenario.get('nombre', '')}. "
        f"{escenario.get('atmosfera') or escenario.get('descripcion_visual', '')} "
        + (f"Iluminación: {escenario['iluminacion']}. " if escenario.get("iluminacion") else "")
        + (f"Paleta: {escenario['paleta']}. " if escenario.get("paleta") else "")
        + f"Objeto clave visible: {escenario.get('objeto_clave_visible') or 'ninguno especificado'}."
    )

    clips_desc = []
    for i, c in enumerate(clips_input, 1):
        lineas = c.get("lineas") or []
        dialogo = " / ".join(
            f"{ln.get('hablante', '')}: \"{ln.get('dialogo_flow') or ln.get('dialogo', '')}\""
            for ln in lineas
        )
        clips_desc.append(
            f"Clip {i} (ID: {c.get('clip_id', f'C{i}')}, "
            f"máx {timing_s}s, máx {max_words} palabras):\n"
            f"  Diálogo: {dialogo or '(sin diálogo, solo acción)'}"
        )

    return (
        f"ESCENARIO\n{esc_txt}\n\n"
        f"PERSONAJES EN ESCENA\n{pers_txt}\n\n"
        f"CLIPS A GENERAR\n" + "\n".join(clips_desc) + "\n\n"
        f"Genera el JSON con la clave 'clips' conteniendo un objeto por cada clip listado, "
        f"en el mismo orden. Cada objeto debe tener: clip_id, framing, beats (3-4 items con "
        f"t en segundos y accion en inglés), gag_visual, reaccion_del_afectado, audio_en, "
        f"nota_imagen_inicial."
    )


def generar_clips_veo(
    escenario: dict[str, Any],
    personajes_en_escena: list[dict[str, Any]],
    clips_input: list[dict[str, Any]],
    estilo_data: Optional[dict[str, Any]] = None,
    progreso: Optional[Callable[[str], None]] = None,
) -> list[dict[str, Any]]:
    """Genera los beats, gag visual, audio y nota de imagen inicial para cada clip.

    Luego ensambla el prompt_veo completo usando historia.ensamblar_prompt_veo().

    Args:
        escenario: ficha del escenario (nombre, atmosfera, objeto_clave_visible).
        personajes_en_escena: fichas de los personajes que aparecen en estos clips.
        clips_input: lista de clips con al menos {"clip_id", "lineas": [...]}.
                     Generados previamente por historia.dividir_dialogo_en_clips().
        estilo_data: dict del estilo con veo{} config y style_prompt.
        progreso: callback opcional para mostrar estado en la UI.

    Returns:
        Lista de clips enriquecidos, cada uno con beats[], gag_visual,
        reaccion_del_afectado, audio_en, nota_imagen_inicial y prompt_veo (texto completo).
    """
    from historia import ensamblar_prompt_veo  # import local para evitar circular

    veo_config: dict[str, Any] = (estilo_data or {}).get("veo") or {}

    if progreso:
        progreso(f"Generando beats para {len(clips_input)} clips…")

    sys_msg = _prompt_sistema_veo(estilo_data)
    usr_msg = _construir_prompt_usuario_veo(
        escenario, personajes_en_escena, clips_input, veo_config
    )
    # Usar el orquestador (Gemini -> Groq según CHAINS["veo_clips"])
    from llm import orchestrator
    from llm.types import LLMRequest

    req = LLMRequest(
        system=sys_msg,
        prompt=usr_msg,
        step_name="veo_clips",
        json_schema=SCHEMA_CLIPS_VEO,
        temperature=0.70,
        max_output_tokens=4096,
    )
    try:
        llm_resp = orchestrator.call("veo_clips", req)
    except Exception as exc:
        raise RuntimeError(f"generar_clips_veo: todos los providers fallaron. Último error: {exc}") from exc

    respuesta_txt = llm_resp.text

    if not respuesta_txt:
        raise RuntimeError("generar_clips_veo: respuesta vacía del orquestador")

    # Parsear JSON
    try:
        crudo = json.loads(respuesta_txt)
    except json.JSONDecodeError:
        import re
        m = re.search(r"\{.*\}", respuesta_txt, re.DOTALL)
        if not m:
            raise RuntimeError("generar_clips_veo: la respuesta no contiene JSON válido")
        crudo = json.loads(m.group())

    clips_llm: list[dict[str, Any]] = crudo.get("clips") or []

    # Fusionar los datos del LLM con los clips_input (que ya tienen lineas, clip_id, etc.)
    id_map_input = {str(c.get("clip_id", f"C{i+1}")): c for i, c in enumerate(clips_input)}
    resultado: list[dict[str, Any]] = []

    for i, clip_enriq in enumerate(clips_llm):
        cid = str(clip_enriq.get("clip_id") or f"C{i+1}")
        base = id_map_input.get(cid) or (clips_input[i] if i < len(clips_input) else {})
        merged: dict[str, Any] = {**base, **{k: v for k, v in clip_enriq.items() if v}}

        # Ensamblar el prompt completo en inglés
        try:
            merged["prompt_veo"] = ensamblar_prompt_veo(
                merged, personajes_en_escena, escenario, estilo_data
            )
        except Exception as exc:
            merged["prompt_veo"] = f"[Error al ensamblar: {exc}]"

        resultado.append(merged)

    # Si el LLM devolvió menos clips que los de entrada, completar sin beats
    for i, c_input in enumerate(clips_input):
        cid = str(c_input.get("clip_id", f"C{i+1}"))
        if not any(str(r.get("clip_id", "")) == cid for r in resultado):
            fallback = dict(c_input)
            try:
                fallback["prompt_veo"] = ensamblar_prompt_veo(
                    fallback, personajes_en_escena, escenario, estilo_data
                )
            except Exception:
                fallback["prompt_veo"] = ""
            resultado.append(fallback)

    if progreso:
        progreso(f"✅ {len(resultado)} clips generados")

    # Fase 5: revisor como juez (evalúa los prompts Veo generados)
    try:
        from llm.revisor import revisar
        # Pasar los clips ensamblados (con prompt_veo, identity_parts, etc.)
        _review_payload = {"clips": resultado}
        _ok_rev, _inst_rev = revisar("veo_clips", _review_payload, provider_generador=llm_resp.provider)
        if not _ok_rev and _inst_rev:
            import logging as _log
            _log.getLogger(__name__).info(
                "revisor veo_clips: score bajo, regenerando con hint."
            )
            from llm.orchestrator import _with_hint as _wh
            req2 = _wh(req, [_inst_rev])
            try:
                llm_resp2 = orchestrator.call("veo_clips", req2)
                crudo2 = json.loads(llm_resp2.text or "{}")
                clips_llm2: list[dict[str, Any]] = crudo2.get("clips") or []
                if clips_llm2:
                    resultado2: list[dict[str, Any]] = []
                    for i, clip_enriq in enumerate(clips_llm2):
                        cid = str(clip_enriq.get("clip_id") or f"C{i+1}")
                        base = id_map_input.get(cid) or (clips_input[i] if i < len(clips_input) else {})
                        merged2: dict[str, Any] = {**base, **{k: v for k, v in clip_enriq.items() if v}}
                        try:
                            merged2["prompt_veo"] = ensamblar_prompt_veo(
                                merged2, personajes_en_escena, escenario, estilo_data
                            )
                        except Exception:
                            merged2["prompt_veo"] = merged2.get("prompt_veo", "")
                        resultado2.append(merged2)
                    if resultado2:
                        # Segunda revisión: comprueba que la regeneración mejoró
                        _ok_rev2, _ = revisar(
                            "veo_clips", crudo2,
                            provider_generador=llm_resp2.provider,
                        )
                        if _ok_rev2:
                            resultado = resultado2
                            _log.getLogger(__name__).info(
                                "revisor veo_clips: regeneración aprobada ✓"
                            )
                        else:
                            _log.getLogger(__name__).warning(
                                "revisor veo_clips: regeneración tampoco aprobó; "
                                "se mantiene el resultado original."
                            )
            except Exception:
                pass  # regeneración opcional: mantener el resultado original si falla
    except Exception as _rev_err:  # noqa: BLE001
        import logging as _log
        _log.getLogger(__name__).warning(
            "revisor veo_clips: fallo ignorado (%s: %s)",
            type(_rev_err).__name__, _rev_err,
        )

    return resultado


def preparar_clips_input(
    escena: dict[str, Any],
    personajes_en_escena: list[dict[str, Any]],
    estilo_data: Optional[dict[str, Any]] = None,
) -> list[dict[str, Any]]:
    """Convierte una escena del breakdown en clips_input listos para generar_clips_veo.

    Extrae los diálogos de la escena, aplica la voz de cada personaje,
    y divide en clips según las reglas cuantitativas del estilo (veo config).

    Returns:
        Lista de dicts {clip_id, escena_id, lineas: [{hablante, dialogo_flow, voz}]}.
    """
    from historia import dividir_dialogo_en_clips

    veo = (estilo_data or {}).get("veo") or {}
    timing_s   = float(veo.get("timing_seconds",   8))
    words_per_s = float(veo.get("words_per_second", 2.75))
    max_words   = int(veo.get("max_words_per_clip", 23))

    escena_id = str(escena.get("id") or "E?")

    # Construir mapa nombre/id → voz del personaje
    voz_map: dict[str, str] = {}
    for p in personajes_en_escena:
        nombre = str(p.get("nombre") or p.get("nombre_en") or "")
        pid    = str(p.get("id") or "")
        voz    = str(p.get("voz") or "").strip()
        if nombre:
            voz_map[nombre.lower()] = voz
        if pid:
            voz_map[pid.lower()] = voz

    # Extraer líneas de diálogo de la escena
    lineas_raw: list[dict[str, Any]] = []
    for dialogo in (escena.get("dialogues") or []):
        hablante_id = str(dialogo.get("character_id") or "").strip()
        texto = str(dialogo.get("text") or dialogo.get("dialogo") or "").strip()
        if not texto:
            continue
        # Resolver nombre del hablante
        nombre_hablante = hablante_id
        for p in personajes_en_escena:
            if str(p.get("id") or "").lower() == hablante_id.lower():
                nombre_hablante = str(p.get("nombre") or p.get("nombre_en") or hablante_id)
                break
        voz = voz_map.get(hablante_id.lower()) or voz_map.get(nombre_hablante.lower()) or ""
        lineas_raw.append({
            "hablante": nombre_hablante,
            "dialogo": texto,
            "dialogo_flow": texto,  # el LLM o el usuario puede sobrescribir esto
            "voz": voz,
        })

    # Si no hay diálogos, crear un clip vacío (solo acción)
    if not lineas_raw:
        return [{
            "clip_id": f"{escena_id}_C1",
            "escena_id": escena_id,
            "lineas": [],
        }]

    # Dividir en clips
    grupos = dividir_dialogo_en_clips(lineas_raw, timing_s, words_per_s, max_words)

    return [
        {
            "clip_id": f"{escena_id}_C{i + 1}",
            "escena_id": escena_id,
            "lineas": grupo,
        }
        for i, grupo in enumerate(grupos)
    ]
