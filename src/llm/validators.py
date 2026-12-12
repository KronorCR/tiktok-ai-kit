"""
llm/validators.py -- Validación sin LLM tras cada paso.
Devuelve (ok: bool, errors: list[str]).
Los mensajes de error son legibles por el modelo (se reinyectan en el reintento).
"""
from __future__ import annotations

import re
from typing import Any


def _field(d: Any, *keys: str) -> Any:
    for k in keys:
        if isinstance(d, dict):
            d = d.get(k)
        else:
            return None
    return d


# ---------------------------------------------------------------------------
# Historia (Paso 2): 3 versiones con campos obligatorios y personajes presentes
# ---------------------------------------------------------------------------

HISTORIA_CAMPOS = ["titulo", "angulo", "personajes", "sinopsis", "gancho_final", "tesis_central"]
HISTORIA_MIN_SINOPSIS = 30   # chars (60 palabras = ~300 chars; mínimo relajado)
HISTORIA_MAX_SINOPSIS = 800

def validar_historia(parsed: Any, ficha: dict[str, Any]) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(parsed, dict):
        return False, ["La respuesta no es un objeto JSON."]

    versiones = [parsed.get(f"version_{i}") for i in (1, 2, 3)]
    if not all(isinstance(v, dict) for v in versiones):
        return False, ["Faltan una o más versiones (version_1, version_2, version_3)."]

    nombres_ficha = {str(p.get("nombre", "")).lower() for p in (ficha.get("personajes") or [])}

    for i, v in enumerate(versiones, start=1):
        # Normalizar nombres de campos alternativos que el modelo puede usar
        aliases = {
            "personajes":   ["characters", "chars", "cast"],
            "sinopsis":     ["synopsis", "descripcion", "summary", "resumen"],
            "gancho_final": ["hook", "gancho", "cliffhanger", "hook_final"],
            "angulo":       ["angle", "perspective", "enfoque"],
            "tesis_central":["tesis", "thesis", "mensaje_central"],
        }
        for campo_es, alts in aliases.items():
            if not v.get(campo_es):
                for alt in alts:
                    if v.get(alt):
                        v[campo_es] = v[alt]
                        break

        for campo in HISTORIA_CAMPOS:
            if not str(v.get(campo) or "").strip():
                errors.append(f"version_{i}: falta el campo '{campo}'.")

        sinopsis = str(v.get("sinopsis") or "")
        if len(sinopsis) < HISTORIA_MIN_SINOPSIS:
            errors.append(f"version_{i}: sinopsis demasiado corta ({len(sinopsis)} chars, mínimo {HISTORIA_MIN_SINOPSIS}).")
        if len(sinopsis) > HISTORIA_MAX_SINOPSIS:
            errors.append(f"version_{i}: sinopsis demasiado larga ({len(sinopsis)} chars, máximo {HISTORIA_MAX_SINOPSIS}).")

        # Al menos un nombre de personaje de la ficha debe aparecer en la sinopsis
        if nombres_ficha:
            texto_version = (sinopsis + str(v.get("titulo", "")) + str(v.get("angulo", ""))).lower()
            # Comparar también por palabras individuales del nombre (ej: "Elena" de "Mamá Elena")
            tokens_ficha = {
                token
                for nombre in nombres_ficha
                for token in nombre.split()
                if len(token) > 3  # ignora palabras cortas como "la", "el", etc.
            }
            encontrado = (
                any(nombre in texto_version for nombre in nombres_ficha if nombre)
                or any(token in texto_version for token in tokens_ficha)
            )
            if not encontrado:
                errors.append(f"version_{i}: ningún personaje de la ficha aparece en la sinopsis.")

    return len(errors) == 0, errors


# ---------------------------------------------------------------------------
# Desglose (Paso 3): planos completos, personajes de la ficha, diálogos asignados
# ---------------------------------------------------------------------------

DESGLOSE_CAMPOS_ESCENA = ["id", "titulo", "duration_sec", "action", "characters_present", "dialogues"]

