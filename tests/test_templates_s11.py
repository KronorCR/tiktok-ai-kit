"""
test_templates_s11.py -- Tests de las plantillas Jinja2 02-06 (S11).

Por cada plantilla (3 tests x 5 plantillas = 15):
  1. Renderiza sin error con datos mínimos.
  2. El bloque de RAG aparece cuando `rag_guiones` tiene datos (y no aparece sin ellos).
  3. El campo `estilo` del JSON de ejemplo coincide con el estilo de la plantilla.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from jinja2 import Environment, FileSystemLoader, StrictUndefined

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "src" / "templates"

# (fichero, estilo esperado)
PLANTILLAS = [
    ("plantilla_02.md.j2", "HISTORIA"),
    ("plantilla_03.md.j2", "LISTA"),
    ("plantilla_04.md.j2", "DRAMA"),
    ("plantilla_05.md.j2", "REACCION"),
    ("plantilla_06.md.j2", "EDUCATIVO"),
]

RAG_HEADER = "# REFERENCE VIRAL SCRIPTS"


def _render(nombre: str, **ctx) -> str:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        trim_blocks=True,
        lstrip_blocks=True,
        undefined=StrictUndefined,
    )
    return env.get_template(nombre).render(**ctx)


def _datos_minimos(estilo: str) -> dict:
    return {"duracion_s": 72, "estilo": estilo, "idioma": "es-419"}


def _seccion(texto: str, inicio: str, fin: str) -> str:
    i = texto.index(inicio)
    return texto[i:texto.index(fin, i)]


@pytest.mark.parametrize("nombre,estilo", PLANTILLAS)
def test_renderiza_con_datos_minimos(nombre: str, estilo: str) -> None:
    out = _render(nombre, **_datos_minimos(estilo))

    assert out.strip()
    for seccion in ("# ROLE", "# TASK", "# CHARACTERS", "# OUTPUT FORMAT", "# RULES"):
        assert seccion in out, f"{nombre}: falta {seccion}"
    # Sin restos de sintaxis Jinja sin resolver
    assert "{{" not in out and "{%" not in out and "{#" not in out
    # Las variables obligatorias llegan al texto
    assert "72-second video" in out
    assert "es-419" in out
    # Sin variables opcionales: no hay tesis ni RAG, y no hay personajes fijados
    assert "# SUGGESTED THESIS" not in out
    assert RAG_HEADER not in out
    assert "No characters." in out


@pytest.mark.parametrize("nombre,estilo", PLANTILLAS)
def test_bloque_rag_aparece_con_datos(nombre: str, estilo: str) -> None:
    rag = [
        {"guion_completo": "  Guion viral alfa con gancho fuerte.  "},
        {"guion_completo": "Guion viral beta con otro ritmo."},
    ]
    out = _render(nombre, **_datos_minimos(estilo), rag_guiones=rag)

    assert RAG_HEADER in out
    assert "## Reference 1" in out and "## Reference 2" in out
    assert "Guion viral alfa con gancho fuerte." in out  # `trim` aplicado
    assert "Guion viral beta con otro ritmo." in out
    assert "Do NOT copy sentences" in out

    # Lista vacía o None => el bloque desaparece
    for vacio in ([], None):
        sin = _render(nombre, **_datos_minimos(estilo), rag_guiones=vacio)
        assert RAG_HEADER not in sin


@pytest.mark.parametrize("nombre,estilo", PLANTILLAS)
def test_estilo_del_json_coincide_con_la_plantilla(nombre: str, estilo: str) -> None:
    out = _render(nombre, **_datos_minimos(estilo))

    # 1) El JSON de ejemplo lleva el estilo recibido
    m = re.search(r'"estilo":\s*"([^"]+)"', out)
    assert m is not None, f"{nombre}: no hay campo estilo en el JSON de ejemplo"
    assert m.group(1) == estilo

    # 2) La plantilla es realmente de ese estilo: su ROLE lo nombra explícitamente
    role = _seccion(out, "# ROLE", "# TASK")
    assert f"{estilo} style" in role, f"{nombre}: el ROLE no menciona el estilo {estilo}"

    # 3) ...y no nombra a ninguno de los otros cuatro estilos
    for _, otro in PLANTILLAS:
        if otro != estilo:
            assert f"{otro} style" not in role
