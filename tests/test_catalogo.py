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
            assert veo.get("max_words_per_clip") == 23
        elif estilo["id"] == "animales_marinos":
            assert veo.get("identity_lock_default") == marine_identity, (
                "animales_marinos no debe tener texto de gemas"
            )
            assert "gemstone" not in str(veo.get("keep_base", "")), (
                "animales_marinos keep_base no debe mencionar gemstone"
            )
            assert veo.get("timing_seconds") == 8
            assert veo.get("max_words_per_clip") == 23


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
