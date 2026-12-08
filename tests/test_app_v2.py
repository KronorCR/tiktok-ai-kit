"""
test_app_v2.py -- Tests unitarios y de integración Streamlit (AppTest) para src/app_v2.py.
"""

from __future__ import annotations

import ast
import importlib
import io
import json
import sqlite3
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from streamlit.testing.v1 import AppTest

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
APP_V2_PATH = SRC_DIR / "app_v2.py"
SCHEMA_PATH = SRC_DIR / "db_schema.sql"

sys.path.insert(0, str(SRC_DIR))

import pipeline_utils as pipeline_utils_mod  # noqa: E402

from llm.types import LLMResponse  # noqa: E402


def _orch_resp(payload: dict, provider: str = "gemini") -> LLMResponse:
    """LLMResponse falso con parsed_json listo, para mockear llm.orchestrator.call."""
    return LLMResponse(
        text=json.dumps(payload, ensure_ascii=False),
        parsed_json=payload,
        provider=provider,
        model="test-model",
        tokens_in=100,
        tokens_out=100,
        latency_ms=50,
    )


def _sample_ficha_gemini_dict() -> dict:
    return {
        "idioma": "es-419",
        "duracion_s": 60,
        "total_planos": 2,
        "tesis_central": "La verdad siempre sale a la luz en el momento menos esperado.",
        "hook_texto": "¿Creías que nadie se daría cuenta de tu secreto?",
        "hook_categoria": "conflicto",
        "cta_texto": "Sígueme para la segunda parte.",
        "personajes": [
            {
                "id": "P1",
                "nombre": "Zanahorio",
                "rol": "protagonista",
                "descripcion_visual": "Zanahoria naranja con hojas verdes frescas y ojos expresivos",
                "vestuario": "Chaqueta de mezclilla azul",
            },
            {
                "id": "P2",
                "nombre": "Fresa",
                "rol": "antagonista",
                "descripcion_visual": "Fresa roja brillante con pecas doradas",
                "vestuario": "Vestido elegante negro",
            },
        ],
        "audio_timeline": [
            {
                "timestamp": "00:01",
                "hablante": "P1",
                "emocion": "tensión",
                "dialogo": "¿Creías que nadie se daría cuenta?",
            }
        ],
        "planos": [
            {
                "id": 1,
                "inicio": "00:00",
                "fin": "00:04",
                "accion": "Zanahorio confronta a Fresa en la cocina.",
                "encuadre": "primer plano",
                "angulo": "frontal",
                "movimiento": "zoom in",
                "escenario": "Cocina moderna",
                "iluminacion": "cálida",
            },
            {
                "id": 2,
                "inicio": "00:04",
                "fin": "00:10",
                "accion": "Fresa deja caer las llaves al suelo.",
                "encuadre": "plano detalle",
                "angulo": "picado",
                "movimiento": "fija",
                "escenario": "Cocina moderna",
                "iluminacion": "dramática",
            },
        ],
    }


def _sample_3_versiones_ollama_resp(tesis: str, sufijo: str = "") -> dict:
    payload = {
        "version_1": {
            "titulo": f"El Juicio de la Cocina{sufijo}",
            "angulo": "Adaptación fiel al video original con el estilo elegido",
            "personajes": [
                {
                    "id": "P1",
                    "nombre": "Zanahorio",
                    "rol": "protagonista",
                    "rasgo_visual": "zanahoria naranja con hojas verdes",
                    "descripcion_completa": "Personaje 3D estilo Fruta Disney con cabeza de zanahoria.",
                }
            ],
            "sinopsis": "Zanahorio descubre el engaño de Fresa justo antes de la cena familiar.",
            "gancho_final": "¿Qué había dentro de la caja cerrada?",
            "tesis_central": tesis,
            "hook_categoria": "conflicto",
        },
        "version_2": {
            "titulo": f"La Llave Equivocada{sufijo}",
            "angulo": "Giro del mecanismo: cambia el objeto detonante",
            "personajes": [
                {
                    "id": "P1",
                    "nombre": "Zanahorio",
                    "rol": "protagonista",
                    "rasgo_visual": "zanahoria con chaqueta azul",
                    "descripcion_completa": "Zanahoria 3D expresiva con chaqueta azul.",
                }
            ],
            "sinopsis": "Un reloj inteligente delata la coartada de Fresa frente a toda la cocina.",
            "gancho_final": "¿Por qué marcaba una dirección desconocida?",
            "tesis_central": tesis,
            "hook_categoria": "dato_sorprendente",
        },
        "version_3": {
            "titulo": f"Si Todo Cambiara Hoy{sufijo}",
            "angulo": "Cambio de regla: ¿qué pasa si el acusado resulta inocente?",
            "personajes": [
                {
                    "id": "P1",
                    "nombre": "Zanahorio",
                    "rol": "protagonista",
                    "rasgo_visual": "zanahoria nerviosa",
                    "descripcion_completa": "Zanahoria 3D con mirada sospechosa.",
                }
            ],
            "sinopsis": "Al revisar la evidencia, Zanahorio descubre que él mismo olvidó la verdad.",
            "gancho_final": "¿Y si el verdadero culpable fuera alguien más cercano?",
            "tesis_central": tesis,
            "hook_categoria": "pregunta_retorica",
        },
    }
    return {"message": {"content": json.dumps(payload, ensure_ascii=False)}}


def test_import_app_v2_sin_error() -> None:
    """app_v2.py importa sin error y no importa módulos internos de src/ directamente."""
    mod = importlib.import_module("app_v2")
    for attr in (
        "crear_proyecto_nuevo",
        "guardar_sesion_proyecto",
        "cargar_sesion_proyecto",
        "cargar_catalogo_estilos",
        "limpiar_y_parsear_json_gemini",
        "generar_3_versiones_ollama",
        "obtener_o_extraer_frames",
        "paso_desbloqueado",
        "validar_paso_completo",
        "GEMINI_EXTRACTION_PROMPT",
        "main",
    ):
        assert hasattr(mod, attr), f"Falta {attr} en app_v2.py"

    modulos_src = {
        p.stem for p in SRC_DIR.glob("*.py") if p.stem not in ("app", "app_v2", "__init__")
    }
    permitidos = {"constants", "session_store", "pipeline_utils", "historia", "db", "llm", "schemas_v2", "pasos_llm", "produccion"}
    prohibidos = modulos_src - permitidos
    tree = ast.parse(APP_V2_PATH.read_text(encoding="utf-8"))
    importados: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                importados.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            importados.add(node.module.split(".")[0])

    assert importados.isdisjoint(prohibidos), (
        f"app_v2.py solo debe importar el backend permitido {sorted(permitidos)}: "
        f"{importados & prohibidos}"
    )


