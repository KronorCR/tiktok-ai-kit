"""
test_app_s12.py -- Tests de la UI Streamlit (src/app.py) y sus helpers (S12).
"""

from __future__ import annotations

import ast
import importlib
import json
import sqlite3
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
APP_PATH = SRC_DIR / "app.py"
SCHEMA_PATH = SRC_DIR / "db_schema.sql"


def test_import_app_sin_error() -> None:
    """app.py importa sin error y no importa módulos internos de src/ directamente."""
    mod = importlib.import_module("app")

    for attr in (
        "parsear_linea_pipeline",
        "leer_checkpoint",
        "obtener_resultado_bd",
        "obtener_historial_runs",
        "construir_comando_run",
        "construir_comando_ingest",
        "guardar_archivo_subido",
        "main",
    ):
        assert hasattr(mod, attr), f"Falta {attr} en app.py"

    # Verificar vía AST que app.py no importa ningún otro módulo de src/
    modulos_src = {p.stem for p in SRC_DIR.glob("*.py") if p.stem not in ("app", "__init__")}
    tree = ast.parse(APP_PATH.read_text(encoding="utf-8"))
    importados: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                importados.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            importados.add(node.module.split(".")[0])

    assert importados.isdisjoint(modulos_src), (
        f"app.py no debe importar módulos de src/ directamente: {importados & modulos_src}"
    )


def test_parsear_linea_pipeline_output_ejemplo() -> None:
    """La función que parsea líneas del pipeline procesa un output real completo."""
    app = importlib.import_module("app")
    parse = app.parsear_linea_pipeline

    salida_ejemplo = [
        "▶ run_id=614a470ebe5d  plan=B1  dur=72s  estilo=TUTORIAL",
        "  [1/6] Preprocesando vídeo…",
        "       30 frames · 94.7s · h264",
        "  [2/6] Transcribiendo…",
        "       46 segmentos",
        "  [3/6] Segmentando bloques…",
        "       13 bloques",
        "  [4/6] Buscando referencias RAG…",
        "  [5/6] Generando guion con Ollama…",
        "       L2 ✓ · tesis: Cómo crear un guion viral…",
        "       L3a ✓ · 3 personajes · 3 utensilios",
        "       L6 ✓ anti-clonación ok",
        "       L7a ✓ · ¿Sabías que el 90%…?",
        "  [6/6] Guardando en BD…",
        "✓ Kit generado · machine_time=173.9s · run_id=614a470ebe5d",
    ]

    progresos: list[float] = []
    pasos_vistos: list[int] = []
    subetapas: list[str] = []
    run_ids: list[str] = []
    completado = False

    for linea in salida_ejemplo:
        res = parse(linea)
        if res["run_id"]:
            run_ids.append(res["run_id"])
        if res["step"] is not None and not res["substage"] and not res["completed"]:
            pasos_vistos.append(res["step"])
        if res["substage"]:
            subetapas.append(res["substage"])
        if res["progress"] is not None:
            progresos.append(res["progress"])
        if res["completed"]:
            completado = True

    assert run_ids == ["614a470ebe5d", "614a470ebe5d"]
    assert pasos_vistos == [1, 2, 3, 4, 5, 6]
    assert subetapas == ["L2", "L3a", "L6", "L7a"]
    assert progresos == sorted(progresos)
    assert progresos[-1] == 1.0
    assert completado is True

    # Línea de error
    err = parse("✗ ERR_OOM_RAM: RAM 96.1% >= 95%")
    assert err["error"] is True
    assert err["completed"] is False


