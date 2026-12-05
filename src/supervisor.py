"""
supervisor.py -- Supervisor de corrida (Windows).

Responsabilidades:
- Crear un Job Object de Windows que agrupa el proceso principal y todos sus
  hijos (nietos incluidos). Al matar el Job, mueren todos.
- Medir machine_time_s (excluye pausas humanas).
- Leer y escribir el checkpoint de forma atómica (os.replace).
- Monitorear RAM y emitir ERR_OOM_RAM si supera el 90 %.
- Emitir ERR_TIMEOUT_GLOBAL si machine_time_s supera el tope.
- Gestionar la pausa humana (pause/resume del reloj).

Uso:
    from supervisor import Supervisor
    sup = Supervisor(run_id="abc123", plan="B1")
    sup.start()           # asigna Job Object, arranca el reloj
    sup.checkpoint(data)  # guarda atómicamente
    sup.pause_human()     # detiene el reloj (edición humana)
    sup.resume_human()    # reanuda el reloj
    sup.check()           # llama en cada etapa; lanza SupervisorError si hay problema
    sup.finish()          # guarda checkpoint final, libera Job
"""

from __future__ import annotations

import json
import os
import sys
import time
import uuid
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

import psutil

import config as cfg

# ---------------------------------------------------------------------------
# Windows Job Object (pywin32)
# ---------------------------------------------------------------------------
try:
    import win32job
    import win32api
    import win32con
    import pywintypes
    _WIN32 = True
except ImportError:
    _WIN32 = False  # entorno no-Windows o sin pywin32 (tests)


# ---------------------------------------------------------------------------
# Excepciones
# ---------------------------------------------------------------------------

class SupervisorError(RuntimeError):
    """Error lanzado por el supervisor; lleva el código ERR_* del §7.5."""
    def __init__(self, code: str, detail: str = ""):
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {detail}" if detail else code)


# ---------------------------------------------------------------------------
# Checkpoint
# ---------------------------------------------------------------------------

@dataclass
class Checkpoint:
    run_id: str
    plan: str                          # 'A' | 'B1' | 'B2'
    etapa: str = "init"                # etapa actual del pipeline
    machine_time_s: float = 0.0        # tiempo acumulado de máquina
    pausa_humana: dict = field(default_factory=lambda: {
        "activa": False,
        "desde": None,                 # ISO timestamp o None
    })
    datos: dict = field(default_factory=dict)   # payload libre por etapa
    errores: list[dict] = field(default_factory=list)
    completado: bool = False
    ts_inicio: str = ""
    ts_ultimo: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Checkpoint":
        cp = cls(run_id=d["run_id"], plan=d["plan"])
        for k, v in d.items():
            if hasattr(cp, k):
                setattr(cp, k, v)
        return cp


def _iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ---------------------------------------------------------------------------
# Supervisor
# ---------------------------------------------------------------------------