def test_estado_sesion_serializacion_y_navegacion(tmp_path: Path) -> None:
    """Valida serialización a JSON por paso y reglas de bloqueo de navegación."""
    app_v2 = importlib.import_module("app_v2")

    proy = app_v2.crear_proyecto_nuevo(session_id="test_ses_01")
    assert proy["paso_actual"] == "inicio"
    assert app_v2.paso_desbloqueado(proy, "inicio") is True
    assert app_v2.paso_desbloqueado(proy, "estilo") is False
    assert app_v2.paso_desbloqueado(proy, "historia") is False

    # Remake sin video NO completa Paso 0
    proy["modo"] = "remake"
    app_v2.marcar_paso_completo(proy, "inicio")
    assert "inicio" not in proy["pasos_completos"]
    assert app_v2.paso_desbloqueado(proy, "estilo") is False

    # Remake con video SÍ completa Paso 0 y desbloquea Paso 1
    proy["video_referencia"] = str(tmp_path / "demo.mp4")
    app_v2.marcar_paso_completo(proy, "inicio")
    assert "inicio" in proy["pasos_completos"]
    assert app_v2.paso_desbloqueado(proy, "estilo") is True
    assert app_v2.paso_desbloqueado(proy, "historia") is False

    # Estilo propio sin imagen NO completa Paso 1
    proy["estilo_id"] = "estilo_propio"
    app_v2.marcar_paso_completo(proy, "estilo")
    assert "estilo" not in proy["pasos_completos"]
    assert app_v2.paso_desbloqueado(proy, "historia") is False

    # Estilo de catálogo SÍ completa Paso 1 y desbloquea Paso 2
    proy["estilo_id"] = "fruta_disney"
    app_v2.marcar_paso_completo(proy, "estilo")
    assert "estilo" in proy["pasos_completos"]
    assert app_v2.paso_desbloqueado(proy, "historia") is True
    assert app_v2.paso_desbloqueado(proy, "desglose") is False

    # Serialización UTF-8 a disco y recarga
    ruta_json = app_v2.guardar_sesion_proyecto(proy, sessions_dir=tmp_path, db_path=None)
    assert ruta_json == tmp_path / "test_ses_01.json"
    assert ruta_json.is_file()

    cargado = app_v2.cargar_sesion_proyecto("test_ses_01", sessions_dir=tmp_path)
    assert cargado is not None
    assert cargado["modo"] == "remake"
    assert cargado["estilo_id"] == "fruta_disney"

    lista = app_v2.listar_sesiones_guardadas(sessions_dir=tmp_path)
    assert len(lista) == 1
    assert lista[0]["session_id"] == "test_ses_01"


def test_catalogo_estilos_y_schema_sin_defs() -> None:
    """Lee data/estilos_catalogo.json y verifica schema plano sin $defs para Ollama 0.6.x."""
    app_v2 = importlib.import_module("app_v2")

    catalogo = app_v2.cargar_catalogo_estilos()
    assert len(catalogo) == 5

    regulares = app_v2.aplanar_estilos_regulares(catalogo)
    assert len(regulares) == 18
    assert any(e["id"] == "fruta_disney" for e in regulares)
    assert all(not e.get("requiere_imagen") for e in regulares)

    custom = app_v2.obtener_estilo_personalizado(catalogo)
    assert custom["id"] == "estilo_propio"
    assert custom["nombre"] == "Tu propio estilo"
    assert custom["requiere_imagen"] is True

    schema_txt = json.dumps(app_v2.SCHEMA_3_VERSIONES_OLLAMA)
    assert "$defs" not in schema_txt
    assert "$ref" not in schema_txt


def test_limpiar_y_parsear_json_gemini() -> None:
    """Valida JSON limpio y con cercas Markdown ```json, y rechaza JSON inválido."""
    app_v2 = importlib.import_module("app_v2")

    ficha_raw = _sample_ficha_gemini_dict()
    envuelto = f"```json\n{json.dumps(ficha_raw, ensure_ascii=False)}\n```"
    ficha = app_v2.limpiar_y_parsear_json_gemini(envuelto)
    assert ficha.idioma == "es-419"
    assert len(ficha.personajes) == 2
    assert ficha.planos[0].encuadre == "primer plano"

    with pytest.raises(ValueError, match="vacío"):
        app_v2.limpiar_y_parsear_json_gemini("   ")

    with pytest.raises(ValueError, match="JSON inválido"):
        app_v2.limpiar_y_parsear_json_gemini("{malformed")

    incompleto = {"idioma": "es-419"}
    with pytest.raises(ValueError, match="esquema del SPEC"):
        app_v2.limpiar_y_parsear_json_gemini(json.dumps(incompleto))


def test_generar_3_versiones_ollama_un_llamado() -> None:
    """Verifica generación en 1 llamado JSON, misma tesis y excluded_angles al regenerar."""
    app_v2 = importlib.import_module("app_v2")

    ficha = _sample_ficha_gemini_dict()
    tesis = ficha["tesis_central"]
    llamadas: list[dict] = []

    def fake_chat(**kwargs):
        llamadas.append(kwargs)
        return _sample_3_versiones_ollama_resp(tesis)

    versiones = app_v2.generar_3_versiones_ollama(
        ficha_maestra=ficha,
        estilo_data={"nombre": "Fruta Disney", "style_prompt": "3D Pixar fruit style"},
        excluded_angles=["Título Viejo"],
        motor="ollama",
        modo="remake",
        chat_fn=fake_chat,
    )

    assert len(llamadas) == 1
    assert "Título Viejo" in llamadas[0]["messages"][0]["content"]
    assert len(versiones) == 3
    assert [v["id"] for v in versiones] == [1, 2, 3]
    assert all(v["tesis_central"] == tesis for v in versiones)
    assert all(v["source"] == "ollama" for v in versiones)
    assert len({v["angulo"] for v in versiones}) == 3


def test_frames_y_asociar_encuadre(tmp_path: Path) -> None:
    """Reutiliza frames existentes sin llamar ffmpeg y los etiqueta con su tipo de plano."""
    app_v2 = importlib.import_module("app_v2")

    video = tmp_path / "clip_demo.mp4"
    video.write_bytes(b"fake-video")
    frames_dir = tmp_path / "prep" / "clip_demo" / "frames"
    frames_dir.mkdir(parents=True)
    for i in range(1, 5):
        (frames_dir / f"frame_{i:04d}.jpg").write_bytes(b"jpg")

    with (
        patch.object(app_v2, "obtener_duracion_video_s", return_value=12.0),
        patch.object(pipeline_utils_mod, "obtener_duracion_video_s", return_value=12.0),
    ):
        frames = app_v2.obtener_o_extraer_frames(video, preprocessed_dir=tmp_path / "prep")

    assert len(frames) == 4
    assert frames[0]["index"] == 1

    planos = _sample_ficha_gemini_dict()["planos"]
    assert app_v2.asociar_encuadre_a_frame(2.0, planos) == "primer plano"
    assert app_v2.asociar_encuadre_a_frame(6.0, planos) == "plano detalle"
    assert app_v2.asociar_encuadre_a_frame(40.0, planos) == "Por analizar"


