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
HISTORIA_MIN_PALABRAS = 50
HISTORIA_MAX_PALABRAS = 120
HISTORIA_MIN_SINOPSIS = 30   # chars -- conservado como floor de seguridad
HISTORIA_MAX_SINOPSIS = 800

from constants import HOOK_CATEGORIAS_VALIDAS as _HOOK_CATS_TUPLE

HOOK_CATEGORIAS_VALIDAS = set(_HOOK_CATS_TUPLE)

def _contar_palabras(texto: str) -> int:
    """Cuenta palabras separadas por espacios, sin puntuación."""
    return len(re.findall(r"\S+", texto))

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
        num_palabras = _contar_palabras(sinopsis)
        if num_palabras < HISTORIA_MIN_PALABRAS:
            errors.append(
                f"version_{i}: sinopsis demasiado corta ({num_palabras} palabras, "
                f"mínimo {HISTORIA_MIN_PALABRAS}). Amplía planteamiento, giro y remate."
            )
        if num_palabras > HISTORIA_MAX_PALABRAS:
            errors.append(
                f"version_{i}: sinopsis demasiado larga ({num_palabras} palabras, "
                f"máximo {HISTORIA_MAX_PALABRAS}). Recórtala sin perder los 3 momentos."
            )

        hook_cat = str(v.get("hook_categoria") or "").strip().lower()
        if hook_cat and hook_cat not in HOOK_CATEGORIAS_VALIDAS:
            errors.append(
                f"version_{i}: hook_categoria '{hook_cat}' no válido "
                f"(válidos: {', '.join(sorted(HOOK_CATEGORIAS_VALIDAS))})."
            )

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

    # Las 3 tesis deben ser idénticas
    tesis_set = {
        str(parsed.get(f"version_{i}", {}).get("tesis_central") or "").strip()
        for i in (1, 2, 3)
    }
    tesis_set.discard("")
    if len(tesis_set) > 1:
        errors.append(
            "Las 3 versiones tienen tesis_central distintas; deben ser copia exacta de la misma tesis."
        )

    return len(errors) == 0, errors


# ---------------------------------------------------------------------------
# Desglose (Paso 3): planos completos, personajes de la ficha, diálogos asignados
# ---------------------------------------------------------------------------

DESGLOSE_CAMPOS_ESCENA = ["id", "titulo", "duration_sec", "action", "characters_present", "dialogues"]
DESGLOSE_DURACION_MIN_POR_ESCENA = 4   # segundos (reducido de 6 para partes multipart cortas)
DESGLOSE_DURACION_MAX_POR_ESCENA = 12  # segundos (aumentado de 10 para narrativa compleja)
DESGLOSE_MARGEN_SUMA = 20              # tolerancia sobre el objetivo total (aumentado de 10)
DESGLOSE_MAX_PALABRAS_DIALOGO = 23     # límite Veo: ~8 s × 2.9 palabras/s redondeado
DESGLOSE_TOLERANCIA_ESCENAS = 2        # ±2 escenas sobre el esperado (aumentado de 1)

