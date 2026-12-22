"""Conftest hermético: la suite corre sin claves, sin Ollama y sin faster_whisper.

Se ejecuta en la colección, antes de importar los módulos de src, así los
proveedores leen un entorno sin credenciales y nadie puede gastar cuota ni
tocar la red desde un test.
"""
from __future__ import annotations

import os
import sys
import time
import types

import pytest

# src/ al path antes que nada: pytest_configure importa módulos del proyecto.
_SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

# 1) Sin claves de API: los proveedores deben reportarse como no disponibles
#    y el orquestador caer a sus rutas de error/templateadas.
for _clave in (
    "GEMINI_API_KEY",
    "GROQ_API_KEY",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "R2_ENDPOINT",
    "R2_ACCESS_KEY",
    "R2_SECRET_KEY",
    "R2_BUCKET",
    "TURSO_URL",
    "TURSO_DATABASE_URL",
    "TURSO_AUTH_TOKEN",
    "TURSO_TOKEN",
):
    os.environ.pop(_clave, None)


def _stub_ollama() -> types.ModuleType:
    """Módulo ollama de relleno: cualquier llamada real falla rápido y local."""
    modulo = types.ModuleType("ollama")

    class _LlamadaHermetica(RuntimeError):
        pass

    def _prohibido(*_args, **_kwargs):
        raise _LlamadaHermetica(
            "test hermético: llamada real a Ollama bloqueada; mockea ollama.chat"
        )

    modulo.chat = _prohibido
    modulo.embeddings = _prohibido
    modulo.embed = _prohibido
    sys.modules["ollama"] = modulo
    return modulo


def _stub_faster_whisper() -> types.ModuleType:
    """faster_whisper de relleno para importar test_integration sin el paquete."""
    modulo = types.ModuleType("faster_whisper")

    class WhisperModel:  # noqa: D101 - marcador para patch()
        def __init__(self, *_a, **_k):
            raise RuntimeError("test hermético: faster_whisper no instalado")

    modulo.WhisperModel = WhisperModel
    sys.modules["faster_whisper"] = modulo
    return modulo


def _asegurar_modulo(nombre: str, fabricar) -> None:
    import importlib.util

    if importlib.util.find_spec(nombre) is None:
        fabricar()


_asegurar_modulo("ollama", _stub_ollama)
_asegurar_modulo("faster_whisper", _stub_faster_whisper)


# ---------------------------------------------------------------------------
# Aislamiento del orquestador: sin esperas de cuota ni breakers heredados
# ---------------------------------------------------------------------------
def pytest_configure(config):  # noqa: A002 - nombre fijo de pytest
    try:
        import llm.config as _cfg
        import llm.orchestrator as _orch

        # Fase 7: Gemini, DeepSeek, Cohere, Ollama (sin Groq ni OpenRouter)
        _cfg.RATE_LIMITS = {
            nombre: {"tokens_per_min": 0, "requests_per_min": 0}
            for nombre in ("gemini", "deepseek", "cohere", "ollama")
        }
        _cfg.PASO_PRESUPUESTO_S = 600
        # load_dotenv ya reintrodujo claves reales en os.environ: se neutralizan
        # también en los valores capturados por el módulo, para que ningún
        # proveedor ni _llamar_groq pueda salir a la red desde un test.
        _cfg.GEMINI_API_KEY = ""
        _cfg.DEEPSEEK_API_KEY = ""
        _cfg.COHERE_API_KEY = ""
        for _clave in ("GEMINI_API_KEY", "DEEPSEEK_API_KEY", "COHERE_API_KEY"):
            os.environ.pop(_clave, None)
        _orch._TOKEN_BUCKET.clear()
        _orch._BREAKER_OPEN_UNTIL.clear()
    except Exception:  # noqa: BLE001 - src puede no estar importable aún
        pass
    # Ollama "disponible" sin red: los tests parchean ollama.chat/embeddings.
    try:
        import ollama_client as _oc

        _oc._ollama_disponible = True
        _oc._ollama_ultima_comprobacion = time.monotonic() + 3600.0
    except Exception:  # noqa: BLE001
        pass
    # Sesiones siempre locales en tests: sin R2/Turso aunque haya .env real.
    try:
        import storage as _st

        _st.is_cloud_mode = lambda: False  # type: ignore[assignment]
    except Exception:  # noqa: BLE001
        pass


@pytest.fixture(autouse=True)
def _redirigir_telemetria(tmp_path, monkeypatch):
    """Redirige llm_telemetry.jsonl a tmp_path para no ensuciar logs/ en tests."""
    try:
        import llm.config as _cfg
        # Redirigir a un archivo en tmp_path en lugar de logs/
        _telem_path = tmp_path / "llm_telemetry.jsonl"
        monkeypatch.setattr(_cfg, "TELEMETRY_PATH", _telem_path)
    except Exception:  # noqa: BLE001
        pass


