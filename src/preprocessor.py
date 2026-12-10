"""
preprocessor.py -- Validación y preproceso de vídeo de entrada.

Pasos (todo vía subprocess.run):
  1. ffprobe: valida códec (CODEC_ALLOWLIST) y duración (MAX_VIDEO_DURATION_S).
  2. ffmpeg: VFR -> CFR (OUTPUT_FPS), recorte centrado a 9:16.
  3. ffmpeg: extrae N frames espaciados (N según plan) y los reduce a MAX_PIXELS.

Errores: SupervisorError con código ERR_* (§7.5). ERR_INPUT_INVALID si el
códec no está permitido, la duración excede el máximo o ffprobe/ffmpeg fallan
sobre el archivo.
"""

from __future__ import annotations

import json
import math
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import config as cfg
from supervisor import SupervisorError

# ---------------------------------------------------------------------------
# Parámetros propios (config.py aún no los define; se leen de ahí si existen)
# ---------------------------------------------------------------------------
FFMPEG_BIN: str = getattr(cfg, "FFMPEG_BIN", "ffmpeg")
FFPROBE_BIN: str = getattr(cfg, "FFPROBE_BIN", "ffprobe")
FFPROBE_TIMEOUT_S: int = getattr(cfg, "FFPROBE_TIMEOUT_S", 30)
FFMPEG_TIMEOUT_S: int = getattr(cfg, "FFMPEG_TIMEOUT_S", 600)
FRAME_TIMEOUT_S: int = getattr(cfg, "FRAME_TIMEOUT_S", 60)
VIDEO_CRF: int = getattr(cfg, "VIDEO_CRF", 20)
VIDEO_PRESET: str = getattr(cfg, "VIDEO_PRESET", "veryfast")
AUDIO_BITRATE: str = getattr(cfg, "AUDIO_BITRATE", "128k")
FRAME_JPEG_QSCALE: int = getattr(cfg, "FRAME_JPEG_QSCALE", 3)
PREPROCESSED_DIR: Path = getattr(cfg, "PREPROCESSED_DIR", cfg.DATA_DIR / "preprocessed")

PLANES_VALIDOS = ("A", "B1", "B2")


# ---------------------------------------------------------------------------
# Resultado
# ---------------------------------------------------------------------------

@dataclass
class PreprocessResult:
    video_path: Path
    frames: list[Path] = field(default_factory=list)
    timestamps_s: list[float] = field(default_factory=list)
    duration_s: float = 0.0
    codec: str = ""
    frame_size: tuple[int, int] = (0, 0)
    plan: str = ""


# ---------------------------------------------------------------------------
# Utilidades puras (testables sin ffmpeg)
# ---------------------------------------------------------------------------

def _normalize_plan(plan: str) -> str:
    p = plan.upper()
    if p not in PLANES_VALIDOS:
        raise ValueError(f"Plan desconocido: {plan!r} (válidos: {PLANES_VALIDOS})")
    return p


def frames_for_plan(plan: str) -> int:
    """Nº de frames a extraer: Plan A -> FRAMES_PER_PLAN_A; B1 -> FRAMES_PER_PLAN_B1.
    B2 (720p) usa el mismo nº que B1 (config.py no define uno propio)."""
    p = _normalize_plan(plan)
    if p == "A":
        return cfg.FRAMES_PER_PLAN_A
    return cfg.FRAMES_PER_PLAN_B1


def resolution_for_plan(plan: str) -> str:
    """'1080p' para A/B1, '720p' para B2 (ver config.OUTPUT_RESOLUTION)."""
    return "720p" if _normalize_plan(plan) == "B2" else cfg.OUTPUT_RESOLUTION


def _aspect() -> tuple[int, int]:
    aw, ah = (int(x) for x in cfg.ASPECT_RATIO.split(":"))
    return aw, ah


def frame_size(max_pixels: int | None = None) -> tuple[int, int]:
    """(ancho, alto) en 9:16, pares, con ancho*alto <= max_pixels."""
    limite = max_pixels if max_pixels is not None else cfg.MAX_PIXELS
    aw, ah = _aspect()
    w = int(math.sqrt(limite * aw / ah))
    w -= w % 2
    h = int(w * ah / aw)
    h -= h % 2
    while w * h > limite and w > 2:
        w -= 2
        h = int(w * ah / aw)
        h -= h % 2
    return w, h