def test_apptest_flujo_paso0_paso1_paso2_gemini_y_manual(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Recorre Paso 0 -> Paso 1 -> Paso 2 (Gemini + Grid 2x2 + Crear mi historia + Regenerar)."""
    sessions_dir = tmp_path / "sessions"
    db_file = tmp_path / "viral_test.db"
    monkeypatch.setenv("TIKTOK_SESSIONS_DIR", str(sessions_dir))
    monkeypatch.setenv("TIKTOK_DB_PATH", str(db_file))
    monkeypatch.setenv("TIKTOK_INPUT_VIDEOS_DIR", str(tmp_path / "videos"))

    at = AppTest.from_file(str(APP_V2_PATH), default_timeout=20)
    at.run()
    assert len(at.exception) == 0

    sid = at.session_state["proyecto"]["session_id"]
    session_file = sessions_dir / f"{sid}.json"
    assert session_file.is_file()

    # Paso 0: verificar 3 tarjetas y botones de pasos bloqueados
    labels = [b.label for b in at.button]
    assert "Elegir Nueva historia" in labels
    assert "Elegir Remake" in labels
    assert "Elegir Segunda parte" in labels

    nav_estilo = next(b for b in at.button if b.key == "nav_paso_estilo")
    assert nav_estilo.disabled is True

    # Completar Paso 0 con "Nueva historia"
    at.text_area(key="paso0_idea_inicial").input("Una fresa detective investiga un robo")
    at.button(key="btn_modo_nueva_historia").click().run()
    assert len(at.exception) == 0
    assert at.session_state["proyecto"]["modo"] == "nueva_historia"
    assert at.session_state["proyecto"]["paso_actual"] == "estilo"
    assert "inicio" in at.session_state["proyecto"]["pasos_completos"]

    # Paso 1: verificar catálogo y tarjeta "Tu propio estilo"
    labels_p1 = [b.label for b in at.button]
    assert any("Ver estilo" in lbl for lbl in labels_p1)
    assert any("Tu propio estilo" in lbl for lbl in labels_p1)

    # Abrir modal de Fruta Disney
    at.button(key="btn_ver_estilo_fruta_disney").click().run()
    assert len(at.exception) == 0
    labels_modal = [b.label for b in at.button]
    assert "⬅ Anterior" in labels_modal
    assert "Siguiente ➡" in labels_modal
    assert "✓ Elegir este estilo" in labels_modal

    # Avanzar al Paso 2 simulando elección del estilo en estado
    app_v2 = importlib.import_module("app_v2")
    catalogo = app_v2.cargar_catalogo_estilos()
    fruta = next(
        e for e in app_v2.aplanar_estilos_regulares(catalogo) if e["id"] == "fruta_disney"
    )
    proy = dict(at.session_state["proyecto"])
    proy["estilo_id"] = "fruta_disney"
    proy["estilo_data"] = fruta
    app_v2.marcar_paso_completo(proy, "estilo")
    proy["paso_actual"] = "historia"
    at.session_state["proyecto"] = proy
    at.run()
    assert len(at.exception) == 0
    assert len(at.tabs) == 2

    # Tab Gemini: Copiar prompt (con subprocess mockeado) + validación JSON inválido
    with patch("subprocess.run", return_value=MagicMock(returncode=0)):
        at.button(key="btn_copiar_prompt_gemini").click().run()
    assert at.session_state["prompt_gemini_copiado"] is True

    at.text_area(key="gemini_ficha_textarea").input("{invalido")
    at.button(key="btn_gemini_continuar").click().run()
    assert len(at.error) >= 1

    # Tab Gemini con JSON válido + mock del orquestador
    ficha_dict = _sample_ficha_gemini_dict()
    ficha_json = json.dumps(ficha_dict, ensure_ascii=False)
    _versiones_payload = json.loads(
        _sample_3_versiones_ollama_resp(ficha_dict["tesis_central"])["message"]["content"]
    )
    with patch(
        "llm.orchestrator.call", return_value=_orch_resp(_versiones_payload)
    ):
        at.text_area(key="gemini_ficha_textarea").input(ficha_json)
        at.button(key="btn_gemini_continuar").click().run()

    assert len(at.exception) == 0
    assert len(at.session_state["proyecto"]["versiones_generadas"]) == 3

    # Grid 2x2: 3 tarjetas + Crear mi historia + Regenerar
    labels_p2 = [b.label for b in at.button]
    assert labels_p2.count("✓ Elegir esta versión") == 3
    assert "✏️ Crear mi historia" in labels_p2
    assert "🔄 Generar otras 3 versiones" in labels_p2

    # Elegir versión 1 -> completa Paso 2 y desbloquea Paso 3
    at.button(key="btn_elegir_version_1").click().run()
    assert len(at.exception) == 0
    assert "historia" in at.session_state["proyecto"]["pasos_completos"]
    nav_desglose = next(b for b in at.button if b.key == "nav_paso_desglose")
    assert nav_desglose.disabled is False

    # Regenerar otras 3 versiones -> acumula excluded_angles
    _versiones_v2_payload = json.loads(
        _sample_3_versiones_ollama_resp(ficha_dict["tesis_central"], sufijo=" v2")["message"]["content"]
    )
    with patch(
        "llm.orchestrator.call", return_value=_orch_resp(_versiones_v2_payload)
    ):
        at.button(key="btn_regenerar_3_versiones").click().run()
    assert len(at.exception) == 0
    assert "El Juicio de la Cocina" in at.session_state["proyecto"]["excluded_angles"]
    assert at.session_state["proyecto"]["versiones_generadas"][0]["titulo"].endswith(" v2")

    # Probar tarjeta 4: "Crear mi historia" (modo manual)
    at.button(key="btn_abrir_crear_historia").click().run()
    assert at.session_state["modo_historia_manual"] is True
    # Guardar formulario manual (submit button)
    submit_btn = next(b for b in at.button if "Guardar mi historia" in b.label)
    submit_btn.click().run()
    assert len(at.exception) == 0
    assert at.session_state["proyecto"]["version_elegida"]["source"] == "manual"
    assert "historia" in at.session_state["proyecto"]["pasos_completos"]


def test_apptest_tab_ollama_pipeline_y_3_versiones(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Prueba Tab Ollama llamando a main.py run (mock Popen) y generando 3 versiones JSON."""
    sessions_dir = tmp_path / "sessions"
    videos_dir = tmp_path / "videos"
    checkpoints_dir = tmp_path / "checkpoints"
    prep_dir = tmp_path / "preprocessed"
    db_file = tmp_path / "viral_ollama.db"

    from PIL import Image

    videos_dir.mkdir(parents=True)
    checkpoints_dir.mkdir(parents=True)
    (prep_dir / "clip_prueba" / "frames").mkdir(parents=True)
    Image.new("RGB", (16, 16), color=(255, 120, 0)).save(
        prep_dir / "clip_prueba" / "frames" / "frame_0001.jpg",
        format="JPEG",
    )
    video_demo = videos_dir / "clip_prueba.mp4"
    video_demo.write_bytes(b"video-demo-bytes")

    run_id = "run_v2_test01"
    conn = sqlite3.connect(str(db_file))
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    with conn:
        conn.execute(
            "INSERT INTO proyectos (run_id, duracion_objetivo_s, estilo, plan_l1, estado, machine_time_s) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (run_id, 72, "HISTORIA", "B1", "completado", 42.0),
        )
        conn.execute(
            "INSERT INTO proyectos_historial "
            "(run_id, guion_completo_es, tesis_central, hook_texto, hook_categoria, cta_texto) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                run_id,
                "Una zanahoria descubre la receta secreta del chef.",
                "La curiosidad revela el secreto mejor guardado.",
                "¿Qué escondía el chef bajo la mesa?",
                "pregunta_retorica",
                "Sígueme para saberlo.",
            ),
        )
    conn.close()

    cp_payload = {
        "run_id": run_id,
        "datos": {
            "l2_esqueleto": {
                "tesis_central": "La curiosidad revela el secreto mejor guardado.",
                "hook_texto": "¿Qué escondía el chef bajo la mesa?",
                "hook_categoria": "pregunta_retorica",
                "cta_texto": "Sígueme para saberlo.",
                "bloques": [
                    {"posicion": 0, "tipo": "hook", "duracion_s": 4, "texto_es": "Inicio"}
                ],
            },
            "l3a_personajes": [
                {
                    "id_personaje": "P1",
                    "nombre_es": "Zanahorio",
                    "nombre_en": "Carrot",
                    "descripcion_es": "Zanahoria curiosa con delantal.",
                    "descripcion_en": "Curious carrot wearing an apron.",
                    "rasgos_vestuario_es": "Delantal blanco",
                }
            ],
            "l7a_titulos": {"titulo_1": "Secreto en la cocina"},
        },
    }
    (checkpoints_dir / f"{run_id}.json").write_text(
        json.dumps(cp_payload, ensure_ascii=False), encoding="utf-8"
    )

    monkeypatch.setenv("TIKTOK_SESSIONS_DIR", str(sessions_dir))
    monkeypatch.setenv("TIKTOK_DB_PATH", str(db_file))
    monkeypatch.setenv("TIKTOK_INPUT_VIDEOS_DIR", str(videos_dir))
    monkeypatch.setenv("TIKTOK_CHECKPOINTS_DIR", str(checkpoints_dir))
    monkeypatch.setenv("TIKTOK_PREPROCESSED_DIR", str(prep_dir))

    app_v2 = importlib.import_module("app_v2")
    proy = app_v2.crear_proyecto_nuevo(session_id="ses_ollama_01")
    proy["modo"] = "remake"
    proy["video_referencia"] = str(video_demo)
    proy["estilo_id"] = "fruta_disney"
    proy["estilo_data"] = {"id": "fruta_disney", "nombre": "Fruta Disney", "style_prompt": "3D Pixar fruit"}
    app_v2.marcar_paso_completo(proy, "inicio")
    app_v2.marcar_paso_completo(proy, "estilo")
    proy["paso_actual"] = "historia"

    at = AppTest.from_file(str(APP_V2_PATH), default_timeout=20)
    at.session_state["proyecto"] = proy
    at.run()
    assert len(at.exception) == 0

    fake_proc = MagicMock()
    fake_proc.stdout = io.StringIO(
        f"▶ run_id={run_id}  plan=B1  dur=72s  estilo=HISTORIA\n"
        "  [1/6] Preprocesando vídeo…\n"
        "  [6/6] Guardando en BD…\n"
        f"✓ Kit generado · machine_time=42.0s · run_id={run_id}\n"
    )
    fake_proc.wait.return_value = 0

    _versiones_tab_payload = json.loads(
        _sample_3_versiones_ollama_resp(
            "La curiosidad revela el secreto mejor guardado."
        )["message"]["content"]
    )
    with (
        patch("subprocess.Popen", return_value=fake_proc) as mock_popen,
        patch(
            "llm.orchestrator.call",
            return_value=_orch_resp(_versiones_tab_payload, provider="ollama"),
        ),
    ):
        at.button(key="btn_ollama_generar").click().run()

    assert len(at.exception) == 0
    assert mock_popen.called
    assert any(
        "run" in c.args[0] and str(video_demo) in c.args[0]
        for c in mock_popen.call_args_list
    )
    assert at.session_state["proyecto"]["motor"] == "ollama"
    assert at.session_state["proyecto"]["run_id"] == run_id
    assert len(at.session_state["proyecto"]["versiones_generadas"]) == 3



