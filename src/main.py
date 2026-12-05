"""
main.py -- CLI del proyecto (Typer).

Comandos:
    python src/main.py check_env
    python src/main.py benchmark_p0
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import httpx
import ollama
import typer

import config as cfg

# Consola de Windows: forzar UTF-8 para poder imprimir ✓ / ✗.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    except (AttributeError, ValueError):
        pass

app = typer.Typer(help="TikTok AI Kit -- CLI", add_completion=False, no_args_is_help=True)

# Requisitos del entorno. config.py aún no los define; se leen de ahí si
# existen y si no se usan estos valores por defecto.
MIN_PYTHON: tuple[int, int] = getattr(cfg, "MIN_PYTHON", (3, 12))
MIN_FREE_GB: float = getattr(cfg, "MIN_FREE_GB", 2)
BYTES_PER_GB = 1024 ** 3

REQUIRED_MODELS = (cfg.MODEL_MAIN, cfg.MODEL_EMBED, cfg.MODEL_VL)


# ---------------------------------------------------------------------------
# Comprobaciones individuales: cada una devuelve (ok, detalle)
# ---------------------------------------------------------------------------

def _check_python() -> tuple[bool, str]:
    v = sys.version_info
    ok = (v.major, v.minor) >= MIN_PYTHON
    return ok, f"Python {v.major}.{v.minor}.{v.micro} (requerido >= {MIN_PYTHON[0]}.{MIN_PYTHON[1]})"


def _check_ffmpeg() -> tuple[bool, str]:
    try:
        r = subprocess.run(
            ["ffmpeg", "-version"], capture_output=True, text=True, timeout=15
        )
    except FileNotFoundError:
        return False, "ffmpeg no encontrado en PATH"
    except subprocess.TimeoutExpired:
        return False, "ffmpeg -version excedió el tiempo de espera"
    if r.returncode != 0:
        return False, f"ffmpeg devolvió código {r.returncode}"
    primera = (r.stdout or "").splitlines()[0] if r.stdout else "ffmpeg OK"
    return True, primera


def _list_ollama_models() -> list[str]:
    """Nombres de modelos instalados. Lanza ConnectionError/httpx.* si Ollama no responde."""
    resp = ollama.list()
    models = resp["models"] if isinstance(resp, dict) else getattr(resp, "models", [])
    nombres: list[str] = []
    for m in models:
        if isinstance(m, dict):
            nombre = m.get("model") or m.get("name")
        else:
            nombre = getattr(m, "model", None) or getattr(m, "name", None)
        if nombre:
            nombres.append(nombre)
    return nombres


def _model_installed(required: str, installed: list[str]) -> bool:
    """'bge-m3' coincide con 'bge-m3:latest'; 'qwen3:4b' debe coincidir exacto."""
    if required in installed:
        return True
    if ":" not in required:
        return f"{required}:latest" in installed
    return False


def _check_ollama() -> tuple[bool, str, list[str]]:
    try:
        nombres = _list_ollama_models()
    except (ConnectionError, httpx.HTTPError, OSError) as exc:
        return False, f"Ollama no responde (ERR_OLLAMA_UNREACHABLE): {exc.__class__.__name__}", []
    return True, "Ollama responde en localhost:11434", nombres


def _check_disk() -> tuple[bool, str]:
    ruta = cfg.ROOT if cfg.ROOT.exists() else Path.cwd()
    libre_gb = shutil.disk_usage(ruta).free / BYTES_PER_GB
    ok = libre_gb >= MIN_FREE_GB
    return ok, f"{libre_gb:.1f} GB libres en {ruta} (requerido >= {MIN_FREE_GB} GB)"


def _check_onedrive() -> tuple[bool, str]:
    rutas = {
        str(cfg.ROOT.resolve()),
        str(Path(__file__).resolve()),
    }
    culpables = [r for r in rutas if "onedrive" in r.lower()]
    if culpables:
        return False, f"Ruta bajo OneDrive: {culpables[0]}"
    return True, f"Ruta fuera de OneDrive: {cfg.ROOT}"


# ---------------------------------------------------------------------------
# Comandos
# ---------------------------------------------------------------------------

def _print_item(ok: bool, texto: str) -> None:
    typer.echo(f"{'✓' if ok else '✗'} {texto}")


@app.command()
def check_env() -> None:
    """Verifica que el entorno cumple los requisitos del proyecto."""
    resultados: list[bool] = []

    def registrar(ok: bool, texto: str) -> None:
        _print_item(ok, texto)
        resultados.append(ok)

    registrar(*_check_python())
    registrar(*_check_ffmpeg())

    ollama_ok, ollama_msg, instalados = _check_ollama()
    registrar(ollama_ok, ollama_msg)

    for modelo in REQUIRED_MODELS:
        if ollama_ok:
            ok = _model_installed(modelo, instalados)
            registrar(ok, f"Modelo {modelo}" + ("" if ok else " NO descargado (ERR_MODEL_NOT_FOUND)"))
        else:
            registrar(False, f"Modelo {modelo} (no verificable: Ollama no responde)")

    registrar(*_check_disk())
    registrar(*_check_onedrive())

    if all(resultados):
        typer.echo("\nEntorno OK.")
        raise typer.Exit(code=0)
    typer.echo("\nEntorno con errores (ERR_ENV_INVALID).")
    raise typer.Exit(code=1)


@app.command()
def benchmark_p0() -> None:
    """Ejecuta el benchmark P0-A y muestra el resumen."""
    from benchmark_p0a import run_benchmark

    resultado = run_benchmark()
    r = resultado["resumen"]
    typer.echo("Resumen P0-A")
    typer.echo(f"  Modelo:                      {r.get('modelo', cfg.MODEL_MAIN)}")
    typer.echo(f"  tg media:                    {r['tg_media']:.2f} tok/s")
    typer.echo(f"    con format / sin format:   {r['tg_media_con_format']:.2f} / {r['tg_media_sin_format']:.2f}")
    typer.echo(f"  pp media:                    {r['pp_media']:.2f} tok/s")
    typer.echo(f"    con format / sin format:   {r['pp_media_con_format']:.2f} / {r['pp_media_sin_format']:.2f}")
    typer.echo(f"  RAM delta (proceso Python):  {r['ram_delta_mb']:.1f} MB")
    typer.echo(f"  RAM delta (Ollama):          {r['ram_ollama_delta_mb']:.1f} MB")
    typer.echo(f"\nGuardado en {cfg.DATA_DIR / 'p0a.json'}")


if __name__ == "__main__":
    app()