def frame_timestamps(duration_s: float, n: int) -> list[float]:
    """n instantes equiespaciados, centrados en n tramos iguales de la duración."""
    if n <= 0 or duration_s <= 0:
        return []
    return [round(duration_s * (i + 0.5) / n, 3) for i in range(n)]


# ---------------------------------------------------------------------------
# subprocess
# ---------------------------------------------------------------------------

def _run(cmd: list[str], timeout: int, what: str) -> subprocess.CompletedProcess:
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise SupervisorError("ERR_ENV_INVALID", f"{cmd[0]} no encontrado en PATH") from exc
    except subprocess.TimeoutExpired as exc:
        raise SupervisorError("ERR_TIMEOUT_CALL", f"{what} excedió {timeout}s") from exc

    if r.returncode != 0:
        cola = (r.stderr or "").strip()[-400:]
        raise SupervisorError("ERR_INPUT_INVALID", f"{what} falló (código {r.returncode}): {cola}")
    return r


# ---------------------------------------------------------------------------
# ffprobe + validación
# ---------------------------------------------------------------------------

def probe_video(path: Path | str) -> dict[str, Any]:
    """Ejecuta ffprobe y devuelve el JSON parseado."""
    p = Path(path)
    if not p.is_file():
        raise SupervisorError("ERR_INPUT_INVALID", f"No existe el archivo: {p}")

    cmd = [
        FFPROBE_BIN, "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,width,height:format=duration",
        "-of", "json",
        str(p),
    ]
    r = _run(cmd, FFPROBE_TIMEOUT_S, "ffprobe")
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError as exc:
        raise SupervisorError("ERR_INPUT_INVALID", f"ffprobe devolvió JSON inválido: {exc}") from exc


def validate_probe(info: dict[str, Any]) -> dict[str, Any]:
    """Valida códec y duración. Devuelve {codec, duration_s, width, height}."""
    streams = info.get("streams") or []
    if not streams:
        raise SupervisorError("ERR_INPUT_INVALID", "El archivo no tiene stream de vídeo")
    stream = streams[0]

    codec = str(stream.get("codec_name", "")).lower()
    if codec not in cfg.CODEC_ALLOWLIST:
        raise SupervisorError(
            "ERR_INPUT_INVALID",
            f"Códec '{codec or 'desconocido'}' no permitido (permitidos: {', '.join(cfg.CODEC_ALLOWLIST)})",
        )

    try:
        duration = float((info.get("format") or {}).get("duration"))
    except (TypeError, ValueError) as exc:
        raise SupervisorError("ERR_INPUT_INVALID", "Duración no disponible en ffprobe") from exc
    if not math.isfinite(duration) or duration <= 0:
        raise SupervisorError("ERR_INPUT_INVALID", f"Duración inválida: {duration}")
    if duration > cfg.MAX_VIDEO_DURATION_S:
        raise SupervisorError(
            "ERR_INPUT_INVALID",
            f"Duración {duration:.1f}s excede el máximo de {cfg.MAX_VIDEO_DURATION_S}s",
        )

    return {
        "codec": codec,
        "duration_s": duration,
        "width": int(stream.get("width") or 0),
        "height": int(stream.get("height") or 0),
    }


def validate_input(path: Path | str) -> dict[str, Any]:
    """ffprobe + validación en un solo paso."""
    return validate_probe(probe_video(path))


# ---------------------------------------------------------------------------
# Construcción de comandos ffmpeg
# ---------------------------------------------------------------------------

def build_cfr_command(src: Path, dst: Path, plan: str) -> list[str]:
    """VFR -> CFR a OUTPUT_FPS, recorte centrado 9:16 y límite de ancho por plan."""
    aw, ah = _aspect()
    ancho_max = int(resolution_for_plan(plan).rstrip("p"))  # '1080p' -> 1080 (lado corto)
    vf = (
        f"fps={cfg.OUTPUT_FPS},"
        f"crop='trunc(min(iw,ih*{aw}/{ah})/2)*2':'trunc(min(ih,iw*{ah}/{aw})/2)*2',"
        f"scale=w='min(iw,{ancho_max})':h=-2"
    )
    return [
        FFMPEG_BIN, "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(src),
        "-map", "0:v:0", "-map", "0:a:0?",
        "-vf", vf,
        "-fps_mode", "cfr", "-r", str(cfg.OUTPUT_FPS),
        "-c:v", "libx264", "-preset", VIDEO_PRESET, "-crf", str(VIDEO_CRF),
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", AUDIO_BITRATE,
        "-movflags", "+faststart",
        str(dst),
    ]


