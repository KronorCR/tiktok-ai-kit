"""Fase 2: cada estilo del catálogo es un paquete completo y validado."""
from __future__ import annotations

import json
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

RAIZ = Path(__file__).resolve().parents[1]
CATALOGO = RAIZ / "data" / "estilos_catalogo.json"
TIPOS = RAIZ / "data" / "tipos_personaje.json"

ESTILOS_REFERENCIA = ("animales_marinos", "piedra_preciosa")


def _estilos() -> list[dict]:
    data = json.loads(CATALOGO.read_text(encoding="utf-8"))
    return [e for categoria in data for e in (categoria.get("estilos") or [])]


def _tipos() -> dict:
    return json.loads(TIPOS.read_text(encoding="utf-8"))


def test_catalogo_tiene_veinticuatro_estilos() -> None:
    assert len(_estilos()) == 24


def test_todo_estilo_pasa_el_contrato_estilo_pack() -> None:
    from style_pack import validar_estilo

    data = json.loads(CATALOGO.read_text(encoding="utf-8"))
    errores_por_estilo = {
        e["id"]: validar_estilo(e, categoria=categoria.get("categoria"))
        for categoria in data
        for e in (categoria.get("estilos") or [])
    }
    rotos = {k: v for k, v in errores_por_estilo.items() if v}
    assert not rotos, f"estilos incompletos: {rotos}"


def test_tipo_personaje_de_cada_estilo_existe_en_la_tabla() -> None:
    tipos = _tipos()
    faltantes = [
        (e["id"], e.get("tipo_personaje"))
        for e in _estilos()
        if e.get("tipo_personaje") not in tipos
    ]
    assert not faltantes, f"tipos sin regla: {faltantes}"


def test_tabla_de_tipos_cubre_los_catorce_tipos() -> None:
    tipos_en_catalogo = {e.get("tipo_personaje") for e in _estilos()}
    assert tipos_en_catalogo == set(_tipos().keys())


def test_estilos_de_referencia_conservan_el_veo_de_gemas() -> None:
    """piedra_preciosa conserva el veo de gemas exacto; animales_marinos usa el de animales marinos."""
    gem_identity = (
        "Every surface that is not clothing is faceted gemstone. Eyes are large "
        "glossy orbs etched into the gem facet — no separate eyebrows, no "
        "eyelashes outside the crystal surface."
    )
    gem_keep = (
        "Smooth glossy gem surfaces on every head, neck, shoulder, arm and hand. "
        "Intact unbroken gems. Well-formed hands with five fingers each. "
        "No flesh-colored skin anywhere. No text or watermark."
    )
    marine_identity = (
        "The character is an anthropomorphic marine animal: same species silhouette, "
        "fin shape, scale or skin texture and eye color in every clip."
    )
    for estilo in _estilos():
        veo = estilo.get("veo") or {}
        if estilo["id"] == "piedra_preciosa":
            assert veo.get("identity_lock_default") == gem_identity
            assert veo.get("keep_base") == gem_keep
            assert veo.get("timing_seconds") == 8
            # max_words_per_clip = floor(timing_seconds * words_per_second) = floor(8 * 2.75) = 22
            assert veo.get("max_words_per_clip") == 22
        elif estilo["id"] == "animales_marinos":
            assert veo.get("identity_lock_default") == marine_identity, (
                "animales_marinos no debe tener texto de gemas"
            )
            assert "gemstone" not in str(veo.get("keep_base", "")), (
                "animales_marinos keep_base no debe mencionar gemstone"
            )
            assert veo.get("timing_seconds") == 8
            # max_words_per_clip = floor(8 * 2.75) = 22
            assert veo.get("max_words_per_clip") == 22


def test_leak_terms_no_incluye_terminos_del_propio_tipo() -> None:
    tipos = _tipos()
    for estilo in _estilos():
        propios = set(tipos[estilo["tipo_personaje"]].get("leak_terms", []))
        cruzados = set(estilo.get("leak_terms") or [])
        assert cruzados, f"{estilo['id']}: leak_terms vacío"
        assert not (propios & cruzados), (
            f"{estilo['id']}: leak_terms contiene términos de su propio tipo"
        )


def test_estilo_propio_puede_vivir_sin_style_prompt_y_los_demas_no() -> None:
    for estilo in _estilos():
        tiene_prompt = bool(str(estilo.get("style_prompt") or "").strip())
        if estilo["id"] == "estilo_propio":
            continue  # style_prompt llega tras extraerlo de la imagen de referencia
        assert tiene_prompt, f"{estilo['id']}: style_prompt vacío"


def test_max_words_per_clip_coherente_con_timing_y_wps() -> None:
    """max_words_per_clip debe ser floor(timing_seconds * words_per_second) para cada estilo."""
    import math
    for estilo in _estilos():
        veo = estilo.get("veo") or {}
        t = veo.get("timing_seconds", 8)
        w = veo.get("words_per_second", 2.75)
        esperado = int(math.floor(t * w))
        actual = veo.get("max_words_per_clip")
        assert actual == esperado, (
            f"{estilo['id']}: max_words_per_clip={actual}, esperado {esperado} "
            f"(floor({t} * {w}))"
        )


