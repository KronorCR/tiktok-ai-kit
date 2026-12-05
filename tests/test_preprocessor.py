"""
test_preprocessor.py -- Tests de preprocessor.py. NO requieren ffmpeg/ffprobe.
subprocess.run se mockea en `preprocessor.subprocess.run`.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

import config as cfg
import preprocessor as pp
from supervisor import SupervisorError


def probe_json(codec: str = "h264", duration: float = 30.0, w: int = 1920, h: int = 1080) -> str:
    return json.dumps({
        "streams": [{"codec_name": codec, "width": w, "height": h}],
        "format": {"duration": str(duration)},
    })


def completed(stdout: str = "", returncode: int = 0, stderr: str = "") -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=[], returncode=returncode, stdout=stdout, stderr=stderr)


@pytest.fixture
def video(tmp_path) -> Path:
    p = tmp_path / "in.mp4"
    p.write_bytes(b"fake")
    return p


# 1 ---------------------------------------------------------------------------
def test_codec_rechazado(video):
    with patch("preprocessor.subprocess.run", return_value=completed(probe_json(codec="prores"))):
        with pytest.raises(SupervisorError) as exc:
            pp.validate_input(video)
    assert exc.value.code == "ERR_INPUT_INVALID"
    assert "prores" in exc.value.detail


# 2 ---------------------------------------------------------------------------
def test_duracion_excedida(video):
    dur = cfg.MAX_VIDEO_DURATION_S + 1
    with patch("preprocessor.subprocess.run", return_value=completed(probe_json(duration=dur))):
        with pytest.raises(SupervisorError) as exc:
            pp.validate_input(video)
    assert exc.value.code == "ERR_INPUT_INVALID"


# 3 ---------------------------------------------------------------------------
def test_numero_frames_plan_a():
    assert pp.frames_for_plan("A") == cfg.FRAMES_PER_PLAN_A
    assert pp.frames_for_plan("a") == cfg.FRAMES_PER_PLAN_A


# 4 ---------------------------------------------------------------------------
def test_numero_frames_plan_b1():
    assert pp.frames_for_plan("B1") == cfg.FRAMES_PER_PLAN_B1


# 5 ---------------------------------------------------------------------------
def test_ffprobe_recibe_ruta_correcta(video):
    with patch("preprocessor.subprocess.run", return_value=completed(probe_json())) as m:
        info = pp.validate_input(video)

    cmd = m.call_args.args[0]
    assert cmd[0] == pp.FFPROBE_BIN
    assert cmd[-1] == str(video)
    assert info["codec"] == "h264"
    assert info["duration_s"] == 30.0


# Extras -------------------------------------------------------------------------
def test_codec_permitido_pasa(video):
    for codec in cfg.CODEC_ALLOWLIST:
        with patch("preprocessor.subprocess.run", return_value=completed(probe_json(codec=codec))):
            assert pp.validate_input(video)["codec"] == codec


def test_archivo_inexistente(tmp_path):
    with pytest.raises(SupervisorError) as exc:
        pp.probe_video(tmp_path / "no_existe.mp4")
    assert exc.value.code == "ERR_INPUT_INVALID"


def test_ffprobe_falla_da_err_input_invalid(video):
    with patch("preprocessor.subprocess.run", return_value=completed("", returncode=1, stderr="moov atom not found")):
        with pytest.raises(SupervisorError) as exc:
            pp.probe_video(video)
    assert exc.value.code == "ERR_INPUT_INVALID"


def test_frame_size_es_9_16_y_respeta_max_pixels():
    w, h = pp.frame_size()
    assert w * h <= cfg.MAX_PIXELS
    assert w % 2 == 0 and h % 2 == 0
    assert abs(w / h - 9 / 16) < 0.01


def test_timestamps_espaciados():
    ts = pp.frame_timestamps(60.0, 4)
    assert ts == [7.5, 22.5, 37.5, 52.5]
    assert pp.frame_timestamps(60.0, 0) == []


def test_plan_desconocido():
    with pytest.raises(ValueError):
        pp.frames_for_plan("Z")


def test_preprocess_extrae_n_frames(video, tmp_path):
    """Flujo completo con subprocess mockeado: ffprobe + 1 ffmpeg CFR + N frames."""

    def fake_run(cmd, **kwargs):
        if cmd[0] == pp.FFPROBE_BIN:
            return completed(probe_json(duration=60.0))
        Path(cmd[-1]).write_bytes(b"x")  # simula la salida de ffmpeg
        return completed()

    with patch("preprocessor.subprocess.run", side_effect=fake_run) as m:
        res = pp.preprocess(video, plan="B1", out_dir=tmp_path / "out")

    assert len(res.frames) == cfg.FRAMES_PER_PLAN_B1
    assert len(res.timestamps_s) == cfg.FRAMES_PER_PLAN_B1
    assert res.video_path.exists()
    assert m.call_count == 1 + 1 + cfg.FRAMES_PER_PLAN_B1  # ffprobe + CFR + frames
