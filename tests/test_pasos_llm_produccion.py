"""
tests/test_pasos_llm_produccion.py
Verifica que pasos_llm.py y produccion.py:
  1. Importan sin errores.
  2. No importan streamlit (son módulos de backend puro).
  3. Exportan todos los símbolos esperados.
  4. No generan imports circulares con app_v2.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

SRC = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(SRC))


# ---------------------------------------------------------------------------
# 1. Import sin errores
# ---------------------------------------------------------------------------
def test_pasos_llm_importa_sin_error():
    import pasos_llm  # noqa: F401


def test_produccion_importa_sin_error():
    import produccion  # noqa: F401


# ---------------------------------------------------------------------------
# 2. No importan streamlit
# ---------------------------------------------------------------------------
def _get_imported_names(filepath: Path) -> set[str]:
    tree = ast.parse(filepath.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                names.add(node.module.split(".")[0])
    return names


def test_pasos_llm_no_importa_streamlit():
    names = _get_imported_names(SRC / "pasos_llm.py")
    assert "streamlit" not in names, "pasos_llm.py no debe importar streamlit"


def test_produccion_no_importa_streamlit():
    names = _get_imported_names(SRC / "produccion.py")
    assert "streamlit" not in names, "produccion.py no debe importar streamlit"


# ---------------------------------------------------------------------------
# 3. Exportan todos los símbolos esperados
# ---------------------------------------------------------------------------
PASOS_LLM_SYMBOLS = [
    "SCHEMA_DESGLOSE", "_normalizar_desglose", "_construir_prompt_desglose",
    "generar_desglose_ollama", "revisar_desglose_ollama",
    "SCHEMA_PERSONAJES", "ensamblar_prompt_personaje", "_valor_a_texto",
    "_normalizar_personajes_resultado", "generar_personajes_ollama",
    "SCHEMA_ESCENARIOS_ENRIQUECIDOS", "enriquecer_escenarios_ollama",
    "extraer_escenarios_unicos",
]

PRODUCCION_SYMBOLS = [
    "SCHEMA_PROMPTS_ANIMACION", "enriquecer_prompts_animacion_ollama",
    "ensamblar_prompt_plano", "construir_planos_con_prompts",
    "SCHEMA_TITULOS", "generar_titulos_ollama",
    "generar_guion_md", "generar_zip_kit",
]


def test_pasos_llm_exporta_simbolos_esperados():
    import pasos_llm
    missing = [s for s in PASOS_LLM_SYMBOLS if not hasattr(pasos_llm, s)]
    assert not missing, f"pasos_llm.py le faltan: {missing}"


def test_produccion_exporta_simbolos_esperados():
    import produccion
    missing = [s for s in PRODUCCION_SYMBOLS if not hasattr(produccion, s)]
    assert not missing, f"produccion.py le faltan: {missing}"


# ---------------------------------------------------------------------------
# 4. app_v2 re-exporta los símbolos (compatibilidad con test_app_v2.py)
# ---------------------------------------------------------------------------
def test_app_v2_reexporta_pasos_llm():
    """Los tests existentes acceden a app_v2.SCHEMA_DESGLOSE, etc."""
    import importlib
    app_v2 = importlib.import_module("app_v2")
    for sym in PASOS_LLM_SYMBOLS + PRODUCCION_SYMBOLS:
        assert hasattr(app_v2, sym), f"app_v2 no re-exporta {sym}"


# ---------------------------------------------------------------------------
# 5. Ramas de _normalizar_desglose y _construir_prompt_desglose
#    que usan copy.deepcopy y DURACION_DEFAULT_S (NameError latentes cubertos)
# ---------------------------------------------------------------------------
def test_normalizar_desglose_sin_escenas_no_crashea():
    """
    _normalizar_desglose con scenes=[] no debe lanzar NameError por copy.
    La función debe devolver un dict con 'scenes' vacío y 'has_cta' booleano.
    """
    import pasos_llm

    raw = {
        "characters": [{"id": "p1", "name": "Ana"}],
        "scenes": [],
        "has_cta": False,
    }
    # version_elegida mínima para que no falle por campos faltantes
    version = {"personajes": [], "titulo_2": "T"}
    result = pasos_llm._normalizar_desglose(raw, version_elegida=version)
    assert isinstance(result, dict)
    assert "scenes" in result


def test_construir_prompt_desglose_sin_duracion_usa_default():
    """
    _construir_prompt_desglose con un proyecto sin 'duracion_s' debe
    usar DURACION_DEFAULT_S sin lanzar NameError.
    """
    import pasos_llm

    # La firma real es _construir_prompt_desglose(proyecto) -> list[dict]
    # Pasamos un proyecto sin 'duracion_s' para activar el fallback a DURACION_DEFAULT_S
    proyecto = {
        "genero": "Drama",
        "estilo": "Realista",
        "prompt_base": "Una historia",
        "version_elegida": {
            "sinopsis": "Sinopsis breve",
            "personajes": [{"id": "p1", "nombre": "Ana", "descripcion_completa": "Protagonista"}],
            "titulo_2": "Título",
        },
        # sin 'duracion_s' intencionalmente
    }
    messages = pasos_llm._construir_prompt_desglose(proyecto)
    assert isinstance(messages, list)
    assert len(messages) > 0
