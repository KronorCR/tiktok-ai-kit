"""
tests/test_templates.py -- Tests de src/templates/plantilla_01.md.j2 (prompt de L2).

Se renderiza con StrictUndefined: cualquier variable no declarada en el contexto
y no protegida con `is defined` hace fallar el test.

conftest.py (raíz) ya agrega src/ al sys.path.
"""

from pathlib import Path
from typing import get_args

import pytest
from jinja2 import Environment, FileSystemLoader, StrictUndefined

import config as cfg
from schemas import CtaTipo, HookCategoria

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "src" / "templates"
TEMPLATE_NAME = "plantilla_01.md.j2"

MINIMO = {"duracion_s": 72, "estilo": "TUTORIAL", "idioma": "es-419"}


def _render(**extra) -> str:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR), encoding="utf-8"),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        autoescape=False,
    )
    return env.get_template(TEMPLATE_NAME).render(**{**MINIMO, **extra})


def _lista_o(durs) -> str:
    """(4, 6, 8) -> '4, 6 or 8'."""
    durs = sorted(durs)
    return ", ".join(str(d) for d in durs[:-1]) + f" or {durs[-1]}"


# ---------------------------------------------------------------------------
# Los 5 tests pedidos
# ---------------------------------------------------------------------------

def test_renderiza_con_datos_minimos():
    out = _render()
    assert out.strip()
    assert "{{" not in out and "{%" not in out  # sin Jinja sin resolver


def test_sin_personajes_produce_no_characters():
    out = _render(ids_personajes_en_escena=[])
    assert "No characters." in out
    assert "Characters already fixed" not in out


def test_tokens_obligatorios_presentes():
    out = _render()

    # valores de las variables
    assert "72-second" in out
    assert "TUTORIAL" in out
    assert "es-419" in out

    # claves del JSON de salida (EsqueletoGuion / BloqueGuion / personajes / utensilios)
    claves = [
        "duracion_objetivo_s", "estilo", "tesis_central", "hook_categoria", "hook_texto",
        "cta_tipo", "cta_texto", "personajes", "utensilios", "bloques",
        "id_personaje", "nombre_es", "nombre_en", "descripcion_es", "descripcion_en",
        "id_utensilio", "posicion", "tipo", "duracion_s", "texto_es", "texto_en",
        "ids_personajes_en_escena", "ids_utensilios", "re_hook_texto",
    ]
    for clave in claves:
        assert f'"{clave}"' in out, f"falta la clave {clave!r} en el prompt"

    # tipos de bloque y valores de los Literal de schemas.py
    for token in ("hook", "escena", "re_hook", "cta", *get_args(HookCategoria), *get_args(CtaTipo)):
        assert token in out, f"falta el valor {token!r} en el prompt"

    # reglas numéricas: deben coincidir con config.py (guarda contra desincronización)
    n_min = (MINIMO["duracion_s"] - 15) // 30
    assert f"at least {n_min} `re_hook`" in out
    assert f"exactly {cfg.HOOK_BLOCK_DURATION_S} s" in out
    assert f"lasts {_lista_o(cfg.FLOW_DURATIONS)} s" in out
    assert f"at or before second {cfg.REHOOK_FIRST_MAX_S}" in out
    assert f"no more than {cfg.REHOOK_LAST_TO_END_MAX_S} s before the end" in out
    assert f"{cfg.REHOOK_MIN_GAP_S}-{cfg.REHOOK_MAX_GAP_S} s apart" in out
    assert _lista_o(cfg.REHOOK_BLOCK_DURATIONS) == _lista_o(cfg.FLOW_DURATIONS)


@pytest.mark.parametrize("vacio", [[], None])
def test_rag_vacio_no_rompe_el_render(vacio):
    out = _render(rag_guiones=vacio)
    assert out.strip()
    assert "REFERENCE VIRAL SCRIPTS" not in out


def test_tesis_none_no_aparece_en_la_salida():
    out = _render(tesis_sugerida=None)
    assert "None" not in out
    assert "SUGGESTED THESIS" not in out


# ---------------------------------------------------------------------------
# Extra: los opcionales presentes sí se renderizan
# ---------------------------------------------------------------------------

def test_opcionales_presentes_se_renderizan():
    out = _render(
        rag_guiones=[
            {"guion_completo": "  Primer guion de referencia.  "},
            {"guion_completo": "Segundo guion de referencia."},
        ],
        tesis_sugerida="La constancia vence al talento",
        ids_personajes_en_escena=["P1", "P2"],
    )
    assert "REFERENCE VIRAL SCRIPTS" in out
    assert "Reference 1" in out and "Reference 2" in out
    assert "Primer guion de referencia." in out
    assert "Segundo guion de referencia." in out
    assert "SUGGESTED THESIS" in out
    assert "La constancia vence al talento" in out
    assert "P1, P2" in out
    assert "No characters." not in out