def validar_desglose(
    parsed: Any,
    ficha: dict[str, Any],
    version: dict[str, Any],
    duracion_objetivo_s: int | None = None,
    num_escenas_esperado: int | None = None,
    max_palabras_dialogo: int = DESGLOSE_MAX_PALABRAS_DIALOGO,
    modo: str = "remake",
) -> tuple[bool, list[str]]:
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
        # Rango de duración por escena
        dur = s.get("duration_sec")
        if dur is not None:
            try:
                dur_int = int(dur)
                if dur_int < DESGLOSE_DURACION_MIN_POR_ESCENA:
                    errors.append(
                        f"Escena {sid}: duration_sec={dur_int}s es menor al mínimo "
                        f"de {DESGLOSE_DURACION_MIN_POR_ESCENA}s."
                    )
                elif dur_int > DESGLOSE_DURACION_MAX_POR_ESCENA:
                    errors.append(
                        f"Escena {sid}: duration_sec={dur_int}s supera el máximo "
                        f"de {DESGLOSE_DURACION_MAX_POR_ESCENA}s."
                    )
            except (TypeError, ValueError):
                errors.append(f"Escena {sid}: duration_sec no es un número entero.")
        # Personajes presentes deben ser IDs válidos
        for pid in (s.get("characters_present") or []):
            if ids_validos and str(pid).upper() not in ids_validos:
                errors.append(f"Escena {sid}: personaje '{pid}' no existe en la ficha.")
        # Diálogos deben tener character_id y text; palabras ≤ max_palabras_dialogo
        for d in (s.get("dialogues") or []):
            if not d.get("character_id") or not str(d.get("text", "")).strip():
                errors.append(f"Escena {sid}: diálogo incompleto (falta character_id o text).")
            else:
                n_palabras = len(str(d.get("text", "")).split())
                if n_palabras > max_palabras_dialogo:
                    errors.append(
                        f"Escena {sid}: diálogo de '{d.get('character_id')}' "
                        f"tiene {n_palabras} palabras (máx {max_palabras_dialogo} para Veo)."
                    )

    # Check 1: número de escenas ±1 respecto al esperado
    if num_escenas_esperado is not None:
        n = len(scenes)
        tol = DESGLOSE_TOLERANCIA_ESCENAS
        if abs(n - num_escenas_esperado) > tol:
            errors.append(
                f"Se esperaban {num_escenas_esperado} escenas (±{tol}) "
                f"pero el desglose tiene {n}. "
                f"Ajusta el número de escenas."
            )

    # Check 2: personajes que deben aparecer en al menos una escena.
    # En remake: todos los personajes de la ficha.
    # En nueva_historia / segunda_parte: solo los personajes de la versión elegida.
    if modo in ("nueva_historia", "segunda_parte"):
        ids_requeridos = ids_personajes_version
    else:
        ids_requeridos = ids_personajes_ficha

    if ids_requeridos:
        ids_en_escenas: set[str] = set()
        for s in scenes:
            for pid in (s.get("characters_present") or []):
                ids_en_escenas.add(str(pid).upper())
        for pid in sorted(ids_requeridos):
            if pid not in ids_en_escenas:
                errors.append(
                    f"El personaje '{pid}' de la ficha no aparece en ninguna escena."
                )

    # Suma de duraciones vs objetivo total
    if duracion_objetivo_s is not None:
        suma = sum(
            int(s.get("duration_sec") or 0)
            for s in scenes
            if str(s.get("duration_sec") or "").lstrip("-").isdigit()
        )
        limite_sup = duracion_objetivo_s + DESGLOSE_MARGEN_SUMA
        if suma < duracion_objetivo_s:
            errors.append(
                f"Suma de duraciones {suma}s es menor al objetivo de {duracion_objetivo_s}s. "
                f"Alarga las escenas para alcanzar al menos {duracion_objetivo_s}s."
            )
        elif suma > limite_sup:
            errors.append(
                f"Suma de duraciones {suma}s supera el objetivo de {duracion_objetivo_s}s "
                f"+ margen ({limite_sup}s). Recorta algunas escenas."
            )

    return len(errors) == 0, errors


# ---------------------------------------------------------------------------
# Personajes (Paso 4): un registro por personaje, campos visuales completos
# ---------------------------------------------------------------------------

PERSONAJE_CAMPOS = ["id", "nombre", "rol", "ancla_consistencia", "prompt_visual_final"]
ROLES_VALIDOS = {"protagonista", "antagonista", "secundario", "narrador"}