def validar_desglose(parsed: Any, ficha: dict[str, Any], version: dict[str, Any]) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(parsed, dict):
        return False, ["La respuesta no es un objeto JSON."]

    # Normalizar clave raíz: "escenas" o "scenes"
    if not parsed.get("scenes") and parsed.get("escenas"):
        parsed["scenes"] = parsed["escenas"]

    scenes = parsed.get("scenes") or []
    if not isinstance(scenes, list) or len(scenes) == 0:
        return False, ["El campo 'scenes' está vacío o ausente."]
    if len(scenes) < 3:
        errors.append(f"Solo {len(scenes)} escena(s); se esperan al menos 3.")

    ids_personajes_ficha = {str(p.get("id", "")).upper() for p in (ficha.get("personajes") or [])}
    ids_personajes_version = {str(p.get("id", "")).upper() for p in (version.get("personajes") or [])}
    ids_validos = ids_personajes_ficha | ids_personajes_version

    for s in scenes:
        sid = s.get("id", "?")
        # Normalizar nombres de campos alternativos que el modelo puede usar (inglés vs español)
        aliases_escena = {
            "titulo":             ["title", "name", "nombre", "scene_title"],
            "duration_sec":       ["duration", "duration_s", "duracion", "duracion_sec", "seconds"],
            "action":             ["accion", "description", "desc", "scene_description"],
            "characters_present": ["characters", "personajes", "chars", "character_ids"],
        }
        for campo_es, alts in aliases_escena.items():
            if s.get(campo_es) is None:
                for alt in alts:
                    if s.get(alt) is not None:
                        s[campo_es] = s[alt]
                        break
        # Normalizar diálogos: character_id puede venir como "character", "speaker", "personaje"
        for d in (s.get("dialogues") or []):
            if not d.get("character_id"):
                for alt in ["character", "speaker", "personaje", "persona", "char_id"]:
                    if d.get(alt):
                        d["character_id"] = d[alt]
                        break
            if not d.get("text"):
                for alt in ["content", "dialogue", "line", "texto", "dialogo"]:
                    if d.get(alt):
                        d["text"] = d[alt]
                        break

        for campo in DESGLOSE_CAMPOS_ESCENA:
            if s.get(campo) is None:
                errors.append(f"Escena {sid}: falta el campo '{campo}'.")
        # Personajes presentes deben ser IDs válidos
        for pid in (s.get("characters_present") or []):
            if ids_validos and str(pid).upper() not in ids_validos:
                errors.append(f"Escena {sid}: personaje '{pid}' no existe en la ficha.")
        # Diálogos deben tener character_id y text
        for d in (s.get("dialogues") or []):
            if not d.get("character_id") or not str(d.get("text", "")).strip():
                errors.append(f"Escena {sid}: diálogo incompleto (falta character_id o text).")

    return len(errors) == 0, errors


# ---------------------------------------------------------------------------
# Personajes (Paso 4): un registro por personaje, campos visuales completos
# ---------------------------------------------------------------------------

PERSONAJE_CAMPOS = ["id", "nombre", "rol", "ancla_consistencia", "prompt_visual_final"]
ROLES_VALIDOS = {"protagonista", "antagonista", "secundario", "narrador"}

def validar_personajes(parsed: Any, ficha: dict[str, Any], version: dict[str, Any] | None = None) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(parsed, dict):
        return False, ["La respuesta no es un objeto JSON."]

    personajes = parsed.get("personajes") or []
    if not isinstance(personajes, list) or len(personajes) == 0:
        return False, ["El campo 'personajes' está vacío o ausente."]

    # IDs de referencia: ficha principal, o version_elegida cuando ficha está vacía
    ids_ficha = {str(p.get("id", "")) for p in (ficha.get("personajes") or [])}
    ids_version = {str(p.get("id", "")) for p in ((version or {}).get("personajes") or [])}
    ids_referencia = ids_ficha or ids_version  # usa lo que haya

    ids_respuesta = {str(p.get("id", "")) for p in personajes}

    if ids_referencia:
        faltantes = ids_referencia - ids_respuesta
        if faltantes:
            errors.append(f"Faltan personajes de la ficha: {', '.join(sorted(faltantes))}.")

    for p in personajes:
        pid = p.get("id", "?")
        for campo in PERSONAJE_CAMPOS:
            if not str(p.get(campo) or "").strip():
                errors.append(f"Personaje {pid}: falta o está vacío el campo '{campo}'.")
        rol = str(p.get("rol") or "").lower()
        if rol and rol not in ROLES_VALIDOS:
            errors.append(f"Personaje {pid}: rol '{rol}' no válido (esperado: {ROLES_VALIDOS}).")

    return len(errors) == 0, errors