def test_leer_checkpoint_devuelve_personajes(tmp_path: Path) -> None:
    """leer_checkpoint extrae correctamente l3a_personajes y l7a_titulos del JSON."""
    app = importlib.import_module("app")

    run_id = "abc123def456"
    payload = {
        "run_id": run_id,
        "plan": "B1",
        "etapa": "guardado",
        "datos": {
            "l3a_personajes": [
                {
                    "id_personaje": "P1",
                    "nombre_es": None,
                    "nombre_en": "Chef Mateo",
                    "descripcion_es": None,
                    "descripcion_en": "Young chef with curly hair in a modern kitchen.",
                    "rasgos_vestuario_es": None,
                    "rasgos_vestuario_en": "White apron over black shirt",
                },
                {
                    "id_personaje": "P2",
                    "nombre_es": "Aprendiz",
                    "nombre_en": "Apprentice",
                    "descripcion_es": "Estudiante curioso tomando notas.",
                    "descripcion_en": "Curious student taking notes.",
                    "rasgos_vestuario_es": "Chaqueta azul",
                    "rasgos_vestuario_en": "Blue jacket",
                },
            ],
            "l7a_titulos": {
                "titulo_1": "Título viral 1",
                "titulo_2": "Título viral 2",
                "titulo_3": "Título viral 3",
                "descripcion_portada": "Portada atractiva del video.",
                "hashtags": ["#cocina", "#tutorial", "#viral"],
            },
        },
        "completado": True,
    }
    (tmp_path / f"{run_id}.json").write_text(
        json.dumps(payload, ensure_ascii=False), encoding="utf-8"
    )

    res = app.leer_checkpoint(run_id, checkpoints_dir=tmp_path)
    personajes = res["personajes"]

    assert len(personajes) == 2
    assert personajes[0]["id_personaje"] == "P1"
    assert personajes[0]["nombre"] == "Chef Mateo"
    assert "modern kitchen" in personajes[0]["descripcion"]
    assert personajes[0]["vestuario"] == "White apron over black shirt"

    assert personajes[1]["nombre"] == "Aprendiz"
    assert personajes[1]["descripcion"] == "Estudiante curioso tomando notas."
    assert personajes[1]["vestuario"] == "Chaqueta azul"

    assert res["titulos"]["titulo_1"] == "Título viral 1"
    assert res["titulos"]["hashtags"] == ["#cocina", "#tutorial", "#viral"]

    # Checkpoint inexistente devuelve estructura vacía segura
    vacio = app.leer_checkpoint("no_existe", checkpoints_dir=tmp_path)
    assert vacio["personajes"] == []
    assert vacio["titulos"] == {}


def test_comandos_y_consultas_sqlite(tmp_path: Path) -> None:
    """Verifica construcción de comandos CLI, guardado seguro y lectura de SQLite."""
    app = importlib.import_module("app")

    video = app.guardar_archivo_subido("mi_clip.mp4", b"video-bytes", tmp_path / "in")
    assert video == tmp_path / "in" / "mi_clip.mp4"
    assert video.read_bytes() == b"video-bytes"

    cmd_sin_tesis = app.construir_comando_run(video, 72, "TUTORIAL", "B1")
    assert "--tesis" not in cmd_sin_tesis
    assert cmd_sin_tesis[1:] == [
        str(app.MAIN_SCRIPT),
        "run",
        str(video),
        "--duracion",
        "72",
        "--estilo",
        "TUTORIAL",
        "--plan",
        "B1",
        "--idioma",
        "es-419",
    ]

    cmd_con_tesis = app.construir_comando_run(video, 90, "DRAMA", "A", tesis="Idea central")
    assert cmd_con_tesis[-2:] == ["--tesis", "Idea central"]

    cmd_ingest = app.construir_comando_ingest(tmp_path / "data.csv")
    assert cmd_ingest[1:] == [str(app.MAIN_SCRIPT), "ingest", str(tmp_path / "data.csv")]

    # BD temporal con el esquema real del proyecto
    db_file = tmp_path / "test_viral.db"
    conn = sqlite3.connect(str(db_file))
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    with conn:
        conn.execute(
            "INSERT INTO proyectos (run_id, duracion_objetivo_s, estilo, plan_l1, estado, machine_time_s) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            ("run_001", 72, "HISTORIA", "B1", "completado", 123.4),
        )
        conn.execute(
            "INSERT INTO proyectos_historial "
            "(run_id, guion_completo_es, tesis_central, hook_texto, cta_texto) "
            "VALUES (?, ?, ?, ?, ?)",
            ("run_001", "Guion de prueba.", "Tesis de prueba", "Hook!", "Sígueme"),
        )
    conn.close()

    historial = app.obtener_historial_runs(db_path=db_file, limit=10)
    assert len(historial) == 1
    assert historial[0]["run_id"] == "run_001"
    assert historial[0]["duracion_s"] == 72

    detalle = app.obtener_resultado_bd("run_001", db_path=db_file)
    assert detalle["tesis_central"] == "Tesis de prueba"
    assert detalle["guion_completo_es"] == "Guion de prueba."
    assert detalle["estado"] == "completado"


def test_apptest_renderiza_sin_errores() -> None:
    """La UI completa carga en Streamlit AppTest sin excepciones."""
    at = AppTest.from_file(str(APP_PATH))
    at.run()
    assert len(at.exception) == 0
    assert len(at.tabs) == 3
    assert any(b.label == "▶ Generar" for b in at.button)
    assert any(b.label == "Ingestar" for b in at.button)