@pytest.fixture
def sin_proveedores_llm(monkeypatch):
    """Desactiva todos los proveedores LLM para tests que requieren aislamiento total."""
    try:
        import llm.config as _cfg
        monkeypatch.setattr(_cfg, "GROQ_API_KEY", "")
        monkeypatch.setattr(_cfg, "GEMINI_API_KEY", "")
        monkeypatch.setattr(_cfg, "OPENROUTER_API_KEY", "")
        monkeypatch.setattr(_cfg, "COHERE_API_KEY", "")
    except Exception:  # noqa: BLE001
        pass


@pytest.fixture(autouse=True)
def _ollama_cache_verde():
    """Deja la disponibilidad de Ollama cacheada en True tras cada test.

    Los tests de disponibilidad parchean ollama.list y llaman a
    reset_disponibilidad(); eso deja el caché en None y el siguiente test
    haría un ping real a la red. Este fixture restaura el caché verde para
    que la suite siga hermética sin tocar la función real.
    """
    yield
    try:
        import ollama_client as _oc

        _oc._ollama_disponible = True
        _oc._ollama_ultima_comprobacion = time.monotonic() + 3600.0
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# Fase 4 - Aislamiento de tests: BD temporal y mocks LLM con golden files
# ---------------------------------------------------------------------------
@pytest.fixture
def db_isolated(tmp_path, monkeypatch):
    """
    Base de datos SQLite temporal para tests.
    Se crea antes de cada test, se destruye después.
    
    Example:
        def test_crear_proyecto(db_isolated):
            from historia import crear_proyecto_nuevo
            proyecto = crear_proyecto_nuevo(...)
            # BD está aislada, no afecta otros tests
    """
    import sqlite3
    from pathlib import Path
    
    # Crear BD temporal
    db_path = tmp_path / "test.db"
    
    # Cargar schema
    schema_path = Path(_SRC) / "db_schema.sql"
    if schema_path.exists():
        conn = sqlite3.connect(str(db_path))
        conn.executescript(schema_path.read_text(encoding="utf-8"))
        conn.commit()
        conn.close()
    
    # Monkeypatch para que db_cloud use esta BD
    try:
        import db_cloud
        original_get_conn = db_cloud.get_conn
        
        def _get_test_conn():
            return sqlite3.connect(str(db_path))
        
        monkeypatch.setattr(db_cloud, "get_conn", _get_test_conn)
    except Exception:  # noqa: BLE001
        pass
    
    yield db_path
    
    # Cleanup: cerrar conexiones y eliminar archivo
    if db_path.exists():
        try:
            db_path.unlink()
        except Exception:  # noqa: BLE001
            pass


@pytest.fixture
def mock_llm_call(monkeypatch, request):
    """
    Mockea llamadas a llm.orchestrator.call para evitar llamadas reales.
    Devuelve respuestas desde golden files en tests/golden/
    
    Example:
        def test_generar_ficha(mock_llm_call):
            from pasos_llm import generar_ficha_completa
            ficha = generar_ficha_completa(...)
            # LLM calls son mockeadas, no gastan cuota
    """
    import json
    import hashlib
    from pathlib import Path
    from llm.types import LLMResponse
    
    golden_dir = Path(__file__).parent / "golden"
    
    # Contador de llamadas para tests que verifican cuántas veces se llamó
    call_count = {"count": 0}
    
    def _mock_call(step: str, request_obj, **kwargs):
        """Mock de orchestrator.call que busca golden files."""
        call_count["count"] += 1
        
        # Intentar cargar golden file por nombre de paso
        golden_file = golden_dir / f"{step}.json"
        
        if not golden_file.exists():
            # Fallback: buscar por hash del prompt si está disponible
            if hasattr(request_obj, "prompt"):
                prompt_hash = hashlib.md5(request_obj.prompt.encode()).hexdigest()[:8]
                golden_file = golden_dir / f"llm_{prompt_hash}.json"
        
        if golden_file.exists():
            try:
                data = json.loads(golden_file.read_text(encoding="utf-8"))
                return LLMResponse(
                    text=data.get("text", "{}"),
                    parsed_json=data.get("parsed_json", {}),
                    provider=data.get("provider", "mocked"),
                    model=data.get("model", "test-model"),
                    tokens_in=data.get("tokens_in", 100),
                    tokens_out=data.get("tokens_out", 50),
                    latency_ms=data.get("latency_ms", 10)
                )
            except Exception:  # noqa: BLE001
                pass
        
        # Fallback: respuesta genérica
        return LLMResponse(
            text='{"result": "mocked"}',
            parsed_json={"result": "mocked", "step": step},
            provider="mocked",
            model="test-model",
            tokens_in=100,
            tokens_out=50,
            latency_ms=10
        )
    
    # Monkeypatch orchestrator.call
    try:
        from llm import orchestrator
        monkeypatch.setattr(orchestrator, "call", _mock_call)
    except Exception:  # noqa: BLE001
        pass
    
    # Exponer contador para tests que lo necesiten
    request.node.llm_call_count = call_count
    
    yield call_count
    
    # Cleanup: resetear breakers por si el mock dejó estado
    try:
        from llm import orchestrator
        orchestrator._BREAKER_OPEN_UNTIL.clear()
    except Exception:  # noqa: BLE001
        pass