# ---------------------------------------------------------------------------
# Títulos (Paso 7): N títulos, longitud, sin duplicados
# ---------------------------------------------------------------------------

TITULO_MAX_CHARS = 100
HASHTAG_PATTERN = re.compile(r"^#\w+$")

def validar_titulos(parsed: Any) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(parsed, dict):
        return False, ["La respuesta no es un objeto JSON."]

    for key in ("titulo_1", "titulo_2", "titulo_3"):
        t = str(parsed.get(key) or "").strip()
        if not t:
            errors.append(f"Falta '{key}'.")
        elif len(t) > TITULO_MAX_CHARS:
            errors.append(f"'{key}' supera {TITULO_MAX_CHARS} caracteres ({len(t)}).")

    titulos = [str(parsed.get(f"titulo_{i}") or "") for i in (1, 2, 3)]
    if len(set(t.lower() for t in titulos if t)) < len([t for t in titulos if t]):
        errors.append("Hay títulos duplicados.")

    hashtags = parsed.get("hashtags") or []
    if not isinstance(hashtags, list) or len(hashtags) == 0:
        errors.append("El campo 'hashtags' está vacío o ausente.")

    return len(errors) == 0, errors


# ---------------------------------------------------------------------------
# Dispatch: llama al validador correcto por nombre de paso
# ---------------------------------------------------------------------------

def validar_revisar_patches(parsed: Any) -> tuple[bool, list[str]]:
    """La revisión devuelve parches {cambios:[{scene_id, campo, valor}]}."""
    if not isinstance(parsed, dict) or not isinstance(parsed.get("cambios"), list):
        return False, ["revisar_desglose: falta la lista 'cambios'"]
    from llm.steps import CAMPOS_REVISABLES

    errores: list[str] = []
    for i, cambio in enumerate(parsed["cambios"]):
        if not isinstance(cambio, dict):
            errores.append(f"cambios[{i}]: no es un objeto")
            continue
        scene_id = cambio.get("scene_id")
        campo = cambio.get("campo")
        valor = cambio.get("valor")
        if scene_id in (None, ""):
            errores.append(f"cambios[{i}]: scene_id vacío")
        if campo not in CAMPOS_REVISABLES:
            errores.append(
                f"cambios[{i}]: campo {campo!r} no permitido "
                f"(válidos: {', '.join(CAMPOS_REVISABLES)})"
            )
        if not isinstance(valor, str) or not valor.strip():
            errores.append(f"cambios[{i}]: valor vacío")
        if campo == "duration_sec" and not str(valor or "").strip().isdigit():
            errores.append(f"cambios[{i}]: duration_sec debe ser dígitos")
    return (not errores), errores


def validar(
    step_name: str,
    parsed: Any,
    ficha: dict[str, Any] | None = None,
    version: dict[str, Any] | None = None,
) -> tuple[bool, list[str]]:
    ficha = ficha or {}
    version = version or {}
    if step_name == "historia":
        return validar_historia(parsed, ficha)
    if step_name == "desglose":
        return validar_desglose(parsed, ficha, version)
    if step_name in ("revisar_desglose",):
        return validar_revisar_patches(parsed)
    if step_name in ("enriquecer_escenarios",):
        ok = isinstance(parsed, dict) and bool((parsed.get("escenarios") or []))
        return ok, [] if ok else ["escenarios vacío o ausente"]
    if step_name in ("enriquecer_animacion",):
        ok = isinstance(parsed, dict) and bool((parsed.get("planos") or []))
        return ok, [] if ok else ["planos vacío o ausente"]
    if step_name == "personajes":
        return validar_personajes(parsed, ficha, version)
    if step_name == "titulos":
        return validar_titulos(parsed)
    if step_name == "veo_clips":
        ok = isinstance(parsed, dict) and bool(parsed.get("clips"))
        return ok, ([] if ok else ["clips ausente o vacío en la respuesta veo_clips"])
    # Paso sin validador específico: pasa siempre
    return True, []