def test_los_nueve_tipos_sin_regla_ahora_la_tienen() -> None:
    tipos = _tipos()
    sin_regla_antes = [
        "cabeza_de_fruta",
        "humano_caricatura",
        "humano_ilustrado",
        "humano_artesanal",
        "criatura",
        "robot",
        "elemento",
        "humano_inspirado_en_fruta",
        "segun_referencia",
    ]
    for tipo in sin_regla_antes:
        assert tipo in tipos and tipos[tipo].get("avoid"), f"{tipo}: sin regla AVOID"


def test_robots_vintage_no_prohíbe_chrome() -> None:
    """robots_vintage usa chrome en su style_prompt: no debe estar en leak_terms."""
    for estilo in _estilos():
        if estilo["id"] != "robots_vintage":
            continue
        leak = estilo.get("leak_terms") or []
        assert "chrome" not in leak, (
            "robots_vintage: chrome no debe estar en leak_terms porque es parte del estilo"
        )
        # sí debe seguir siendo un robot con texto específico
        veo = estilo.get("veo") or {}
        assert "chrome" in veo.get("identity_lock_default", ""), (
            "robots_vintage: identity_lock_default debe mencionar chrome"
        )
        assert "chrome" in veo.get("keep_base", ""), (
            "robots_vintage: keep_base debe mencionar chrome"
        )


def test_estilos_especificos_no_son_genericos() -> None:
    """Los estilos con override tienen texto propio, no el texto genérico del tipo."""
    genericos = {
        "glamour": "elongated",        # no el genérico "head shape, hair silhouette"
        "encanto": "embroidered",       # no el genérico
        "monstruos_tiernos": "monster", # no "small friendly creature" genérico
        "bebes_dragon": "dragon",
        "cuento_de_hadas": "fairy-tale",
        "anime_dramatico": "anime",
        "comic_novela_grafica": "graphic novel",
    }
    for estilo in _estilos():
        palabra = genericos.get(estilo["id"])
        if palabra is None:
            continue
        veo = estilo.get("veo") or {}
        ident = veo.get("identity_lock_default", "").lower()
        assert palabra.lower() in ident, (
            f"{estilo['id']}: identity_lock_default no contiene '{palabra}' — puede ser texto genérico"
        )

    """bubble_tea y cafe_gourmet son vasos/tazas, no gemas: sus campos veo no deben mencionar gemstone."""
    for estilo in _estilos():
        if estilo["id"] not in ("bubble_tea", "cafe_gourmet"):
            continue
        veo = estilo.get("veo") or {}
        for campo, valor in veo.items():
            if isinstance(valor, str):
                assert "faceted gemstone" not in valor, (
                    f"{estilo['id']}.veo.{campo} contiene texto de gemas: {valor[:60]!r}"
                )
        # gemstone debe estar en leak_terms (es un término prohibido para ellos)
        assert "gemstone" in (estilo.get("leak_terms") or []), (
            f"{estilo['id']}: gemstone debe estar en leak_terms"
        )
        assert "faceted" in (estilo.get("leak_terms") or []), (
            f"{estilo['id']}: faceted debe estar en leak_terms"
        )


def test_leak_terms_no_contradicen_texto_propio() -> None:
    """El prompt de historia no inyecta como PROHIBIDO términos del propio estilo.

    _negative_rules_lineas() filtra los leak_terms que ya aparecen en el texto
    propio antes de inyectarlos. Este test verifica que el texto generado por
    esa función nunca liste un término que el mismo estilo usa en su casting_rule,
    keep_base, style_prompt u otros campos de texto.

    Si falla: revisar _negative_rules_lineas() en src/llm/steps.py --
    el filtro debe excluir los términos que aparecen en el texto propio del estilo.
    """
    from llm.steps import _negative_rules_lineas

    campos_propios = (
        "identity_lock_default", "keep_base", "performance_note",
        "casting_rule", "style_prompt", "negative_rules",
    )
    campos_veo = (
        "identity_lock_default", "keep_base", "identity_template",
        "keep_extra_template", "reinforce_note",
    )

    contradicciones: list[str] = []
    for estilo in _estilos():
        veo = estilo.get("veo") or {}
        texto_propio = " ".join(
            str(estilo.get(c) or "") for c in campos_propios
        ) + " " + " ".join(str(veo.get(c) or "") for c in campos_veo)
        texto_lc = texto_propio.lower()

        # Texto que _negative_rules_lineas inyecta en el prompt del LLM
        lineas = _negative_rules_lineas(estilo)

        # Extraer solo la línea de leak_terms (la que dice "No uses estos términos de otros estilos:")
        linea_leak = next(
            (l for l in lineas.splitlines() if "No uses estos términos de otros estilos" in l),
            "",
        ).lower()

        if not linea_leak:
            continue  # El filtro eliminó todos los leak_terms -> sin contradicción posible

        # Ningún término propio del estilo debe aparecer en esa línea
        for termino in (estilo.get("leak_terms") or []):
            t = str(termino).lower().strip()
            if not t:
                continue
            es_propio = t in texto_lc
            # Verificar que el término aparece como elemento separado en la lista
            # de la línea de leak (separada por comas), no como substring de otro.
            # Ejemplo: "robot" en "claymation, robot joints" NO debe contar porque
            # "robot joints" es el término propio de esa lista, no "robot" solo.
            import re as _re
            # Extraer la lista de términos de la línea: todo lo que sigue al ":"
            parte_lista = linea_leak.split(":", 1)[-1] if ":" in linea_leak else linea_leak
            terminos_en_linea = {tok.strip() for tok in parte_lista.split(",")}
            en_linea = t in terminos_en_linea
            if es_propio and en_linea:
                campos_donde = [
                    c for c in campos_propios
                    if t in str(estilo.get(c) or "").lower()
                ] + [
                    f"veo.{c}" for c in campos_veo
                    if t in str(veo.get(c) or "").lower()
                ]
                contradicciones.append(
                    f"{estilo['id']!r}: {termino!r} es propio "
                    f"(en {campos_donde}) pero aparece en PROHIBIDO del prompt"
                )

    assert not contradicciones, (
        "El prompt de historia prohíbe términos que el mismo estilo usa "
        "(instrucciones contradictorias para el LLM):\n"
        + "\n".join(f"  - {c}" for c in contradicciones)
    )