def validar_personajes(
    parsed: Any,
    ficha: dict[str, Any],
    version: dict[str, Any] | None = None,
    modo: str = "",
) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(parsed, dict):
        return False, ["La respuesta no es un objeto JSON."]

    personajes = parsed.get("personajes") or []
    if not isinstance(personajes, list) or len(personajes) == 0:
        return False, ["El campo 'personajes' está vacío o ausente."]

    # IDs de referencia: en nueva_historia / segunda_parte la versión puede añadir
    # personajes nuevos (o adaptar reparto); en remake manda la ficha.
    ids_ficha = {str(p.get("id", "")) for p in (ficha.get("personajes") or [])}
    ids_version = {str(p.get("id", "")) for p in ((version or {}).get("personajes") or [])}
    if modo in ("nueva_historia", "segunda_parte"):
        ids_referencia = ids_version or ids_ficha
    else:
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
    from .steps import CAMPOS_REVISABLES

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
    **kwargs: Any,
) -> tuple[bool, list[str]]:
    ficha = ficha or {}
    version = version or {}
    if step_name == "historia":
        return validar_historia(parsed, ficha)
    if step_name == "desglose":
        _kw: dict[str, Any] = dict(
            duracion_objetivo_s=kwargs.get("duracion_objetivo_s"),
            num_escenas_esperado=kwargs.get("num_escenas_esperado"),
        )
        if kwargs.get("max_palabras_dialogo") is not None:
            _kw["max_palabras_dialogo"] = kwargs["max_palabras_dialogo"]
        _modo = kwargs.get("modo") or ""
        _ok, _errors = validar_desglose(parsed, ficha, version, modo=_modo, **_kw)
        # Para segunda_parte: validación adicional de no-repetición
        if _modo == "segunda_parte" and isinstance(parsed, dict):
            from .steps import resolver_cliffhanger as _resolver_cliff
            _planos_orig = kwargs.get("planos_originales") or (ficha.get("planos") or [])
            _cliff = _resolver_cliff(ficha)
            _c_ok, _c_errors = validar_continuacion(parsed, _planos_orig, _cliff)
            if not _c_ok:
                _errors = _errors + _c_errors
                _ok = False
        return _ok, _errors
    if step_name in ("revisar_desglose",):
        return validar_revisar_patches(parsed)
    if step_name in ("enriquecer_escenarios",):
        ok = isinstance(parsed, dict) and bool((parsed.get("escenarios") or []))
        return ok, [] if ok else ["escenarios vacío o ausente"]
    if step_name in ("enriquecer_animacion",):
        ok = isinstance(parsed, dict) and bool((parsed.get("planos") or []))
        return ok, [] if ok else ["planos vacío o ausente"]
    if step_name == "personajes":
        return validar_personajes(parsed, ficha, version, modo=str(kwargs.get("modo") or ""))
    if step_name == "titulos":
        return validar_titulos(parsed)
    if step_name == "veo_clips":
        return validar_veo_clips(parsed)
    # Paso sin validador específico: pasa siempre
    return True, []


# ---------------------------------------------------------------------------
# Veo clips (Paso 6b): presencia de clips y límite de palabras por clip
# ---------------------------------------------------------------------------

VEO_MAX_PALABRAS_CLIP = 23


def validar_veo_clips(parsed: Any) -> tuple[bool, list[str]]:
    """Verifica que cada clip tenga lineas y no supere el límite de palabras."""
    if not isinstance(parsed, dict) or not isinstance(parsed.get("clips"), list):
        return False, ["clips ausente o vacío en la respuesta veo_clips"]
    clips = parsed["clips"]
    if not clips:
        return False, ["clips ausente o vacío en la respuesta veo_clips"]

    errors: list[str] = []
    for i, clip in enumerate(clips):
        if not isinstance(clip, dict):
            errors.append(f"clip[{i}]: no es un objeto.")
            continue
        lineas = clip.get("lineas") or []
        if not isinstance(lineas, list):
            errors.append(f"clip[{i}]: el campo 'lineas' no es una lista.")
            continue
        total_palabras = sum(
            _contar_palabras(str(ln.get("dialogo_flow") or ln.get("dialogo") or ""))
            for ln in lineas
        )
        if total_palabras > VEO_MAX_PALABRAS_CLIP:
            errors.append(
                f"clip[{i}]: {total_palabras} palabras de diálogo superan el límite "
                f"de {VEO_MAX_PALABRAS_CLIP}. Recorta el diálogo de este clip."
            )

    return len(errors) == 0, errors


# ---------------------------------------------------------------------------
# Continuación (segunda_parte): validación determinista sin LLM
# ---------------------------------------------------------------------------

