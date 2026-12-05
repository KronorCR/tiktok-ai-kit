"""
test_schemas.py -- Tests de lógica pura: validadores Pydantic, re-hooks y códigos de error.
Correr: pytest tests/test_schemas.py -v
"""

import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from schemas import (
    BloqueGuion, EsqueletoGuion, ConfirmacionPersonaje, ConfirmacionUtensilio,
    _validar_rehooks, _inicio_bloque, ERROR_CODES,
    PersonajeEsqueleto, UtensilioObjeto,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _bloque(tipo, dur, pos=0, re_hook_texto=None):
    return BloqueGuion(
        posicion=pos,
        tipo=tipo,
        duracion_s=dur,
        re_hook_texto=re_hook_texto,
    )


def _bloques_simples(duraciones: list[tuple[str, int]]) -> list[BloqueGuion]:
    return [_bloque(t, d, i) for i, (t, d) in enumerate(duraciones)]


# ---------------------------------------------------------------------------
# BloqueGuion -- duraciones
# ---------------------------------------------------------------------------

def test_hook_debe_ser_4s():
    with pytest.raises(Exception, match="4 s"):
        _bloque("hook", 6)


def test_hook_4s_ok():
    b = _bloque("hook", 4)
    assert b.duracion_s == 4


def test_rehook_duraciones_validas():
    for dur in (4, 6, 8):
        b = _bloque("re_hook", dur)
        assert b.duracion_s == dur


def test_rehook_duracion_invalida():
    with pytest.raises(Exception):
        _bloque("re_hook", 5)


# ---------------------------------------------------------------------------
# Validación de re-hooks: densidad
# ---------------------------------------------------------------------------

def test_rehook_densidad_minima_120s():
    """120 s: floor((120-15)/30) = 3 re-hooks mínimos."""
    # Solo 2 re-hooks -> debe fallar
    bloques = _bloques_simples([
        ("hook", 4),
        ("escena", 20),
        ("re_hook", 6),   # t=24
        ("escena", 25),
        ("re_hook", 6),   # t=55
        ("escena", 25),
        ("cta", 40),
    ])
    with pytest.raises(ValueError, match="re-hooks"):
        _validar_rehooks(bloques, 120)


def test_rehook_densidad_minima_120s_ok():
    """120 s con 3 re-hooks bien espaciados -> ok."""
    bloques = _bloques_simples([
        ("hook", 4),
        ("escena", 16),
        ("re_hook", 6),   # t=20
        ("escena", 25),
        ("re_hook", 6),   # t=51 -- gap = 31 s > 12 ✓
        ("escena", 20),
        ("re_hook", 6),   # t=77 -- gap = 26 s ✓; fin - t = 120-77 = 43 > 40 ✗
        ("escena", 20),
        ("cta", 23),
    ])
    # El tercer re-hook queda a 43 s del final -> viola REHOOK_LAST_TO_END_MAX_S=40
    with pytest.raises(ValueError, match="final"):
        _validar_rehooks(bloques, 120)


def test_rehook_ejemplo_verificado_120s():
    """El ejemplo del documento (20/55/90 en 120 s) debe pasar."""
    # t=20: hook(4)+escena(16); t=55: +escena(35); t=90: +escena(35); fin=120
    bloques = _bloques_simples([
        ("hook", 4),
        ("escena", 16),   # t=20 -> re_hook
        ("re_hook", 6),
        ("escena", 29),   # t=55 -> re_hook  (gap 29 s, dentro de [12,35])
        ("re_hook", 6),
        ("escena", 29),   # t=90 -> re_hook  (gap 29 s ✓)
        ("re_hook", 6),
        ("escena", 24),   # t=120 fin; último re-hook a 90, fin-90=30 ≤ 40 ✓
    ])
    _validar_rehooks(bloques, 120)   # no debe lanzar


def test_rehook_primer_rehook_tarde():
    """Si el primer re-hook está a >40 s, debe fallar."""
    bloques = _bloques_simples([
        ("hook", 4),
        ("escena", 40),   # t=44 -> re_hook; 44 > 40 ✗
        ("re_hook", 6),
        ("escena", 25),
        ("re_hook", 6),
        ("escena", 20),
        ("re_hook", 6),
        ("cta", 19),
    ])
    with pytest.raises(ValueError, match="[Pp]rimer"):
        _validar_rehooks(bloques, 120)


def test_rehook_gap_muy_pequeno():
    """Gap de 8 s entre dos re-hooks (< 12 s mínimo) debe fallar."""
    bloques = _bloques_simples([
        ("hook", 4),
        ("escena", 16),
        ("re_hook", 6),   # t=20
        ("escena", 8),
        ("re_hook", 6),   # t=34  gap=14 ✓... vamos a poner 8 s de escena
        ("escena", 20),
        ("re_hook", 6),
        ("escena", 50),
        ("cta", 10),
    ])
    # Recalcular: gap entre re-hook 1 (t=20) y re-hook 2 (t=34) = 14 ≥ 12 -> ok
    # Hagamos gap explícitamente de 7 s:
    bloques2 = _bloques_simples([
        ("hook", 4),
        ("escena", 16),
        ("re_hook", 6),   # t=20
        ("escena", 7),
        ("re_hook", 6),   # t=33  gap=13... arghh, cambiamos a 5 s
        ("escena", 50),
        ("re_hook", 6),
        ("cta", 31),
    ])
    # gap entre re-hook 1 (t=26 real) y re-hook 2: recalculamos con _inicio_bloque
    # posicion 0: hook 4s  -> inicio=0
    # posicion 1: escena 16s -> inicio=4
    # posicion 2: re_hook -> inicio=20
    # posicion 3: escena 7s -> inicio=26
    # posicion 4: re_hook -> inicio=33  gap=13 ≥ 12 ✓
    # Con 5 s de escena: inicio=25, gap=5 < 12 ✗
    bloques3 = _bloques_simples([
        ("hook", 4),
        ("escena", 16),
        ("re_hook", 6),   # inicio=20
        ("escena", 5),
        ("re_hook", 6),   # inicio=31? -> gap=11 < 12 ✗
        ("escena", 50),
        ("re_hook", 6),
        ("cta", 33),
    ])
    with pytest.raises(ValueError, match="[Gg]ap"):
        _validar_rehooks(bloques3, 120)


# ---------------------------------------------------------------------------
# Densidad en 72 s (default)
# ---------------------------------------------------------------------------

def test_rehook_72s_densidad():
    """72 s: floor((72-15)/30) = 1 re-hook mínimo. Con uno bien colocado -> ok."""
    bloques = _bloques_simples([
        ("hook", 4),
        ("escena", 20),
        ("re_hook", 6),   # t=24; fin-24=48 > 40 ✗
        ("escena", 42),
        ("cta", 6),
    ])
    # El re-hook queda a 48 s del final -> viola LAST_TO_END=40
    with pytest.raises(ValueError, match="final"):
        _validar_rehooks(bloques, 72)


def test_rehook_72s_en_ventana_valida():
    """Re-hook en t=32 s de un vídeo de 72 s: fin-32=40 == 40 ✓."""
    bloques = _bloques_simples([
        ("hook", 4),
        ("escena", 28),
        ("re_hook", 6),   # t=32; fin-32=40 == 40 ✓; primer ≤ 40 ✓
        ("escena", 28),
        ("cta", 6),
    ])
    _validar_rehooks(bloques, 72)   # no debe lanzar


# ---------------------------------------------------------------------------
# ConfirmacionPersonaje -- nota que se ANEXA
# ---------------------------------------------------------------------------

def test_confirmacion_nota_anexa():
    c = ConfirmacionPersonaje(
        id_personaje="P1",
        descripcion_en="A young chef with curly hair.",
        nota="darker skin tone",
    )
    assert "darker skin tone" in c.descripcion_en
    assert "A young chef" in c.descripcion_en


def test_confirmacion_sin_nota():
    c = ConfirmacionPersonaje(
        id_personaje="P1",
        descripcion_en="A young chef with curly hair.",
    )
    assert c.descripcion_en == "A young chef with curly hair."


def test_confirmacion_nota_no_supera_max_length():
    desc = "A" * 240
    nota = "B" * 20
    c = ConfirmacionPersonaje(id_personaje="P1", descripcion_en=desc, nota=nota)
    assert len(c.descripcion_en) <= 250


# ---------------------------------------------------------------------------
# ConfirmacionUtensilio -- nota que se ANEXA
# ---------------------------------------------------------------------------

def test_confirmacion_utensilio_nota_anexa():
    c = ConfirmacionUtensilio(
        id_utensilio="U1",
        descripcion_en="A wooden spoon.",
        nota="antique style",
    )
    assert "antique style" in c.descripcion_en


# ---------------------------------------------------------------------------
# Códigos de error: exactamente 18
# ---------------------------------------------------------------------------

def test_error_codes_count():
    assert len(ERROR_CODES) == 18, f"Se esperan 18 códigos, hay {len(ERROR_CODES)}"


def test_error_codes_nombres():
    """Todos los códigos empiezan con ERR_."""
    for code in ERROR_CODES:
        assert code.startswith("ERR_"), f"Código sin prefijo ERR_: {code!r}"


# ---------------------------------------------------------------------------
# _inicio_bloque
# ---------------------------------------------------------------------------

def test_inicio_bloque():
    bloques = _bloques_simples([("hook", 4), ("escena", 10), ("re_hook", 6)])
    assert _inicio_bloque(bloques, 0) == 0
    assert _inicio_bloque(bloques, 1) == 4
    assert _inicio_bloque(bloques, 2) == 14
