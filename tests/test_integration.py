"""
test_integration.py -- Test de integración del pipeline completo.

Genera un vídeo sintético con FFmpeg, luego corre el pipeline completo
mockeando solo las llamadas a Ollama (chat y embeddings).
Verifica que:
  - Se crea el run_id en proyectos.
  - Se guarda el historial con tesis y hook.
  - El checkpoint existe y está marcado como completado.
  - Todos los módulos se integran sin errores de importación o contratos.

NO requiere Ollama corriendo.
"""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

import config as cfg
from db import get_conn
from supervisor import Supervisor, SupervisorError


# ---------------------------------------------------------------------------
# Vídeo sintético (FFmpeg)
# ---------------------------------------------------------------------------

def _crear_video(ruta: Path, duracion: int = 10) -> bool:
    """Crea un vídeo sintético con FFmpeg. Devuelve True si tiene éxito."""
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", f"testsrc=duration={duracion}:size=1080x1920:rate=30",
        "-f", "lavfi", "-i", f"sine=duration={duracion}:frequency=440",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "35",
        "-c:a", "aac", "-b:a", "64k",
        "-t", str(duracion),
        str(ruta),
    ]
    r = subprocess.run(cmd, capture_output=True, timeout=60)
    return r.returncode == 0 and ruta.is_file()


# ---------------------------------------------------------------------------
# Respuestas sintéticas de Ollama
# ---------------------------------------------------------------------------

def _esqueleto_json(run_id: str, dur: int = 60) -> str:
    return json.dumps({
        "run_id": run_id,
        "duracion_objetivo_s": dur,
        "estilo": "TUTORIAL",
        "tesis_central": "Aprende este truco de cocina en 60 segundos.",
        "hook_categoria": "pregunta_retorica",
        "hook_texto": "¿Sabías que puedes cocinar en 60 segundos?",
        "cta_tipo": "follow",
        "cta_texto": "Sígueme para más recetas rápidas.",
        "personajes": [{
            "id_personaje": "P1",
            "nombre_es": "Chef", "nombre_en": "Chef",
            "descripcion_es": "Chef profesional con delantal blanco y sonrisa.",
            "descripcion_en": "Professional chef wearing a white apron and smiling.",
        }],
        "utensilios": [],
        "bloques": [
            {"posicion": 0, "tipo": "hook",   "duracion_s": 4},
            {"posicion": 1, "tipo": "escena", "duracion_s": 16},
            {"posicion": 2, "tipo": "re_hook","duracion_s": 6},
            {"posicion": 3, "tipo": "escena", "duracion_s": 26},
            {"posicion": 4, "tipo": "cta",    "duracion_s": 8},
        ],
    })


def _l3a_json() -> str:
    return json.dumps({
        "personajes": [{
            "id_personaje": "P1",
            "nombre_es": "Chef", "nombre_en": "Chef",
            "descripcion_es": "Chef profesional con delantal blanco y sonrisa.",
            "descripcion_en": "Professional chef wearing a white apron and smiling.",
        }],
        "utensilios": [],
    })


def _titulos_json() -> str:
    return json.dumps({
        "titulo_1": "Cocina rapido con este truco",
        "titulo_2": "El truco del chef profesional",
        "titulo_3": "Aprende ya este secreto culinario",
        "descripcion_portada": "Chef cocinando velozmente en cocina moderna.",
        "hashtags": ["cocina", "trucos", "chef", "rapido"],
    })