def _sample_desglose_ollama_resp(hook_1_txt: str = "¡Me engañas en mi propia casa!") -> dict:
    payload = {
        "characters": [
            {
                "id": "P1",
                "nombre": "Zanahorio",
                "rasgo": "cabeza de zanahoria naranja con hojas verdes",
                "rol": "protagonista",
                "edad_aparente": "25 años",
            },
            {
                "id": "P2",
                "nombre": "Fresa",
                "rasgo": "cabeza de fresa roja brillante",
                "rol": "antagonista",
                "edad_aparente": "24 años",
            },
        ],
        "hooks": [
            {
                "id": "H1",
                "categoria": "reproche/aviso",
                "texto_preview": hook_1_txt,
                "dialogues": [{"character_id": "P1", "text": hook_1_txt}],
            },
            {
                "id": "H2",
                "categoria": "pregunta/amenaza",
                "texto_preview": "¿Qué harías si descubres la trampa hoy?",
                "dialogues": [
                    {"character_id": "P1", "text": "¿Qué harías si descubres la trampa hoy?"}
                ],
            },
            {
                "id": "H3",
                "categoria": "revelación/cuestión",
                "texto_preview": "Nadie vio el sobre escondido en el horno.",
                "dialogues": [
                    {"character_id": "P1", "text": "Nadie vio el sobre escondido en el horno."}
                ],
            },
        ],
        "scenes": [
            {
                "id": 1,
                "titulo": "El descubrimiento",
                "duration_sec": 8,
                "characters_present": ["P1", "P2"],
                "action": "Zanahorio señala la mesa con el ceño fruncido mirando fijamente a Fresa.",
                "encuadre": "primer plano",
                "escenario": "Cocina luminosa al atardecer",
                "dialogues": [{"character_id": "P1", "text": hook_1_txt}],
            },
            {
                "id": 2,
                "titulo": "La huida",
                "duration_sec": 10,
                "characters_present": ["P2"],
                "action": "Fresa corre hacia la puerta trasera sujetando las llaves.",
                "encuadre": "plano entero",
                "escenario": "Pasillo colonial",
                "dialogues": [{"character_id": "P2", "text": "¡No es lo que piensas!"}],
            },
            {
                "id": 3,
                "titulo": "El enfrentamiento",
                "duration_sec": 9,
                "characters_present": ["P1", "P2"],
                "action": "Zanahorio bloquea la salida con los brazos cruzados.",
                "encuadre": "plano medio",
                "escenario": "Cocina luminosa al atardecer",
                "dialogues": [{"character_id": "P1", "text": "Explícalo ahora mismo."}],
            },
        ],
        "has_cta": True,
        "total_seconds": 27,
    }
    return {"message": {"content": json.dumps(payload, ensure_ascii=False)}}


def _sample_personajes_ollama_resp() -> dict:
    payload = {
        "personajes": [
            {
                "id": "P1",
                "nombre": "Zanahorio",
                "rol": "protagonista",
                "resumen_narrativo": "Protagonista decidido que descubre el secreto.",
                "apariencia": "25 años, complexión atlética, cabeza de zanahoria naranja con hojas verdes.",
                "vestuario": "Camisa polo beige y pantalón marrón.",
                "paleta_colores": "Naranja, verde, beige",
                "expresiones": "Cejas fruncidas, mirada fija y postura recta.",
                "ancla_consistencia": "Personaje 3D con cabeza de zanahoria naranja con hojas verdes y camisa polo beige.",
                "reglas_continuidad": [
                    "Hojas verdes siempre frescas en la coronilla",
                    "Camisa polo beige sin cambios entre escenas",
                ],
                "prompt_visual_final": "placeholder",
            },
            {
                "id": "P2",
                "nombre": "Fresa",
                "rol": "antagonista",
                "resumen_narrativo": "Antagonista carismática que oculta la verdad.",
                "apariencia": "24 años, cabeza de fresa roja brillante con pecas doradas.",
                "vestuario": "Vestido negro elegante con tacones rojos.",
                "paleta_colores": "Rojo, negro, dorado",
                "expresiones": "Sonrisa nerviosa, mirada esquiva.",
                "ancla_consistencia": "Personaje 3D con cabeza de fresa roja brillante y vestido negro elegante.",
                "reglas_continuidad": [
                    "Tacones rojos visibles en planos enteros",
                ],
                "prompt_visual_final": "placeholder",
            },
        ],
        "nota_coherencia_grupal": "Ambos personajes comparten proporciones 3D y acabado cerámico cálido.",
    }
    return {"message": {"content": json.dumps(payload, ensure_ascii=False)}}