# Umbral de solapamiento de tokens permitido (Jaccard sobre palabras).
# Si el desglose repite más del 30 % de los tokens de los planos originales,
# probablemente copió el video anterior en lugar de continuarlo.
_OVERLAP_MAX: float = 0.30

# Número mínimo de palabras del cliffhanger que deben aparecer en el desglose.
_CLIFFHANGER_MIN_TOKENS: int = 2


def _tokenizar(texto: str) -> set[str]:
    """Tokens: minúsculas, solo letras y dígitos, largo >= 3, sin stopwords."""
    import re
    # Stopwords comunes en español para evitar falsos positivos en Jaccard
    _STOPWORDS = {
        "que", "del", "las", "los", "una", "para", "por", "con", "está", "son",
        "pero", "como", "más", "sin", "sus", "sobre", "tras", "donde", "cual",
        "cuando", "muy", "todo", "todos", "esta", "este", "ese", "esa", "estos",
        "esos", "aquí", "ahora", "después", "antes", "desde", "hasta", "entre",
        "mientras", "durante", "aunque", "porque", "sido", "está", "han", "hay",
    }
    tokens = {t for t in re.findall(r"[a-z\xc0-\xff0-9]+", texto.lower()) if len(t) >= 3}
    return tokens - _STOPWORDS


def validar_continuacion(
    desglose: dict,
    planos_originales: list,
    cliffhanger: str,
) -> tuple[bool, list[str]]:
    """Validacion determinista para desglose de segunda_parte.

    Verifica dos condiciones:
    1. El desglose no repite demasiados tokens de los planos del video anterior
       (solapamiento Jaccard <= _OVERLAP_MAX).
    2. El desglose nombra al menos _CLIFFHANGER_MIN_TOKENS palabras del cliffhanger.

    Args:
        desglose:          Dict con 'scenes' (output del LLM).
        planos_originales: Lista de planos de la ficha.
        cliffhanger:       Texto del cliffhanger (de resolver_cliffhanger).

    Returns:
        (ok, lista_de_errores)
    """
    errors: list[str] = []

    scenes = desglose.get("scenes") or []
    if not scenes:
        return False, ["El desglose no tiene escenas para validar."]

    # Tokens del desglose (acciones + dialogos)
    texto_desglose = " ".join(
        " ".join([
            str(s.get("action") or ""),
            " ".join(str(d.get("text") or "") for d in (s.get("dialogues") or [])),
        ])
        for s in scenes
    )
    tokens_desglose = _tokenizar(texto_desglose)

    # Tokens de los planos originales (accion / descripcion + dialogo + dialogo_asociado)
    texto_planos = " ".join(
        " ".join([
            str(p.get("accion") or p.get("descripcion") or p.get("description") or ""),
            str(p.get("dialogo") or p.get("dialogue") or ""),
            str(p.get("dialogo_asociado") or ""),
        ])
        for p in (planos_originales or [])
    )
    tokens_planos = _tokenizar(texto_planos)

    # Jaccard
    if tokens_planos and tokens_desglose:
        interseccion = tokens_desglose & tokens_planos
        union = tokens_desglose | tokens_planos
        jaccard = len(interseccion) / len(union) if union else 0.0
        if jaccard > _OVERLAP_MAX:
            errors.append(
                f"El desglose repite demasiados tokens del video original "
                f"(solapamiento={jaccard:.0%}, max={_OVERLAP_MAX:.0%}). "
                "Crea escenas nuevas en lugar de copiar el video anterior."
            )

    # El cliffhanger debe estar referenciado
    if cliffhanger and cliffhanger.strip():
        tokens_cliff = _tokenizar(cliffhanger)
        tokens_cliff_en_desglose = tokens_cliff & tokens_desglose
        if len(tokens_cliff_en_desglose) < _CLIFFHANGER_MIN_TOKENS:
            errors.append(
                f"El desglose no menciona el cliffhanger del video anterior "
                f"({len(tokens_cliff_en_desglose)}/{_CLIFFHANGER_MIN_TOKENS} tokens minimos). "
                "La primera escena debe partir del punto exacto donde termino el video anterior."
            )

    return len(errors) == 0, errors
