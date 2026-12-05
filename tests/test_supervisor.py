"""
test_supervisor.py -- Tests del supervisor (sin Job Object real).
Correr: pytest tests/test_supervisor.py -v
"""

from __future__ import annotations

import json
import time
from unittest.mock import patch

import pytest

from supervisor import Supervisor, SupervisorError, Checkpoint


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_sup(tmp_path, plan="B1", timeout_min=60) -> Supervisor:
    sup = Supervisor(
        run_id="test001",
        plan=plan,
        timeout_min=timeout_min,
        checkpoint_dir=tmp_path,
    )
    sup._SKIP_JOB_OBJECT = True  # no crear Job Object en tests
    return sup


# ---------------------------------------------------------------------------
# 1. Checkpoint atómico
# ---------------------------------------------------------------------------

def test_checkpoint_crea_archivo(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    sup.checkpoint({"etapa": "test"}, etapa="L2")
    assert (tmp_path / "test001.json").exists()


def test_checkpoint_contenido(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    sup.checkpoint({"clave": "valor"}, etapa="L3a")
    data = json.loads((tmp_path / "test001.json").read_text())
    assert data["etapa"] == "L3a"
    assert data["datos"]["clave"] == "valor"
    assert data["run_id"] == "test001"


def test_checkpoint_no_deja_tmp(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    sup.checkpoint({}, etapa="L2")
    tmp_files = list(tmp_path.glob("*.tmp"))
    assert tmp_files == [], f"Quedaron archivos .tmp: {tmp_files}"


# ---------------------------------------------------------------------------
# 2. Reloj de máquina
# ---------------------------------------------------------------------------

def test_machine_time_avanza(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    time.sleep(0.05)
    assert sup.machine_time_s >= 0.04


def test_pausa_detiene_reloj(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    time.sleep(0.03)
    sup.pause_human()
    t_pausa = sup.machine_time_s
    time.sleep(0.05)
    # El tiempo no debe haber avanzado durante la pausa
    assert sup.machine_time_s == pytest.approx(t_pausa, abs=0.005)


def test_resume_reanuda_reloj(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    sup.pause_human()
    t_antes = sup.machine_time_s
    time.sleep(0.05)
    sup.resume_human()
    time.sleep(0.03)
    assert sup.machine_time_s > t_antes + 0.02


def test_pausa_activa_en_checkpoint(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    sup.pause_human()
    data = json.loads((tmp_path / "test001.json").read_text())
    assert data["pausa_humana"]["activa"] is True
    assert data["pausa_humana"]["desde"] is not None


# ---------------------------------------------------------------------------
# 3. Tope de tiempo
# ---------------------------------------------------------------------------

def test_timeout_lanza_error(tmp_path):
    sup = make_sup(tmp_path, timeout_min=0.0)  # tope = 0 s
    sup.start()
    with pytest.raises(SupervisorError) as exc:
        sup.check(etapa="L2")
    assert exc.value.code == "ERR_TIMEOUT_GLOBAL"


def test_timeout_guarda_error_en_checkpoint(tmp_path):
    sup = make_sup(tmp_path, timeout_min=0.0)
    sup.start()
    with pytest.raises(SupervisorError):
        sup.check()
    data = json.loads((tmp_path / "test001.json").read_text())
    assert any(e["codigo"] == "ERR_TIMEOUT_GLOBAL" for e in data["errores"])


# ---------------------------------------------------------------------------
# 4. RAM
# ---------------------------------------------------------------------------

def test_oom_ram_lanza_error(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    # Simulamos RAM al 95 %
    with patch("supervisor.psutil.virtual_memory") as mock_mem:
        mock_mem.return_value.percent = 95.0
        with pytest.raises(SupervisorError) as exc:
            sup.check(etapa="L3a")
    assert exc.value.code == "ERR_OOM_RAM"


def test_oom_ram_guarda_en_checkpoint(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    with patch("supervisor.psutil.virtual_memory") as mock_mem:
        mock_mem.return_value.percent = 95.0
        with pytest.raises(SupervisorError):
            sup.check()
    data = json.loads((tmp_path / "test001.json").read_text())
    assert any(e["codigo"] == "ERR_OOM_RAM" for e in data["errores"])


# ---------------------------------------------------------------------------
# 5. finish / cancel
# ---------------------------------------------------------------------------

def test_finish_marca_completado(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    sup.finish()
    data = json.loads((tmp_path / "test001.json").read_text())
    assert data["completado"] is True


def test_cancel_no_completado(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    sup.cancel(code="ERR_MAX_RETRIES", detail="test")
    data = json.loads((tmp_path / "test001.json").read_text())
    assert data["completado"] is False
    assert any(e["codigo"] == "ERR_MAX_RETRIES" for e in data["errores"])


# ---------------------------------------------------------------------------
# 6. Recarga desde checkpoint
# ---------------------------------------------------------------------------

def test_load_reanuda_tiempo_acumulado(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    time.sleep(0.05)
    sup.checkpoint(etapa="L2")
    t_guardado = sup.machine_time_s
    sup._close_job()

    sup2 = Supervisor.load("test001", checkpoint_dir=tmp_path)
    # El tiempo acumulado debe reflejar lo guardado
    assert sup2.machine_time_s >= t_guardado - 0.01


def test_load_checkpoint_corrupto_lanza_error(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("no es json")
    with pytest.raises(SupervisorError) as exc:
        Supervisor.load("bad", checkpoint_dir=tmp_path)
    assert exc.value.code == "ERR_CHECKPOINT_CORRUPT"


def test_load_checkpoint_inexistente_lanza_error(tmp_path):
    with pytest.raises(SupervisorError) as exc:
        Supervisor.load("noexiste", checkpoint_dir=tmp_path)
    assert exc.value.code == "ERR_CHECKPOINT_CORRUPT"


# ---------------------------------------------------------------------------
# 7. add_error no aborta
# ---------------------------------------------------------------------------

def test_add_error_no_lanza(tmp_path):
    sup = make_sup(tmp_path)
    sup.start()
    sup.add_error("ERR_JSON_SCHEMA", "test", etapa="L3a")  # no debe lanzar
    data = json.loads((tmp_path / "test001.json").read_text())
    assert len(data["errores"]) == 1


# ---------------------------------------------------------------------------
# 8. Plan A / B1 dan timeouts distintos
# ---------------------------------------------------------------------------

def test_timeout_plan_a_mayor_que_b1(tmp_path):
    sup_a  = Supervisor(run_id="a", plan="A",  checkpoint_dir=tmp_path)
    sup_b1 = Supervisor(run_id="b", plan="B1", checkpoint_dir=tmp_path)
    sup_a._SKIP_JOB_OBJECT = True
    sup_b1._SKIP_JOB_OBJECT = True
    assert sup_a.timeout_s > sup_b1.timeout_s