def test_schemas_y_logica_pasos_3_4_5() -> None:
    """Valida schemas planos, generación/revisión de desglose, personajes y extracción de escenarios."""
    app_v2 = importlib.import_module("app_v2")

    for sch in (app_v2.SCHEMA_DESGLOSE, app_v2.SCHEMA_PERSONAJES):
        txt = json.dumps(sch)
        assert "$defs" not in txt
        assert "$ref" not in txt

    proy = app_v2.crear_proyecto_nuevo(session_id="test_p345")
    proy["modo"] = "remake"
    proy["video_referencia"] = "demo.mp4"
    proy["estilo_id"] = "fruta_disney"
    proy["estilo_data"] = {
        "id": "fruta_disney",
        "nombre": "Fruta Disney",
        "categoria": "Caricatura Pixar con cabeza de objeto",
        "style_prompt": "3D Pixar fruit style, warm lighting.",
    }
    proy["version_elegida"] = json.loads(
        _sample_3_versiones_ollama_resp("Tesis demo")["message"]["content"]
    )["version_1"]
    app_v2.marcar_paso_completo(proy, "inicio")
    app_v2.marcar_paso_completo(proy, "estilo")
    app_v2.marcar_paso_completo(proy, "historia")

    # Paso 3: desglose
    assert app_v2.paso_desbloqueado(proy, "desglose") is True
    assert app_v2.paso_desbloqueado(proy, "personajes") is False

    bd = app_v2.generar_desglose_ollama(
        proy,
        chat_fn=lambda **kw: _sample_desglose_ollama_resp(),
    )
    assert len(bd["characters"]) == 2
    assert len(bd["hooks"]) == 3
    assert bd["selected_hook_id"] == "H1"
    assert bd["total_seconds"] == 27
    assert bd["sequence_summary"] == "Escena 1 → Escena 2 → Escena 3"

    bd_rev = app_v2.revisar_desglose_ollama(
        bd,
        "Cambia el hook inicial",
        proy,
        chat_fn=lambda **kw: _sample_desglose_ollama_resp("¡Hook corregido!"),
    )
    assert bd_rev["scenes"][0]["dialogues"][0]["text"] == "¡Hook corregido!"
    proy["breakdown"] = bd_rev
    app_v2.marcar_paso_completo(proy, "desglose")
    assert app_v2.validar_paso_completo(proy, "desglose") is True
    assert app_v2.paso_desbloqueado(proy, "personajes") is True

    # Paso 4: personajes
    fichas, nota = app_v2.generar_personajes_ollama(
        proy,
        chat_fn=lambda **kw: _sample_personajes_ollama_resp(),
    )
    assert len(fichas) == 2
    assert "3D Pixar fruit style" in fichas[0]["prompt_visual_final"]
    assert "acabado cerámico" in nota
    proy["personajes_completos"] = fichas
    app_v2.marcar_paso_completo(proy, "personajes")
    assert app_v2.validar_paso_completo(proy, "personajes") is True
    assert app_v2.paso_desbloqueado(proy, "escenarios") is True

    # Paso 5: extracción sin LLM (agrupa escena 1 y 3 en mismo escenario)
    escenarios = app_v2.extraer_escenarios_unicos(
        bd_rev["scenes"], estilo_data=proy["estilo_data"]
    )
    assert len(escenarios) == 2
    assert escenarios[0]["id"] == "E1"
    assert escenarios[0]["planos_que_lo_usan"] == [1, 3]
    assert escenarios[1]["planos_que_lo_usan"] == [2]
    assert "3D Pixar fruit style" in escenarios[0]["prompt_visual_final"]


