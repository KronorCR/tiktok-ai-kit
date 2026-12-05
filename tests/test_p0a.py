"""
test_p0a.py -- Tests de benchmark_p0a.py. NO requieren Ollama corriendo.
conftest.py ya agrega src/ al sys.path.
"""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest

import benchmark_p0a as bp


def fake_response(
    eval_count: int = 50,
    eval_duration: int = 5_000_000_000,
    prompt_eval_count: int = 100,
    prompt_eval_duration: int = 1_000_000_000,
    load_duration: int = 200_000_000,
) -> dict:
    return {
        "eval_count": eval_count,
        "eval_duration": eval_duration,
        "prompt_eval_count": prompt_eval_count,
        "prompt_eval_duration": prompt_eval_duration,
        "load_duration": load_duration,
    }


# 1 ---------------------------------------------------------------------------
def test_parse_tg():
    resp = fake_response(eval_count=50, eval_duration=5_000_000_000)
    assert bp.calc_tg(resp) == 10.0


# 2 ---------------------------------------------------------------------------
def test_parse_pp():
    resp = fake_response(prompt_eval_count=100, prompt_eval_duration=1_000_000_000)
    assert bp.calc_pp(resp) == 100.0


# 3 ---------------------------------------------------------------------------
def test_resultado_guardado(tmp_path):
    out = tmp_path / "p0a.json"
    with patch("benchmark_p0a.ollama.chat", return_value=fake_response()):
        bp.run_benchmark(output_path=out)

    assert out.exists()
    data = json.loads(out.read_text(encoding="utf-8"))
    assert {"con_format", "sin_format", "resumen"} <= set(data)
    assert len(data["con_format"]) == bp.BENCH_REPS
    assert len(data["sin_format"]) == bp.BENCH_REPS
    for clave in ("tg_media", "pp_media", "ram_delta_mb"):
        assert clave in data["resumen"]
    assert data["resumen"]["tg_media"] == pytest.approx(10.0)
    assert data["resumen"]["pp_media"] == pytest.approx(100.0)
    # Campos crudos de Ollama presentes en cada llamada
    for campo in ("prompt_eval_count", "eval_count", "eval_duration",
                  "prompt_eval_duration", "load_duration"):
        assert campo in data["con_format"][0]


# 4 ---------------------------------------------------------------------------
def test_ollama_no_disponible(tmp_path, capsys):
    out = tmp_path / "p0a.json"
    with patch("benchmark_p0a.ollama.chat", side_effect=ConnectionError("down")):
        with pytest.raises(SystemExit) as exc:
            bp.run_benchmark(output_path=out)

    assert exc.value.code == 1
    assert "ERR_OLLAMA_UNREACHABLE" in capsys.readouterr().out
    assert not out.exists()


# Extras -------------------------------------------------------------------------
def test_format_solo_en_con_format(tmp_path):
    with patch("benchmark_p0a.ollama.chat", return_value=fake_response()) as m:
        bp.run_benchmark(output_path=tmp_path / "p0a.json")

    con = [c for c in m.call_args_list if c.kwargs.get("format") is not None]
    sin = [c for c in m.call_args_list if c.kwargs.get("format") is None]
    assert len(con) == bp.BENCH_REPS
    assert len(sin) == bp.BENCH_REPS + 1  # +1 warm-up sin format
    assert all(c.kwargs["options"]["num_predict"] == bp.BENCH_NUM_PREDICT for c in m.call_args_list)


def test_duracion_cero_no_divide_por_cero():
    assert bp.calc_tg(fake_response(eval_duration=0)) == 0.0
    assert bp.calc_pp(fake_response(prompt_eval_duration=0)) == 0.0