def _mock_chat(model=None, messages=None, **kwargs):
    """Mock de ollama.chat que devuelve la respuesta correcta según el contexto."""
    content = messages[-1].get("content", "") if messages else ""
    system = next((m.get("content", "") for m in (messages or []) if m.get("role") == "system"), "")

    resp = MagicMock()
    resp.done_reason = "stop"
    resp.prompt_eval_count = 100
    resp.eval_count = 50
    resp.eval_duration = 5_000_000_000
    resp.prompt_eval_duration = 1_000_000_000
    resp.load_duration = 100_000_000

    # Detectar etapa por las instrucciones del sistema
    if "títulos" in system.lower() or "titulo" in system.lower() or "title" in system.lower():
        resp.message.content = _titulos_json()
    elif "personaje" in system.lower() or "character" in system.lower() or "director" in system.lower():
        resp.message.content = _l3a_json()
    elif "confirma" in system.lower():
        resp.message.content = json.dumps({"descripcion_en": "Chef con delantal.", "nota": None})
    else:
        # L2 por defecto — necesitamos el run_id; lo extraemos del contexto
        # o usamos un placeholder genérico
        resp.message.content = _esqueleto_json("test_run", dur=60)

    return resp


def _mock_embeddings(model=None, prompt=None, **kwargs):
    """Mock de ollama.embeddings."""
    return {"embedding": [0.1, 0.2, 0.3, 0.4, 0.5]}


# ---------------------------------------------------------------------------
# Test de integración principal
# ---------------------------------------------------------------------------

@pytest.mark.skipif(
    subprocess.run(
        ["ffmpeg", "-version"], capture_output=True
    ).returncode != 0,
    reason="FFmpeg no disponible en PATH",
)
def test_pipeline_completo(tmp_path):
    """
    Pipeline end-to-end con:
    - Vídeo sintético real (FFmpeg)
    - Ollama mockeado (sin red)
    - BD en memoria → tmp_path
    """
    video_path = tmp_path / "test_video.mp4"
    assert _crear_video(video_path, duracion=10), "FFmpeg no pudo crear el vídeo sintético"

    db_path = tmp_path / "test.db"
    checkpoint_dir = tmp_path / "checkpoints"
    checkpoint_dir.mkdir()

    rid = uuid.uuid4().hex[:12]

    # Sobrescribimos config temporalmente para usar rutas de test
    orig_db      = cfg.DB_PATH
    orig_cp      = cfg.CHECKPOINT_DIR
    orig_pp      = cfg.DATA_DIR
    cfg.DB_PATH         = db_path
    cfg.CHECKPOINT_DIR  = checkpoint_dir
    cfg.DATA_DIR        = tmp_path / "data"
    cfg.DATA_DIR.mkdir()

    try:
        with patch("ollama.chat",       side_effect=_mock_chat), \
             patch("ollama.embeddings", side_effect=_mock_embeddings), \
             patch("faster_whisper.WhisperModel") as mock_whisper:

            # Mock del transcriber: devuelve 3 segmentos sintéticos
            mock_model = MagicMock()
            mock_model.transcribe.return_value = (
                [
                    MagicMock(start=0.0, end=3.5, text="Hoy te enseño este truco.",
                              words=[]),
                    MagicMock(start=3.5, end=7.0, text="Es muy fácil de hacer.",
                              words=[]),
                    MagicMock(start=7.0, end=10.0, text="Sígueme para más.",
                              words=[]),
                ],
                MagicMock(),
            )
            mock_whisper.return_value = mock_model

            conn = get_conn(db_path)

            from db import insert_proyecto, update_proyecto_estado, log_error
            from preprocessor import preprocess
            from transcriber import transcribe
            from scene_segmenter import segmentar
            from viral_rag import buscar
            from prompt_orchestrator import Orchestrator

            # Supervisor en modo test
            sup = Supervisor(
                run_id=rid, plan="B1",
                timeout_min=60,
                checkpoint_dir=checkpoint_dir,
            )
            sup._SKIP_JOB_OBJECT = True
            sup.start()

            insert_proyecto(conn, rid, 60, "TUTORIAL", "B1")

            # 1. Preproceso
            sup.check("preproceso")
            result = preprocess(video_path, plan="B1", out_dir=tmp_path / "out")
            assert len(result.frames) == cfg.FRAMES_PER_PLAN_B1
            assert result.duration_s > 0

            # 2. Transcripción
            sup.check("transcripcion")
            segs = transcribe(result.video_path)
            assert len(segs) == 3

            # 3. Segmentación
            sup.check("segmentacion")
            bloques = segmentar(segs, 60, plan="B1")
            assert bloques[0].tipo == "hook"
            assert bloques[-1].tipo == "cta"

            # 4. RAG (vacío en test, no llama a Ollama)
            sup.check("rag")
            contexto_rag = ""
            guiones_rag: list[str] = []

            # 5. Orquestación
            sup.check("L2")
            # El mock de chat necesita devolver el run_id correcto en L2
            with patch("ollama.chat", side_effect=lambda **kw: _mock_chat_l2(rid, **kw)):
                orch = Orchestrator(sup, run_id=rid, plan="B1")
                esqueleto = orch.etapa_l2(60, "TUTORIAL", "es-419", contexto_rag)

            assert esqueleto.duracion_objetivo_s == 60
            assert esqueleto.tesis_central

            with patch("ollama.chat", side_effect=_mock_chat):
                personajes, utensilios = orch.etapa_l3a(esqueleto, contexto_rag)
                guion_completo = " ".join(
                    b.texto_es or "" for b in esqueleto.bloques if b.texto_es
                )
                with patch("prompt_orchestrator.embed", return_value=[0.1]*5):
                    orch.etapa_l6(guion_completo, guiones_rag)
                titulos = orch.etapa_l7a(guion_completo, esqueleto.tesis_central)

            assert titulos.titulo_1

            # 6. Guardar
            sup.check("guardado")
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

            # --- Verificaciones ---

            # Checkpoint completado
            cp_path = checkpoint_dir / f"{rid}.json"
            assert cp_path.exists(), "No se creó el checkpoint"
            cp = json.loads(cp_path.read_text())
            assert cp["completado"] is True
            assert cp["machine_time_s"] > 0

            # Proyecto en BD
            fila = conn.execute(
                "SELECT estado, machine_time_s FROM proyectos WHERE run_id=?", (rid,)
            ).fetchone()
            assert fila is not None, "run_id no encontrado en proyectos"
            assert fila[0] == "completado"
            assert fila[1] > 0

            # Historial guardado
            hist = conn.execute(
                "SELECT tesis_central, hook_texto FROM proyectos_historial WHERE run_id=?",
                (rid,)
            ).fetchone()
            assert hist is not None, "No se guardó el historial"
            assert hist[0]  # tesis_central no vacío

            conn.close()

    finally:
        cfg.DB_PATH        = orig_db
        cfg.CHECKPOINT_DIR = orig_cp
        cfg.DATA_DIR       = orig_pp