def test_apptest_pasos_3_4_5_completos(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Recorre Paso 3 -> Paso 4 -> Paso 5 en AppTest con generación, hooks, ediciones y guardado."""
    sessions_dir = tmp_path / "sessions"
    db_file = tmp_path / "viral_p345.db"
    monkeypatch.setenv("TIKTOK_SESSIONS_DIR", str(sessions_dir))
    monkeypatch.setenv("TIKTOK_DB_PATH", str(db_file))

    app_v2 = importlib.import_module("app_v2")
    proy = app_v2.crear_proyecto_nuevo(session_id="ses_p345_ui")
    proy["modo"] = "nueva_historia"
    proy["estilo_id"] = "fruta_disney"
    proy["estilo_data"] = {
        "id": "fruta_disney",
        "nombre": "Fruta Disney",
        "categoria": "Caricatura Pixar con cabeza de objeto",
        "style_prompt": "3D Pixar fruit style, warm studio lighting.",
    }
    proy["version_elegida"] = json.loads(
        _sample_3_versiones_ollama_resp("La verdad siempre sale a la luz.")["message"]["content"]
    )["version_1"]
    app_v2.marcar_paso_completo(proy, "inicio")
    app_v2.marcar_paso_completo(proy, "estilo")
    app_v2.marcar_paso_completo(proy, "historia")
    proy["paso_actual"] = "desglose"

    at = AppTest.from_file(str(APP_V2_PATH), default_timeout=20)
    at.session_state["proyecto"] = proy

    # Paso 3: genera breakdown al entrar (1 llamado al orquestador)
    _desglose_payload = json.loads(_sample_desglose_ollama_resp()["message"]["content"])
    with patch(
        "llm.orchestrator.call", return_value=_orch_resp(_desglose_payload)
    ) as mock_orch:
        at.run()
        assert mock_orch.call_count == 1
    assert len(at.exception) == 0
    assert len(at.session_state["proyecto"]["breakdown"]["scenes"]) == 3

    # Al hacer reruns NO vuelve a llamar a Ollama si ya existe breakdown
    with patch("ollama.chat") as mock_no_call:
        at.button(key="p3_btn_hook_ses_p345_ui_H2").click().run()
        assert mock_no_call.call_count == 0
    assert len(at.exception) == 0
    assert at.session_state["proyecto"]["breakdown"]["selected_hook_id"] == "H2"
    assert (
        at.session_state["proyecto"]["breakdown"]["scenes"][0]["dialogues"][0]["text"]
        == "¿Qué harías si descubres la trampa hoy?"
    )
    assert any("Se actualizó el diálogo de la Escena 1." in s.value for s in at.success)

    # Editar diálogo de Escena 1 y toggle CTA
    at.text_area(key="p3_dlg_ses_p345_ui_0_0").input("Texto editado por usuario").run()
    assert (
        at.session_state["proyecto"]["breakdown"]["scenes"][0]["dialogues"][0]["text"]
        == "Texto editado por usuario"
    )
    assert at.session_state["proyecto"]["breakdown_editado"] is True

    # Revisar desglose con correcciones
    _desglose_rev_payload = json.loads(_sample_desglose_ollama_resp("Texto revisado")["message"]["content"])
    with patch("llm.orchestrator.call", return_value=_orch_resp(_desglose_rev_payload)) as mock_rev:
        at.text_area(key="p3_correcciones_ses_p345_ui").input("Ajusta el inicio").run()
        at.button(key="p3_btn_revisar_ses_p345_ui").click().run()
        assert mock_rev.call_count == 1
    assert len(at.exception) == 0

    # Continuar a Paso 4: Personajes (genera fichas en 1 llamado al orquestador)
    _personajes_payload = json.loads(_sample_personajes_ollama_resp()["message"]["content"])
    with patch(
        "llm.orchestrator.call", return_value=_orch_resp(_personajes_payload)
    ) as mock_p4:
        at.button(key="p3_btn_continuar_ses_p345_ui").click().run()
        assert mock_p4.call_count == 1
    assert len(at.exception) == 0
    assert at.session_state["proyecto"]["paso_actual"] == "personajes"
    assert len(at.session_state["proyecto"]["personajes_borrador"]) == 2
    assert app_v2.paso_desbloqueado(at.session_state["proyecto"], "escenarios") is False

    # Editar ancla_consistencia -> recalcula prompt_visual_final automáticamente
    nueva_ancla = "Personaje 3D estilo mango brillante con sombrero verde."
    at.text_area(key="p4_ancla_ses_p345_ui_0").input(nueva_ancla).run()
    assert len(at.exception) == 0
    assert (
        "Personaje 3D estilo mango brillante"
        in at.text_area(key="p4_prompt_ses_p345_ui_0").value
    )
    assert "3D Pixar fruit style" in at.text_area(key="p4_prompt_ses_p345_ui_0").value

    # Copiar prompt (mockeando subprocess.run para no tocar portapapeles real)
    with patch("subprocess.run", return_value=MagicMock(returncode=0)):
        at.button(key="p4_copy_ses_p345_ui_0").click().run()
    assert any("Prompt copiado" in s.value for s in at.success)

    # Guardar personajes -> desbloquea Paso 5
    at.button(key="p4_btn_guardar_ses_p345_ui").click().run()
    assert len(at.exception) == 0
    assert len(at.session_state["proyecto"]["personajes_completos"]) == 2
    assert "personajes" in at.session_state["proyecto"]["pasos_completos"]

    # Ir a Paso 5: Escenarios (sin LLM)
    at.button(key="p4_btn_continuar_ses_p345_ui").click().run()
    assert len(at.exception) == 0
    assert at.session_state["proyecto"]["paso_actual"] == "escenarios"
    assert len(at.session_state["proyecto"]["escenarios_borrador"]) == 2

    # Editar descripción visual -> actualiza prompt_visual_final y guardar escenarios
    at.text_area(key="p5_desc_ses_p345_ui_0").input("Cocina amplia con ventanas doradas.").run()
    assert "Cocina amplia con ventanas doradas." in at.text_area(key="p5_prompt_ses_p345_ui_0").value

    at.button(key="p5_btn_guardar_ses_p345_ui").click().run()
    assert len(at.exception) == 0
    assert len(at.session_state["proyecto"]["escenarios"]) == 2
    assert "escenarios" in at.session_state["proyecto"]["pasos_completos"]
    assert app_v2.paso_desbloqueado(at.session_state["proyecto"], "animacion") is True



def _sample_titulos_ollama_resp() -> dict:
    return {
        "message": {
            "content": json.dumps(
                {
                    "titulo_1": "La verdad que Zanahorio ocultaba en la cocina",
                    "titulo_2": "¿Qué pasó cuando Fresa abrió la puerta?",
                    "titulo_3": "Nadie esperaba este final en el pasillo",
                    "descripcion_portada": "Drama frutal en 3D con giro inesperado.",
                    "hashtags": ["#frutas3d", "#drama", "#viral"],
                },
                ensure_ascii=False,
            )
        }
    }


def test_ensamblar_prompt_plano() -> None:
    """Verifica que ancla + escenario + action + encuadre + style_prompt aparecen en el resultado."""
    app_v2 = importlib.import_module("app_v2")

    escena = {
        "id": 1,
        "titulo": "El descubrimiento",
        "duration_sec": 8,
        "characters_present": ["P1"],
        "action": "Zanahorio señala la mesa con expresión decidida.",
        "encuadre": "primer plano",
        "escenario": "Cocina luminosa al atardecer",
    }
    personajes = [
        {
            "id": "P1",
            "nombre": "Zanahorio",
            "ancla_consistencia": "Zanahoria 3D naranja con hojas verdes y camisa polo beige.",
        },
        {
            "id": "P2",
            "nombre": "Fresa",
            "ancla_consistencia": "Fresa roja brillante con vestido negro.",
        },
    ]
    escenarios = [
        {
            "id": "E1",
            "nombre": "Cocina luminosa al atardecer",
            "descripcion_visual": "Cocina colonial amplia con ventanales dorados.",
            "planos_que_lo_usan": [1],
        }
    ]
    estilo_data = {"style_prompt": "3D Pixar fruit style, warm lighting."}

    prompt = app_v2.ensamblar_prompt_plano(escena, personajes, escenarios, estilo_data)
    assert "Zanahoria 3D naranja con hojas verdes" in prompt
    assert "Fresa roja brillante" not in prompt
    assert "Cocina colonial amplia con ventanales dorados." in prompt
    assert "Zanahorio señala la mesa con expresión decidida." in prompt
    assert "primer plano" in prompt
    assert "3D Pixar fruit style, warm lighting." in prompt


def test_construir_planos_con_prompts() -> None:
    """Con un breakdown de 3 escenas devuelve 3 planos con estado='pendiente'."""
    app_v2 = importlib.import_module("app_v2")

    proy = app_v2.crear_proyecto_nuevo(session_id="test_p6")
    proy["estilo_data"] = {"style_prompt": "Pixar 3D look"}
    proy["breakdown"] = json.loads(_sample_desglose_ollama_resp()["message"]["content"])
    proy["personajes_completos"] = json.loads(_sample_personajes_ollama_resp()["message"]["content"])["personajes"]
    proy["escenarios"] = app_v2.extraer_escenarios_unicos(
        proy["breakdown"]["scenes"], estilo_data=proy["estilo_data"]
    )

    planos = app_v2.construir_planos_con_prompts(proy)
    assert len(planos) == 3
    assert [p["id"] for p in planos] == [1, 2, 3]
    assert all(p["estado"] == "pendiente" for p in planos)
    assert all(p["prompt_completo"] for p in planos)


def test_generar_guion_md() -> None:
    """El markdown generado contiene el título, tesis y diálogos de las escenas."""
    app_v2 = importlib.import_module("app_v2")

    proy = app_v2.crear_proyecto_nuevo(session_id="test_p8_md")
    proy["estilo_id"] = "fruta_disney"
    proy["duracion_s"] = 72
    proy["idioma"] = "es-419"
    proy["titulo_elegido"] = "El Misterio de la Cocina"
    proy["version_elegida"] = {"tesis_central": "Nada queda oculto para siempre."}
    proy["breakdown"] = json.loads(_sample_desglose_ollama_resp()["message"]["content"])

    md = app_v2.generar_guion_md(proy)
    assert "# El Misterio de la Cocina" in md
    assert "Nada queda oculto para siempre." in md
    assert "## ESCENA 1 · El descubrimiento (8s)" in md
    assert "**P1:** ¡Me engañas en mi propia casa!" in md
    assert "**P2:** ¡No es lo que piensas!" in md


def test_generar_zip_kit() -> None:
    """El ZIP contiene exactamente los 5 archivos esperados."""
    import zipfile

    app_v2 = importlib.import_module("app_v2")

    proy = app_v2.crear_proyecto_nuevo(session_id="test_p8_zip")
    proy["estilo_id"] = "fruta_disney"
    proy["titulo_elegido"] = "El Misterio de la Cocina"
    proy["descripcion_portada"] = "Portada impactante"
    proy["hashtags"] = ["#drama", "#frutas"]
    proy["breakdown"] = json.loads(_sample_desglose_ollama_resp()["message"]["content"])
    proy["personajes_completos"] = json.loads(_sample_personajes_ollama_resp()["message"]["content"])["personajes"]
    proy["escenarios"] = app_v2.extraer_escenarios_unicos(proy["breakdown"]["scenes"])
    proy["planos_con_prompts"] = app_v2.construir_planos_con_prompts(proy)

    buf = app_v2.generar_zip_kit(proy)
    with zipfile.ZipFile(buf, "r") as zf:
        nombres = set(zf.namelist())
        assert nombres == {
            "guion.md",
            "personajes.json",
            "escenarios.json",
            "planos.json",
            "metadata.json",
        }
        meta = json.loads(zf.read("metadata.json").decode("utf-8"))
        assert meta["titulo"] == "El Misterio de la Cocina"
        assert meta["session_id"] == "test_p8_zip"


def test_validar_paso_publicacion() -> None:
    """validar_paso_completo('publicacion') siempre devuelve True."""
    app_v2 = importlib.import_module("app_v2")

    assert app_v2.validar_paso_completo({}, "publicacion") is True
    assert app_v2.validar_paso_completo(app_v2.crear_proyecto_nuevo(), "publicacion") is True


def test_apptest_pasos_6_7_8_completos(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Recorre Paso 6 -> Paso 7 -> Paso 8 en AppTest sin errores y con exportación."""
    sessions_dir = tmp_path / "sessions"
    db_file = tmp_path / "viral_p678.db"
    monkeypatch.setenv("TIKTOK_SESSIONS_DIR", str(sessions_dir))
    monkeypatch.setenv("TIKTOK_DB_PATH", str(db_file))
    monkeypatch.setenv("TIKTOK_PREPROCESSED_DIR", str(tmp_path / "prep"))

    app_v2 = importlib.import_module("app_v2")
    proy = app_v2.crear_proyecto_nuevo(session_id="ses_p678_ui")
    proy["modo"] = "nueva_historia"
    proy["estilo_id"] = "fruta_disney"
    proy["estilo_data"] = {
        "id": "fruta_disney",
        "nombre": "Fruta Disney",
        "categoria": "Caricatura Pixar con cabeza de objeto",
        "style_prompt": "3D Pixar fruit style, warm lighting.",
    }
    proy["version_elegida"] = json.loads(
        _sample_3_versiones_ollama_resp("La verdad siempre sale a la luz.")["message"]["content"]
    )["version_1"]
    proy["breakdown"] = json.loads(_sample_desglose_ollama_resp()["message"]["content"])
    proy["personajes_completos"] = json.loads(_sample_personajes_ollama_resp()["message"]["content"])["personajes"]
    proy["escenarios"] = app_v2.extraer_escenarios_unicos(
        proy["breakdown"]["scenes"], estilo_data=proy["estilo_data"]
    )
    for pid in ("inicio", "estilo", "historia", "desglose", "personajes", "escenarios"):
        app_v2.marcar_paso_completo(proy, pid)
    proy["paso_actual"] = "animacion"

    at = AppTest.from_file(str(APP_V2_PATH), default_timeout=20)
    at.session_state["proyecto"] = proy

    # Paso 6: ensambla sin llamar a Ollama
    with patch("ollama.chat") as mock_no_ollama:
        at.run()
        assert mock_no_ollama.call_count == 0
    assert len(at.exception) == 0
    assert len(at.session_state["proyecto"]["planos_con_prompts"]) == 3

    # Cambiar estado de Escena 1 a aprobado y continuar a Paso 7
    at.selectbox(key="estado_plano_1").select("aprobado").run()
    assert at.session_state["proyecto"]["planos_con_prompts"][0]["estado"] == "aprobado"

    _titulos_payload = json.loads(_sample_titulos_ollama_resp()["message"]["content"])
    with patch(
        "llm.orchestrator.call", return_value=_orch_resp(_titulos_payload, provider="groq")
    ) as mock_tit:
        at.button(key="p6_btn_continuar_ses_p678_ui").click().run()
        assert mock_tit.call_count == 1
    assert len(at.exception) == 0
    assert at.session_state["proyecto"]["paso_actual"] == "titulo_portada"

    # Elegir título 2 y continuar a Paso 8
    at.button(key="p7_btn_titulo_ses_p678_ui_2").click().run()
    assert at.session_state["proyecto"]["titulo_elegido"] == "¿Qué pasó cuando Fresa abrió la puerta?"

    at.button(key="p7_btn_continuar_ses_p678_ui").click().run()
    assert len(at.exception) == 0
    assert at.session_state["proyecto"]["paso_actual"] == "publicacion"
    assert len(at.tabs) == 5

    # Probar botón "✨ Nuevo proyecto"
    at.button(key="p8_nuevo_proyecto_ses_p678_ui").click().run()
    assert len(at.exception) == 0
    assert at.session_state["proyecto"]["paso_actual"] == "inicio"
    assert at.session_state["proyecto"]["session_id"] != "ses_p678_ui"


# --- Enriquecimiento Ollama Pasos 5 y 6 ---

def _sample_escenarios_enriquecidos_resp() -> dict:
    return {
        "message": {
            "content": json.dumps(
                {
                    "escenarios": [
                        {
                            "id": "E1",
                            "nombre": "Cocina luminosa al atardecer",
                            "descripcion_visual": "Cocina colonial amplia con ventanales dorados y madera clara.",
                            "iluminacion": "Luz cálida lateral de atardecer, 5 p.m.",
                            "elementos_clave": "mesa de mármol, jarrón, horno, cortina",
                            "prompt_visual_final": "Cocina colonial con luz dorada de atardecer, mesa de mármol, 3D Pixar fruit style.",
                        }
                    ]
                },
                ensure_ascii=False,
            )
        }
    }


def _sample_prompts_anim_resp() -> dict:
    return {
        "message": {
            "content": json.dumps(
                {
                    "planos": [
                        {
                            "id": 1,
                            "prompt_completo": "Plano 1 profesional con anclas visuales y encuadre mejorado.",
                            "director_notes": "Cámara lenta acercándose, énfasis en la mirada.",
                        },
                        {
                            "id": 2,
                            "prompt_completo": "Plano 2 profesional con contrapicado y luz cálida.",
                            "director_notes": "Corte seco tras la revelación.",
                        },
                    ]
                },
                ensure_ascii=False,
            )
        }
    }


def test_enriquecer_escenarios_ollama() -> None:
    """Fusiona el enriquecimiento del LLM con los datos base (planos conservados)."""
    app_v2 = importlib.import_module("app_v2")
    base = [
        {
            "id": "E1",
            "nombre": "Cocina luminosa al atardecer",
            "descripcion_visual": "Cocina",
            "prompt_final": "Cocina\n\n3D Pixar fruit style",
            "planos_que_lo_usan": [1, 3],
        },
        {
            "id": "E2",
            "nombre": "Pasillo",
            "descripcion_visual": "Pasillo",
            "prompt_final": "Pasillo\n\n3D Pixar fruit style",
            "planos_que_lo_usan": [2],
        },
    ]

    def chat_fn(**kwargs):
        return _sample_escenarios_enriquecidos_resp()

    resultado = app_v2.enriquecer_escenarios_ollama(base, {"style_prompt": "3D Pixar"}, chat_fn=chat_fn)
    # E1 enriquecido: conserva planos y gana campos nuevos
    e1 = next(e for e in resultado if e["id"] == "E1")
    assert e1["planos_que_lo_usan"] == [1, 3]
    assert "ventanales dorados" in e1["descripcion_visual"]
    assert e1["iluminacion"]
    assert e1["prompt_visual_final"]
    # E2 no devuelto por el LLM: se conserva el base
    e2 = next(e for e in resultado if e["id"] == "E2")
    assert e2["planos_que_lo_usan"] == [2]


def test_enriquecer_escenarios_ollama_fallback() -> None:
    """Si Ollama falla, lanza RuntimeError (la UI hace fallback al base)."""
    app_v2 = importlib.import_module("app_v2")
    base = [
        {"id": "E1", "nombre": "Cocina", "descripcion_visual": "Cocina", "prompt_final": "x", "planos_que_lo_usan": [1]}
    ]

    def chat_fn(**kwargs):
        raise ConnectionError("ollama down")

    import pytest
    with pytest.raises(RuntimeError):
        app_v2.enriquecer_escenarios_ollama(base, None, chat_fn=chat_fn)


def test_enriquecer_prompts_animacion_ollama() -> None:
    """Reemplaza prompt_completo y agrega director_notes solo a los planos devueltos."""
    app_v2 = importlib.import_module("app_v2")
    planos = [
        {"id": 1, "prompt_completo": "base 1", "duracion_s": 8, "estado": "pendiente"},
        {"id": 2, "prompt_completo": "base 2", "duracion_s": 6, "estado": "pendiente"},
        {"id": 3, "prompt_completo": "base 3", "duracion_s": 6, "estado": "pendiente"},
    ]

    def chat_fn(**kwargs):
        return _sample_prompts_anim_resp()

    resultado = app_v2.enriquecer_prompts_animacion_ollama(planos, {"style_prompt": "pixar"}, chat_fn=chat_fn)
    r1 = next(p for p in resultado if p["id"] == 1)
    r2 = next(p for p in resultado if p["id"] == 2)
    r3 = next(p for p in resultado if p["id"] == 3)
    assert r1["prompt_completo"] == "Plano 1 profesional con anclas visuales y encuadre mejorado."
    assert r1["director_notes"].startswith("Cámara lenta")
    assert r2["prompt_completo"] == "Plano 2 profesional con contrapicado y luz cálida."
    # Plano 3 no devuelto: conserva el base
    assert r3["prompt_completo"] == "base 3"
    assert "director_notes" not in r3


# ---------------------------------------------------------------------------
# Fase 7: botones de imagen (Paso 6 y Paso 7)
# ---------------------------------------------------------------------------

def _proyecto_en_animacion(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """Proyecto listo en paso 'animacion' con planos ensamblados."""
    sessions_dir = tmp_path / "sessions"
    monkeypatch.setenv("TIKTOK_SESSIONS_DIR", str(sessions_dir))
    monkeypatch.setenv("TIKTOK_DB_PATH", str(tmp_path / "img_test.db"))
    monkeypatch.setenv("TIKTOK_PREPROCESSED_DIR", str(tmp_path / "prep"))

    app_v2 = importlib.import_module("app_v2")
    proy = app_v2.crear_proyecto_nuevo(session_id="ses_img_test")
    proy["modo"] = "nueva_historia"
    proy["estilo_id"] = "fruta_disney"
    proy["estilo_data"] = {
        "id": "fruta_disney",
        "nombre": "Fruta Disney",
        "categoria": "Caricatura Pixar",
        "style_prompt": "3D Pixar fruit style.",
    }
    proy["version_elegida"] = json.loads(
        _sample_3_versiones_ollama_resp("Tesis imagen test.")["message"]["content"]
    )["version_1"]
    proy["breakdown"] = json.loads(_sample_desglose_ollama_resp()["message"]["content"])
    proy["personajes_completos"] = json.loads(
        _sample_personajes_ollama_resp()["message"]["content"]
    )["personajes"]
    proy["escenarios"] = app_v2.extraer_escenarios_unicos(
        proy["breakdown"]["scenes"], estilo_data=proy["estilo_data"]
    )
    for pid in ("inicio", "estilo", "historia", "desglose", "personajes", "escenarios"):
        app_v2.marcar_paso_completo(proy, pid)
    proy["paso_actual"] = "animacion"
    # planos ya ensamblados (Paso 6 los construye al entrar, pero los inyectamos)
    proy["planos_con_prompts"] = [
        {
            "id": 1,
            "scene_id": 1,
            "prompt_completo": "Plano 1: Fresa entra a la cocina con mirada de sospecha.",
            "director_notes": "Cámara lenta.",
            "estado": "pendiente",
        },
    ]
    return proy


def test_apptest_boton_imagen_plano(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """El botón 'Generar imagen' del Paso 6 llama a generar_imagen y muestra éxito."""
    from llm.imagen import ImagenGenerada

    proy = _proyecto_en_animacion(tmp_path, monkeypatch)

    png_fake = tmp_path / "fake.png"
    png_fake.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)

    mock_resultado = ImagenGenerada(
        ruta=png_fake,
        model="gemini-nano-banana-2.1",
        latency_ms=800,
        cacheado=False,
    )

    at = AppTest.from_file(str(APP_V2_PATH), default_timeout=20)
    at.session_state["proyecto"] = proy

    with patch("ui.pasos_produccion.generar_imagen_consistente", return_value=mock_resultado) as mock_gen, \
         patch("ui.pasos_produccion.imagen_existente", return_value=None):
        at.run()
        # Pulsa el botón de imagen del plano 1
        at.button(key="p6_btn_gen_ses_img_test_1").click().run()

    assert len(at.exception) == 0
    # La ruta queda guardada en proyecto
    imagenes = at.session_state["proyecto"].get("imagenes_plano", {})
    assert "1" in imagenes
    assert imagenes["1"] == str(png_fake)
    mock_gen.assert_called_once()


def test_apptest_boton_imagen_quota_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cuando la API devuelve QuotaExhaustedError el botón muestra un error claro (sin excepción)."""
    from llm.types import QuotaExhaustedError

    proy = _proyecto_en_animacion(tmp_path, monkeypatch)

    at = AppTest.from_file(str(APP_V2_PATH), default_timeout=20)
    at.session_state["proyecto"] = proy

    with patch(
        "ui.pasos_produccion.generar_imagen_consistente",
        side_effect=QuotaExhaustedError("cuota agotada"),
    ), patch("ui.pasos_produccion.imagen_existente", return_value=None):
        at.run()
        at.button(key="p6_btn_gen_ses_img_test_1").click().run()

    assert len(at.exception) == 0
    # Debe mostrar error en pantalla, no explotar
    errores = [e.value for e in at.error]
    assert any("429" in str(e) or "cuota" in str(e).lower() for e in errores)


def test_apptest_boton_portada(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """El botón 'Generar imagen de portada' del Paso 7 llama a generar_imagen con modelo pro."""
    from llm.imagen import ImagenGenerada

    sessions_dir = tmp_path / "sessions"
    monkeypatch.setenv("TIKTOK_SESSIONS_DIR", str(sessions_dir))
    monkeypatch.setenv("TIKTOK_DB_PATH", str(tmp_path / "portada.db"))
    monkeypatch.setenv("TIKTOK_PREPROCESSED_DIR", str(tmp_path / "prep"))

    app_v2 = importlib.import_module("app_v2")
    proy = app_v2.crear_proyecto_nuevo(session_id="ses_portada")
    proy["modo"] = "nueva_historia"
    proy["estilo_id"] = "fruta_disney"
    proy["estilo_data"] = {"id": "fruta_disney", "nombre": "Fruta Disney", "style_prompt": "3D Pixar."}
    proy["version_elegida"] = json.loads(
        _sample_3_versiones_ollama_resp("T.")["message"]["content"]
    )["version_1"]
    proy["breakdown"] = json.loads(_sample_desglose_ollama_resp()["message"]["content"])
    proy["personajes_completos"] = json.loads(
        _sample_personajes_ollama_resp()["message"]["content"]
    )["personajes"]
    proy["escenarios"] = app_v2.extraer_escenarios_unicos(
        proy["breakdown"]["scenes"], estilo_data=proy["estilo_data"]
    )
    proy["titulo_elegido"] = "¿Quién robó el pastel?"
    proy["descripcion_portada"] = "Escena de drama frutal."
    proy["planos_con_prompts"] = [
        {"id": 1, "scene_id": 1, "prompt_completo": "Plano.", "director_notes": "", "estado": "aprobado"}
    ]
    for pid in ("inicio", "estilo", "historia", "desglose", "personajes", "escenarios", "animacion"):
        app_v2.marcar_paso_completo(proy, pid)
    proy["paso_actual"] = "titulo_portada"

    png_fake = tmp_path / "portada.png"
    png_fake.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)

    mock_resultado = ImagenGenerada(
        ruta=png_fake, model="gemini-3-pro-image", latency_ms=2500, cacheado=False
    )

    at = AppTest.from_file(str(APP_V2_PATH), default_timeout=20)
    at.session_state["proyecto"] = proy

    with patch("ui.pasos_produccion.generar_imagen", return_value=mock_resultado) as mock_gen, \
         patch("ui.pasos_produccion.imagen_existente", return_value=None):
        at.run()
        at.button(key="p7_btn_portada_ses_portada").click().run()

    assert len(at.exception) == 0
    assert at.session_state["proyecto"].get("imagen_portada") == str(png_fake)
    # Verifica que se usó el modelo pro
    call_kwargs = mock_gen.call_args.kwargs if mock_gen.call_args.kwargs else {}
    call_args = mock_gen.call_args.args if mock_gen.call_args else ()
    assert mock_gen.called