# ---------------------------------------------------------------------------
# Fase 6: camera_policy, camera_lock limpio, style_prompt en rango
# ---------------------------------------------------------------------------

VALID_CAMERA_POLICIES = {"locked", "slow_push", "static_panel", "jitter_allowed", "particle_inframe"}

CAMERA_LOCK_FROM_POLICY = {
    "locked":          "Fixed tripod camera, no zoom, no push-in, no pan, no cuts. End framing identical to start framing.",
    "slow_push":       "Fixed tripod. Very slow push-in on emotional beats only. No pan, no cuts. End framing near-identical to start framing.",
    "static_panel":    "Static panel composition, no camera movement. Hard cuts between panels are acceptable. Each clip is one panel.",
    "jitter_allowed":  "Fixed tripod camera, no zoom, no pan. Slight jitter from stop-motion animation is expected and desired. End framing identical to start framing.",
    "particle_inframe":"Fixed tripod camera, no zoom, no cuts. Particle effects in-frame only. End framing identical to start framing.",
}


def test_todos_los_estilos_tienen_camera_policy() -> None:
    """Todos los estilos tienen camera_policy en su bloque veo."""
    sin_policy = [e["id"] for e in _estilos() if "camera_policy" not in e.get("veo", {})]
    assert not sin_policy, f"Estilos sin camera_policy: {sin_policy}"


def test_camera_policy_valores_validos() -> None:
    """Todos los camera_policy son uno de los valores permitidos."""
    invalidos = [
        f"{e['id']}: {e['veo'].get('camera_policy')!r}"
        for e in _estilos()
        if e.get("veo", {}).get("camera_policy") not in VALID_CAMERA_POLICIES
    ]
    assert not invalidos, f"camera_policy invalidos: {invalidos}"


def test_camera_lock_coherente_con_policy() -> None:
    """camera_lock de cada estilo coincide con el texto canónico de su camera_policy."""
    errores = []
    for e in _estilos():
        veo = e.get("veo", {})
        policy = veo.get("camera_policy", "locked")
        expected = CAMERA_LOCK_FROM_POLICY.get(policy, "")
        actual = veo.get("camera_lock", "")
        if actual != expected:
            errores.append(f"{e['id']!r}: policy={policy!r} expected={expected!r} got={actual!r}")
    assert not errores, "camera_lock no coincide con camera_policy:\n" + "\n".join(errores)


def test_anime_camera_lock_sin_velocidad_numerica() -> None:
    """anime_dramatico ya no tiene '0.05x' en camera_lock."""
    for e in _estilos():
        if e["id"] == "anime_dramatico":
            cam = e.get("veo", {}).get("camera_lock", "")
            assert "0.05x" not in cam, f"anime_dramatico camera_lock aun tiene '0.05x': {cam!r}"
            assert "slow push-in" in cam.lower() or "very slow" in cam.lower(), \
                f"anime_dramatico camera_lock debe describir push-in lento: {cam!r}"


def test_style_prompt_longitud_en_rango() -> None:
    """Todos los style_prompt no-nulos miden entre 150 y 350 caracteres."""
    fuera = []
    for e in _estilos():
        sp = e.get("style_prompt")
        if sp is None:
            continue  # estilo_propio usa prompt extraido de imagen
        L = len(sp)
        if L < 150 or L > 350:
            fuera.append(f"{e['id']!r}: {L} chars")
    assert not fuera, "style_prompt fuera del rango 150-350:\n" + "\n".join(fuera)