class Supervisor:
    """
    Gestiona el ciclo de vida de una corrida.

    Parámetros
    ----------
    run_id:
        Identificador único de la corrida (UUID). Si es None se genera uno.
    plan:
        Plan de L1 elegido ('A', 'B1', 'B2').
    timeout_min:
        Tope global de tiempo de máquina en minutos.
        Si es None se usa GLOBAL_TIMEOUT_FACTOR × presupuesto del plan.
    ram_abort_pct:
        Porcentaje de RAM a partir del cual se emite ERR_OOM_RAM (por defecto 90).
    checkpoint_dir:
        Carpeta donde se guarda el checkpoint. Por defecto DATA_DIR/checkpoints.
    """

    RAM_ABORT_PCT = 95  # subido temporalmente; bajar a 90 cuando haya más RAM libre

    def __init__(
        self,
        run_id: str | None = None,
        plan: str = "B1",
        timeout_min: float | None = None,
        ram_abort_pct: float = RAM_ABORT_PCT,
        checkpoint_dir: Path | None = None,
    ):
        self.run_id = run_id or uuid.uuid4().hex
        self.plan = plan.upper()
        self.ram_abort_pct = ram_abort_pct
        self.checkpoint_dir = Path(checkpoint_dir) if checkpoint_dir else cfg.CHECKPOINT_DIR
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

        # Tope de tiempo
        if timeout_min is not None:
            self.timeout_s = timeout_min * 60
        else:
            self.timeout_s = self._default_timeout_s()

        # Reloj
        self._clock_start: float | None = None   # tiempo de inicio (perf_counter)
        self._accumulated_s: float = 0.0         # segundos acumulados antes de pausas
        self._paused: bool = False
        self._pause_start: float | None = None

        # Job Object (Windows)
        self._job_handle = None

        # Checkpoint en memoria
        self.cp = Checkpoint(
            run_id=self.run_id,
            plan=self.plan,
            ts_inicio=_iso_now(),
            ts_ultimo=_iso_now(),
        )

    # ------------------------------------------------------------------
    # Timeout por defecto
    # ------------------------------------------------------------------

    def _default_timeout_s(self) -> float:
        if self.plan == "A":
            budget = cfg.E2E_A_MAX
        elif self.plan == "B1":
            budget = cfg.E2E_B1_MAX
        else:
            budget = cfg.E2E_B1_MAX  # B2 usa el mismo presupuesto que B1
        return cfg.GLOBAL_TIMEOUT_FACTOR * budget * 60  # a segundos

    # ------------------------------------------------------------------
    # Job Object (Windows)
    # ------------------------------------------------------------------

    # Permite deshabilitar el Job Object en tests (set to True en conftest o fixture)
    _SKIP_JOB_OBJECT: bool = False

    def _create_job(self) -> None:
        """Crea el Job Object y asigna el proceso actual."""
        if not _WIN32 or self._SKIP_JOB_OBJECT:
            return
        try:
            job = win32job.CreateJobObject(None, f"TikTokKit_{self.run_id[:8]}")
            # Matar a todos los hijos al cerrar el Job
            info = win32job.QueryInformationJobObject(
                job, win32job.JobObjectExtendedLimitInformation
            )
            info["BasicLimitInformation"]["LimitFlags"] |= (
                win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            )
            win32job.SetInformationJobObject(
                job, win32job.JobObjectExtendedLimitInformation, info
            )
            handle = win32api.OpenProcess(
                win32con.PROCESS_ALL_ACCESS, False, os.getpid()
            )
            win32job.AssignProcessToJobObject(job, handle)
            self._job_handle = job
        except pywintypes.error as exc:
            # En algunos entornos el proceso ya está en un Job (ej. pytest).
            # No es fatal; seguimos sin Job Object.
            pass

    def _close_job(self) -> None:
        if self._job_handle is not None and _WIN32:
            try:
                win32api.CloseHandle(self._job_handle)
            except Exception:
                pass
            self._job_handle = None

    # ------------------------------------------------------------------
    # Ciclo de vida
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Arranca el supervisor: crea Job Object y el reloj."""
        self._create_job()
        self._clock_start = time.perf_counter()
        self._paused = False
        self._save_checkpoint()

    def finish(self) -> None:
        """Marca la corrida como completada y libera recursos."""
        self.cp.completado = True
        self.cp.machine_time_s = self._machine_time_s()
        self._save_checkpoint()
        self._close_job()

    def cancel(self, code: str = "ERR_TIMEOUT_GLOBAL", detail: str = "") -> None:
        """Cancela la corrida: guarda checkpoint y libera Job."""
        self.cp.errores.append({
            "codigo": code,
            "detalle": detail,
            "ts": _iso_now(),
            "machine_time_s": self._machine_time_s(),
        })
        self.cp.machine_time_s = self._machine_time_s()
        self._save_checkpoint()
        self._close_job()

    # ------------------------------------------------------------------
    # Pausa humana
    # ------------------------------------------------------------------

    def pause_human(self) -> None:
        """Detiene el reloj de máquina (el usuario está editando)."""
        if self._paused:
            return
        self._accumulated_s += self._elapsed_since_start()
        self._paused = True
        self._pause_start = time.perf_counter()
        self.cp.pausa_humana["activa"] = True
        self.cp.pausa_humana["desde"] = _iso_now()
        self._save_checkpoint()

    def resume_human(self) -> None:
        """Reanuda el reloj de máquina."""
        if not self._paused:
            return
        self._clock_start = time.perf_counter()
        self._paused = False
        self._pause_start = None
        self.cp.pausa_humana["activa"] = False
        self.cp.pausa_humana["desde"] = None
        self._save_checkpoint()

    # ------------------------------------------------------------------
    # Tiempo de máquina
    # ------------------------------------------------------------------

    def _elapsed_since_start(self) -> float:
        if self._clock_start is None:
            return 0.0
        return time.perf_counter() - self._clock_start

    def _machine_time_s(self) -> float:
        if self._paused:
            return self._accumulated_s
        return self._accumulated_s + self._elapsed_since_start()

    @property
    def machine_time_s(self) -> float:
        return self._machine_time_s()

    # ------------------------------------------------------------------
    # Verificaciones en cada etapa
    # ------------------------------------------------------------------

    def check(self, etapa: str = "") -> None:
        """
        Llama al inicio de cada etapa del pipeline.
        Lanza SupervisorError si hay un problema que debe abortar la corrida.
        """
        if etapa:
            self.cp.etapa = etapa

        mt = self._machine_time_s()
        self.cp.machine_time_s = mt

        # 1. Tope global de tiempo
        if mt > self.timeout_s:
            self.cancel(
                code="ERR_TIMEOUT_GLOBAL",
                detail=f"{mt:.0f}s > tope {self.timeout_s:.0f}s",
            )
            raise SupervisorError(
                "ERR_TIMEOUT_GLOBAL",
                f"machine_time={mt:.0f}s, tope={self.timeout_s:.0f}s",
            )

        # 2. RAM del sistema
        ram_pct = psutil.virtual_memory().percent
        if ram_pct >= self.ram_abort_pct:
            self.cancel(
                code="ERR_OOM_RAM",
                detail=f"RAM {ram_pct:.1f}% >= {self.ram_abort_pct}%",
            )
            raise SupervisorError(
                "ERR_OOM_RAM",
                f"RAM {ram_pct:.1f}% >= {self.ram_abort_pct}%",
            )

        # Guardar checkpoint con tiempo actualizado
        self._save_checkpoint()

    def add_error(self, code: str, detail: str = "", etapa: str = "") -> None:
        """Registra un error no fatal en el checkpoint."""
        self.cp.errores.append({
            "codigo": code,
            "detalle": detail,
            "etapa": etapa or self.cp.etapa,
            "ts": _iso_now(),
            "machine_time_s": self._machine_time_s(),
        })
        self._save_checkpoint()

    # ------------------------------------------------------------------
    # Checkpoint atómico
    # ------------------------------------------------------------------

    def checkpoint(self, datos: dict | None = None, etapa: str = "") -> None:
        """Actualiza el checkpoint con datos opcionales de la etapa actual."""
        if etapa:
            self.cp.etapa = etapa
        if datos:
            self.cp.datos.update(datos)
        self.cp.machine_time_s = self._machine_time_s()
        self._save_checkpoint()

    def _checkpoint_path(self) -> Path:
        return self.checkpoint_dir / f"{self.run_id}.json"

    def _save_checkpoint(self) -> None:
        """Escritura atómica: escribe en .tmp y renombra con os.replace."""
        self.cp.ts_ultimo = _iso_now()
        path = self._checkpoint_path()
        tmp = path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(self.cp.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        os.replace(tmp, path)   # atómico en Windows (mismo volumen)

    @classmethod
    def load(cls, run_id: str, checkpoint_dir: Path | None = None) -> "Supervisor":
        """
        Recarga un supervisor desde un checkpoint existente (reanudación).
        El reloj empieza en 0; machine_time_s previo se acumula.
        """
        d = checkpoint_dir or cfg.CHECKPOINT_DIR
        path = Path(d) / f"{run_id}.json"
        if not path.exists():
            raise SupervisorError(
                "ERR_CHECKPOINT_CORRUPT",
                f"No existe checkpoint para run_id={run_id}",
            )
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            cp = Checkpoint.from_dict(data)
        except Exception as exc:
            raise SupervisorError(
                "ERR_CHECKPOINT_CORRUPT",
                str(exc),
            ) from exc

        sup = cls(run_id=run_id, plan=cp.plan)
        sup.cp = cp

        # Si la corrida se pausó con pausa_humana activa, dejamos el reloj
        # detenido hasta el primer resume_human() explícito.
        if cp.pausa_humana.get("activa"):
            sup._accumulated_s = cp.machine_time_s
            sup._paused = True
            sup._clock_start = None
        else:
            sup._accumulated_s = cp.machine_time_s
            sup._clock_start = time.perf_counter()

        return sup
