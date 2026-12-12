"""Línea base dorada de los prompts ensamblados (Fase 0 del plan de calidad).

Compara carácter por carácter la salida de:
  - ensamblar_prompt_personaje (pasos_llm.py)
  - ensamblar_prompt_escenario (historia.py)
  - ensamblar_prompt_veo (historia.py)
para tres estilos de referencia, con entradas fijas.

Reglas:
  - Personajes y escenarios: CUALQUIER diferencia rompe el CI. Es la plantilla
    ganadora y solo cambia por decisión explícita (Fase 7).
  - Veo: la línea base se guarda para vigilar; sus diferencias se revisan y se
    regeneran a propósito cuando cambien las fases 2 y 3 del plan.

Regenerar (tras un cambio aprobado):
    GOLDEN_REGENERAR=1 python -m pytest tests/test_golden_prompts.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

GOLDEN_DIR = Path(__file__).resolve().parent / "golden"
CATALOGO = SRC.parent / "data" / "estilos_catalogo.json"
ESTILOS_REF = ("animales_marinos", "piedra_preciosa", "pelicula_realista")


def _estilos_referencia() -> dict[str, dict]:
    data = json.loads(CATALOGO.read_text(encoding="utf-8"))
    planos: dict[str, dict] = {}
    for categoria in data if isinstance(data, list) else [data]:
        for e in (categoria.get("estilos") or []):
            planos[str(e.get("id"))] = e
    estilos = planos
    faltan = [s for s in ESTILOS_REF if s not in estilos]
    assert not faltan, f"estilos de referencia ausentes en el catálogo: {faltan}"
    return {s: estilos[s] for s in ESTILOS_REF}


def _personaje_fijo() -> dict:
    return {
        "nombre": "Mateo",
        "rol": "protagonista torpe",
        "descripcion_visual": "joven alto con gorra azul y mochila roja",
        "vestuario": "hoodie gris, jeans, zapatillas blancas",
        "ancla_consistencia": (
            "Young man in a gray hoodie and blue cap, carrying a red backpack; "
            "round face, short dark hair, friendly eyes."
        ),
        "identity_parts": {"head": "transparent diamond", "neck": "diamond", "hands": "diamond"},
        "forbidden_features": "no eyebrows, no human skin on head or hands",
        "looks": [
            {
                "id": "L1",
                "prenda_superior": "gray hoodie",
                "prenda_inferior": "blue jeans",
                "calzado": "white sneakers",
                "accesorios": "red backpack",
            }
        ],
    }


def _escenario_fijo() -> dict:
    return {
        "nombre": "Barbería de lujo",
        "atmosfera": "warm amber light, green velvet chair center frame",
        "iluminacion": "soft key light from the left",
        "objeto_clave_visible": "silver scissors",
        "descripcion_visual": "luxury barbershop interior with mirrors",
        "lugar": "Luxury barbershop, green velvet barber chair center.",
    }


def _clip_fijo() -> dict:
    return {
        "framing": "Medium two-shot. Both faces readable at all times.",
        "beats": [
            {"t": 0, "accion": "P2 lifts the bandage."},
            {"t": 2, "accion": "P1 sits up straight, chest out."},
            {"t": 7, "accion": "Hold: P1 smiling, P2 frozen."},
        ],
        "gag_visual": "Scissors hover above the tall crown.",
        "reaccion_del_afectado": "slow head tilt and one deadpan blink",
        "action_and_timing": "",
        "lineas": [
            {
                "hablante": "P1",
                "dialogo_flow": "I told you, be very careful with my crown.",
                "voz": "warm young male",
            }
        ],
        "look_ids": ["L1"],
    }


def _generar_salidas() -> dict[str, str]:
    from historia import ensamblar_prompt_escenario, ensamblar_prompt_veo
    from pasos_llm import ensamblar_prompt_personaje

    salidas: dict[str, str] = {}
    for estilo_id, estilo in _estilos_referencia().items():
        p = _personaje_fijo()
        esc = _escenario_fijo()
        clip = _clip_fijo()
        salidas[f"{estilo_id}__personaje.txt"] = ensamblar_prompt_personaje(
            p["ancla_consistencia"], estilo, p
        )
        salidas[f"{estilo_id}__escenario.txt"] = ensamblar_prompt_escenario(
            esc["descripcion_visual"], estilo, lugar=esc["lugar"]
        )
        salidas[f"{estilo_id}__veo.txt"] = ensamblar_prompt_veo(
            clip, [p], esc, estilo
        )
    return salidas


def _escribir_goldens(salidas: dict[str, str]) -> None:
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    for nombre, texto in salidas.items():
        (GOLDEN_DIR / nombre).write_text(texto, encoding="utf-8", newline="\n")


def test_golden_prompts_exactos() -> None:
    salidas = _generar_salidas()

    if os.getenv("GOLDEN_REGENERAR") == "1":
        _escribir_goldens(salidas)
        return

    assert GOLDEN_DIR.is_dir(), (
        "falta tests/golden/: corre GOLDEN_REGENERAR=1 python -m pytest "
        "tests/test_golden_prompts.py una vez para crear la línea base"
    )

    nombres_esperados = {
        f"{estilo}__{tipo}.txt" for estilo in ESTILOS_REF for tipo in ("personaje", "escenario", "veo")
    }
    existentes = {p.name for p in GOLDEN_DIR.glob("*.txt")}
    assert existentes == nombres_esperados, (
        f"golden desincronizado: sobran {sorted(existentes - nombres_esperados)}, "
        f"faltan {sorted(nombres_esperados - existentes)}"
    )

    for nombre, actual in salidas.items():
        esperado = (GOLDEN_DIR / nombre).read_text(encoding="utf-8")
        assert actual == esperado, (
            f"{nombre} cambió respecto de la línea base. Si el cambio es "
            "intencional (Fase 7), regenera con GOLDEN_REGENERAR=1 en el mismo "
            "commit y explica el porqué."
        )
