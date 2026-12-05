"""
tests/test_segmenter.py -- Tests de scene_segmenter.segmentar.

conftest.py (raíz) ya agrega src/ al sys.path.
"""

import math

import pytest

import config as cfg
from scene_segmenter import segmentar
from schemas import BloqueGuion, _validar_rehooks
from supervisor import SupervisorError

TOL = 3


def _total(bloques) -> int:
    return sum(b.duracion_s for b in bloques)


def _segmentos_demo(n: int = 20, paso: float = 5.0) -> list[dict]:
    """Transcripción sintética: n segmentos de 4.5 s cada `paso` s."""
    return [
        {"start": i * paso, "end": i * paso + 4.5, "text": f"frase número {i}"}
        for i in range(n)
    ]


# ---------------------------------------------------------------------------
# Los 6 tests obligatorios
# ---------------------------------------------------------------------------

def test_segmentos_vacios():
    bloques = segmentar([], 60)
    assert len(bloques) >= 2
    assert bloques[0].tipo == "hook"
    assert bloques[-1].tipo == "cta"


def test_duracion_45s():
    bloques = segmentar([], 45)
    assert abs(_total(bloques) - 45) <= TOL


def test_duracion_120s_rehooks():
    bloques = segmentar([], 120)
    rehooks = [b for b in bloques if b.tipo == "re_hook"]
    assert len(rehooks) >= 3


@pytest.mark.parametrize("dur", [45, 60, 72, 90, 120])
def test_hook_siempre_4s(dur):
    for segs in ([], _segmentos_demo()):
        bloques = segmentar(segs, dur)
        assert bloques[0].tipo == "hook"
        assert bloques[0].duracion_s == 4
        assert bloques[0].duracion_s == cfg.HOOK_BLOCK_DURATION_S


@pytest.mark.parametrize("dur", [45, 60, 72, 90, 105, 120])
def test_validar_rehooks_pasa(dur):
    bloques = segmentar(_segmentos_demo(), dur)
    _validar_rehooks(bloques, dur)  # no debe lanzar


@pytest.mark.parametrize("dur", [200, 121, 44, 0, -5])
def test_duracion_fuera_de_rango(dur):
    with pytest.raises((SupervisorError, ValueError)):
        segmentar([], dur)


# ---------------------------------------------------------------------------
# Tests adicionales
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("con_segmentos", [False, True])
@pytest.mark.parametrize("dur", range(cfg.DURACION_MIN_S, cfg.DURACION_MAX_S + 1))
def test_barrido_todas_las_duraciones(dur, con_segmentos):
    segs = _segmentos_demo() if con_segmentos else []
    bloques = segmentar(segs, dur)

    assert all(isinstance(b, BloqueGuion) for b in bloques)
    assert bloques[0].tipo == "hook" and bloques[0].duracion_s == cfg.HOOK_BLOCK_DURATION_S
    assert bloques[-1].tipo == "cta" and bloques[-1].duracion_s == 4
    assert abs(_total(bloques) - dur) <= TOL
    assert [b.posicion for b in bloques] == list(range(len(bloques)))

    for b in bloques[1:-1]:
        assert b.tipo in ("escena", "re_hook")
        if b.tipo == "escena":
            assert b.duracion_s in cfg.FLOW_DURATIONS
        else:
            assert b.duracion_s in cfg.REHOOK_BLOCK_DURATIONS

    n_rehooks = sum(1 for b in bloques if b.tipo == "re_hook")
    assert n_rehooks >= math.floor((dur - 15) / 30)
    _validar_rehooks(bloques, dur)


def test_duracion_par_es_exacta():
    for dur in (46, 60, 72, 100, 120):
        assert _total(segmentar([], dur)) == dur


def test_texto_largo_se_recorta():
    segs = [{"start": 0.0, "end": 10.0, "text": "palabra " * 300}]
    bloques = segmentar(segs, 60)
    assert any(b.texto_es for b in bloques)
    for b in bloques:
        if b.texto_es is not None:
            assert len(b.texto_es) <= 500
        if b.re_hook_texto is not None:
            assert len(b.re_hook_texto) <= 200


def test_segmentos_invalidos_se_ignoran():
    segs = [
        None,
        "texto suelto",
        {"start": "x", "end": 1},
        {"start": 5, "end": 2, "text": "fin antes que inicio"},
        {"text": "sin tiempos"},
    ]
    bloques = segmentar(segs, 60)
    assert bloques[0].tipo == "hook"
    assert bloques[-1].tipo == "cta"


def test_plan_invalido():
    with pytest.raises(ValueError):
        segmentar([], 60, plan="Z")


@pytest.mark.parametrize("plan", ["A", "B1", "B2", "b1"])
def test_planes_validos(plan):
    assert len(segmentar([], 60, plan=plan)) >= 2
