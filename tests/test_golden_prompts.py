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

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

GOLDEN_DIR = Path(__file__).resolve().parent / "golden"
CATALOGO = SRC.parent / "data" / "estilos_catalogo.json"
ESTILOS_REF = ("animales_marinos", "piedra_preciosa", "pelicula_realista")
TIPOS = ("personaje", "escenario", "veo")

# Producto cartesiano: 3 estilos × 3 tipos = 9 casos independientes
CASOS = [(e, t) for e in ESTILOS_REF for t in TIPOS]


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


def _generar_salida_para(estilo: dict, tipo: str) -> str:
    """Genera la salida de un ensamblador para un estilo y tipo dados."""
    from historia import ensamblar_prompt_escenario, ensamblar_prompt_veo
    from pasos_llm import ensamblar_prompt_personaje

    p = _personaje_fijo()
    esc = _escenario_fijo()
    clip = _clip_fijo()

    if tipo == "personaje":
        return ensamblar_prompt_personaje(p["ancla_consistencia"], estilo, p)
    if tipo == "escenario":
        return ensamblar_prompt_escenario(esc["descripcion_visual"], estilo, lugar=esc["lugar"])
    # tipo == "veo"
    return ensamblar_prompt_veo(clip, [p], esc, estilo)


def _regenerar_todos() -> None:
    """Escribe los 9 archivos dorados con la salida actual."""
    estilos = _estilos_referencia()
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    for estilo_id, estilo in estilos.items():
        for tipo in TIPOS:
            nombre = f"{estilo_id}__{tipo}.txt"
            texto = _generar_salida_para(estilo, tipo)
            (GOLDEN_DIR / nombre).write_text(texto, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# Test parametrizado: 1 caso por combinación estilo × tipo = 9 tests
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("estilo_id,tipo", CASOS, ids=[f"{e}__{t}" for e, t in CASOS])
def test_golden_prompt(estilo_id: str, tipo: str) -> None:
    """Verifica que el prompt para (estilo_id, tipo) no cambió respecto del dorado."""
    if os.getenv("GOLDEN_REGENERAR") == "1":
        # En modo regeneración, recrea todos los goldens y salta la comparación
        _regenerar_todos()
        return

    assert GOLDEN_DIR.is_dir(), (
        "falta tests/golden/: corre GOLDEN_REGENERAR=1 python -m pytest "
        "tests/test_golden_prompts.py una vez para crear la línea base"
    )

    nombre = f"{estilo_id}__{tipo}.txt"
    golden_path = GOLDEN_DIR / nombre
    assert golden_path.exists(), (
        f"falta {nombre} en tests/golden/. Regenera con "
        "GOLDEN_REGENERAR=1 python -m pytest tests/test_golden_prompts.py"
    )

    estilos = _estilos_referencia()
    actual = _generar_salida_para(estilos[estilo_id], tipo)
    esperado = golden_path.read_text(encoding="utf-8")

    assert actual == esperado, (
        f"{nombre} cambió respecto de la línea base.\n"
        f"Primeros 200 chars actuales:  {actual[:200]!r}\n"
        f"Primeros 200 chars esperados: {esperado[:200]!r}\n"
        "Si el cambio es intencional (Fase 7), regenera con "
        "GOLDEN_REGENERAR=1 en el mismo commit y explica el porqué."
    )