def build_frame_command(video: Path, t_s: float, dst: Path, size: tuple[int, int]) -> list[str]:
    w, h = size
    return [
        FFMPEG_BIN, "-hide_banner", "-loglevel", "error", "-y",
        "-ss", f"{t_s:.3f}",
        "-i", str(video),
        "-frames:v", "1",
        "-vf", f"scale={w}:{h}",
        "-q:v", str(FRAME_JPEG_QSCALE),
        str(dst),
    ]


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

def convert_to_cfr(src: Path | str, dst: Path | str, plan: str = "B1") -> Path:
    src_p, dst_p = Path(src), Path(dst)
    dst_p.parent.mkdir(parents=True, exist_ok=True)
    _run(build_cfr_command(src_p, dst_p, plan), FFMPEG_TIMEOUT_S, "ffmpeg CFR/crop")
    if not dst_p.is_file():
        raise SupervisorError("ERR_INPUT_INVALID", "ffmpeg no generó el vídeo CFR")
    return dst_p


def extract_frames(
    video: Path | str,
    out_dir: Path | str,
    duration_s: float,
    n_frames: int,
) -> tuple[list[Path], list[float]]:
    video_p, out_p = Path(video), Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    size = frame_size()
    tiempos = frame_timestamps(duration_s, n_frames)

    frames: list[Path] = []
    for i, t in enumerate(tiempos, start=1):
        dst = out_p / f"frame_{i:04d}.jpg"
        _run(build_frame_command(video_p, t, dst, size), FRAME_TIMEOUT_S, f"ffmpeg frame {i}")
        if not dst.is_file():
            raise SupervisorError("ERR_INPUT_INVALID", f"No se generó el frame {i} (t={t}s)")
        frames.append(dst)

    # Subir frames a R2 si está en modo nube (best-effort, no bloquea)
    try:
        import storage as _st
        if _st.is_cloud_mode():
            root = out_p.resolve()
            # La key usa la ruta relativa a data/ p.ej. preprocessed/video/frames/frame_0001.jpg
            try:
                from constants import get_preprocessed_dir
                data_root = get_preprocessed_dir().parent
                for f in frames:
                    rel = f.resolve().relative_to(data_root.resolve())
                    key = str(rel).replace("\\", "/")
                    _st.write_file(key, f.read_bytes(), "image/jpeg")
            except Exception:
                pass
    except Exception:
        pass

    return frames, tiempos


def preprocess(
    video_path: Path | str,
    plan: str = "B1",
    out_dir: Path | str | None = None,
) -> PreprocessResult:
    """Valida, normaliza (CFR 30 fps, 9:16) y extrae frames. Devuelve PreprocessResult."""
    plan = _normalize_plan(plan)
    src = Path(video_path)

    # Si el video no existe en disco, intentar descargarlo desde R2
    if not src.is_file():
        try:
            import storage as _st
            if _st.is_cloud_mode():
                key = "input_videos/" + src.name
                descargado = _st.local_path(key)
                if descargado and descargado.is_file():
                    src = descargado
                else:
                    raise SupervisorError(
                        "ERR_INPUT_INVALID",
                        f"Video no encontrado en disco ni en R2: {src.name}",
                    )
            else:
                raise SupervisorError("ERR_INPUT_INVALID", f"Vídeo no encontrado: {src}")
        except SupervisorError:
            raise
        except Exception as _exc:
            raise SupervisorError("ERR_INPUT_INVALID", f"No se pudo obtener el video: {_exc}") from _exc

    meta = validate_input(src)

    work = Path(out_dir) if out_dir is not None else PREPROCESSED_DIR / src.stem
    work.mkdir(parents=True, exist_ok=True)

    cfr_path = convert_to_cfr(src, work / f"{src.stem}_cfr.mp4", plan)
    frames, tiempos = extract_frames(
        cfr_path, work / "frames", meta["duration_s"], frames_for_plan(plan)
    )

    return PreprocessResult(
        video_path=cfr_path,
        frames=frames,
        timestamps_s=tiempos,
        duration_s=meta["duration_s"],
        codec=meta["codec"],
        frame_size=frame_size(),
        plan=plan,
    )