def _mock_chat_l2(run_id: str, **kw):
    """Mock de ollama.chat para L2 con el run_id correcto."""
    resp = MagicMock()
    resp.done_reason = "stop"
    resp.prompt_eval_count = 100
    resp.eval_count = 50
    resp.eval_duration = 5_000_000_000
    resp.prompt_eval_duration = 1_000_000_000
    resp.load_duration = 100_000_000
    resp.message.content = _esqueleto_json(run_id, dur=60)
    return resp


# ---------------------------------------------------------------------------
# Tests unitarios de main.py run (sin vídeo real)
# ---------------------------------------------------------------------------

def test_run_video_inexistente(tmp_path):
    """main.py run con vídeo que no existe sale con código 2."""
    from typer.testing import CliRunner
    from main import app

    runner = CliRunner()
    result = runner.invoke(app, ["run", str(tmp_path / "noexiste.mp4")])
    assert result.exit_code == 2


def test_run_duracion_invalida(tmp_path):
    """main.py run con duración fuera de rango sale con código 2."""
    video = tmp_path / "v.mp4"
    video.write_bytes(b"fake")

    result = subprocess.run(
        [sys.executable, "src/main.py", "run", str(video), "--duracion", "200"],
        capture_output=True,
        cwd=str(Path(__file__).parent.parent),
    )
    assert result.returncode == 2
