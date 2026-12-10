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
try:
    import ollama
except ImportError:
    ollama = None  # type: ignore[assignment]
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


# ---------------------------------------------------------------------------
# Comando: run  (pipeline completo)
# ---------------------------------------------------------------------------

@app.command()
def run(
    video: str = typer.Argument(..., help="Ruta al vídeo de entrada."),
    duracion: int = typer.Option(
        cfg.DURACION_OBJETIVO_DEFAULT_S,
        "--duracion", "-d",
        help=f"Duración objetivo del guion en segundos ({cfg.DURACION_MIN_S}-{cfg.DURACION_MAX_S}).",
    ),
    estilo: str = typer.Option("TUTORIAL", "--estilo", "-e", help="Estilo del guion."),
    plan: str = typer.Option("B1", "--plan", "-p", help="Plan de L1: A, B1 o B2."),
    idioma: str = typer.Option("es-419", "--idioma", "-i", help="Idioma principal del guion."),
    tesis: str = typer.Option("", "--tesis", "-t", help="Tesis o idea central sugerida para guiar el guion."),
    notify: bool = typer.Option(
        False, "--notify", help="Modo desatendido: sin UI, notificación al final."
    ),
    run_id: str = typer.Option(
        "", "--run-id", help="ID de corrida existente para reanudar."
    ),
) -> None:
    """
    Pipeline completo: preprocesa el vídeo, transcribe, segmenta, genera el guion
    con Ollama y guarda el kit completo en la BD.
    """
    import json as _json
    import uuid as _uuid

    video = Path(video)  # convertir de str a Path

    from db import get_conn, insert_proyecto, update_proyecto_estado, log_error
    from preprocessor import preprocess
    from transcriber import transcribe
    from scene_segmenter import segmentar
    from viral_rag import buscar
    from prompt_orchestrator import Orchestrator
    from supervisor import Supervisor, SupervisorError

    # --- Validaciones rápidas ---
    if not video.is_file():
        typer.echo(f"ERR_INPUT_INVALID: no existe el vídeo {video}", err=True)
        raise typer.Exit(2)
    if not (cfg.DURACION_MIN_S <= duracion <= cfg.DURACION_MAX_S):
        typer.echo(
            f"ERR_INPUT_INVALID: duración {duracion}s fuera de "
            f"[{cfg.DURACION_MIN_S}, {cfg.DURACION_MAX_S}]", err=True
        )
        raise typer.Exit(2)

    rid = run_id or _uuid.uuid4().hex[:12]
    typer.echo(f"▶ run_id={rid}  plan={plan}  dur={duracion}s  estilo={estilo}")

    # --- Supervisor ---
    sup = Supervisor(run_id=rid, plan=plan, checkpoint_dir=cfg.CHECKPOINT_DIR)
    sup._SKIP_JOB_OBJECT = False   # Job Object real en producción
    sup.start()

    # --- BD ---
    conn = get_conn()
    insert_proyecto(conn, rid, duracion, estilo, plan, idioma)

    exit_code = 0
    try:
        # Etapa 1: preproceso
        sup.check("preproceso")
        typer.echo("  [1/6] Preprocesando vídeo…")
        result = preprocess(video, plan=plan)
        typer.echo(f"       {len(result.frames)} frames · {result.duration_s:.1f}s · {result.codec}")

        # Etapa 2: transcripción
        sup.check("transcripcion")
        typer.echo("  [2/6] Transcribiendo…")
        segmentos = transcribe(result.video_path)
        typer.echo(f"       {len(segmentos)} segmentos")

        # Etapa 3: segmentación de bloques
        sup.check("segmentacion")
        typer.echo("  [3/6] Segmentando bloques…")
        bloques = segmentar(segmentos, duracion, plan=plan)
        typer.echo(f"       {len(bloques)} bloques")

        # Etapa 4: RAG
        sup.check("rag")
        typer.echo("  [4/6] Buscando referencias RAG…")
        try:
            refs_rag = buscar(conn, f"{estilo} {idioma}", estilo=estilo)
            contexto_rag = "\n\n".join(r["texto"] or "" for r in refs_rag[:cfg.RAG_TOP_K])
            guiones_rag = [r["texto"] for r in refs_rag if r.get("texto")]
        except SupervisorError:
            contexto_rag = ""
            guiones_rag = []
            typer.echo("       RAG omitido (Ollama no disponible para embeddings)")

        # Etapa 5: orquestación de prompts
        sup.check("L2")
        typer.echo("  [5/6] Generando guion con Ollama…")
        orch = Orchestrator(sup, run_id=rid, plan=plan)

        esqueleto = orch.etapa_l2(
            duracion_s=duracion,
            estilo=estilo,
            idioma=idioma,
            contexto_rag=contexto_rag,
            tesis_sugerida=tesis,
            rag_guiones=[{"guion_completo": g} for g in guiones_rag],
        )
        typer.echo(f"       L2 ✓ · tesis: {esqueleto.tesis_central[:60]}…")

        personajes, utensilios = orch.etapa_l3a(esqueleto, contexto_rag)
        typer.echo(f"       L3a ✓ · {len(personajes)} personajes · {len(utensilios)} utensilios")

        guion_completo = " ".join(
            b.texto_es or "" for b in esqueleto.bloques if b.texto_es
        )
        orch.etapa_l6(guion_completo, guiones_rag)
        typer.echo("       L6 ✓ anti-clonación ok")

        titulos = orch.etapa_l7a(guion_completo, esqueleto.tesis_central, idioma)
        typer.echo(f"       L7a ✓ · {titulos.titulo_1}")

        # Etapa 6: guardar en BD e historial
        sup.check("guardado")
        typer.echo("  [6/6] Guardando en BD…")
        from db import get_conn as _gc
        with conn:
            conn.execute(
                "INSERT INTO proyectos_historial "
                "(run_id, guion_completo_es, tesis_central, hook_texto, "
                "hook_categoria, cta_texto, cta_tipo) VALUES (?,?,?,?,?,?,?)",
                (rid, guion_completo, esqueleto.tesis_central,
                 esqueleto.hook_texto, esqueleto.hook_categoria,
                 esqueleto.cta_texto, esqueleto.cta_tipo),
            )
        update_proyecto_estado(conn, rid, "completado", sup.machine_time_s)
        sup.finish()

        typer.echo(f"\n✓ Kit generado · machine_time={sup.machine_time_s:.1f}s · run_id={rid}")
        if notify:
            typer.echo(f"[notify] Kit listo → run_id={rid}")

    except SupervisorError as exc:
        exit_code = 1
        log_error(conn, rid, exc.code, sup.cp.etapa, exc.detail)
        update_proyecto_estado(conn, rid, "error", sup.machine_time_s)
        typer.echo(f"\n✗ {exc.code}: {exc.detail}", err=True)

    except Exception as exc:
        exit_code = 1
        log_error(conn, rid, "ERR_EJECUCION", sup.cp.etapa, str(exc))
        update_proyecto_estado(conn, rid, "error", sup.machine_time_s)
        typer.echo(f"\n✗ Error inesperado: {exc}", err=True)

    finally:
        conn.close()

    if exit_code:
        raise typer.Exit(exit_code)


# ---------------------------------------------------------------------------
# Comando: ingest  (delega a ingest_bd.ingest)
# ---------------------------------------------------------------------------

from ingest_bd import ingest as _ingest_cmd  # noqa: E402

app.command("ingest")(_ingest_cmd)


if __name__ == "__main__":
    app()
