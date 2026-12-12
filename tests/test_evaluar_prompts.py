"""tests/test_evaluar_prompts.py -- Tests de regresión para scripts/evaluar_prompts.py (Fase 7).

Verifica:
- Las fichas sintéticas tienen el formato correcto (campos obligatorios).
- _cargar_fichas_csv devuelve fichas con la estructura esperada.
- _cargar_estilo devuelve algo con id, nombre y style_prompt.
- _imprimir_tabla no lanza excepciones con distintas entradas.
- El script arranca con --dry-run sin errores de importación.
"""
from __future__ import annotations

import importlib
import io
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))


def _import_script():
    """Importa evaluar_prompts sin ejecutar main()."""
    spec = importlib.util.spec_from_file_location(
        "evaluar_prompts", ROOT / "scripts" / "evaluar_prompts.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_fichas_sinteticas_tienen_campos_obligatorios():
    """Cada ficha sintética tiene los campos mínimos para build_historia_request."""
    mod = _import_script()
    campos = ["titulo_original", "tesis_central", "hook_categoria", "personajes", "planos", "estilo_id"]
    for ficha in mod.FICHAS_SINTETICAS:
        for campo in campos:
            assert campo in ficha, f"Ficha '{ficha.get('titulo_original')}' no tiene campo '{campo}'"


def test_fichas_sinteticas_son_cinco():
    """Hay exactamente 5 fichas sintéticas (una por estilo representativo)."""
    mod = _import_script()
    assert len(mod.FICHAS_SINTETICAS) == 5


def test_cargar_fichas_csv_devuelve_lista(tmp_path):
    """_cargar_fichas_csv devuelve lista vacía si el CSV no existe."""
    mod = _import_script()
    resultado = mod._cargar_fichas_csv(tmp_path / "no_existe.csv", 10)
    assert resultado == []


def test_cargar_fichas_csv_parsea_notas(tmp_path):
    """_cargar_fichas_csv parsea correctamente el campo notas."""
    csv_content = (
        "titulo_original,idioma_origen,fecha_ingesta,duracion_s,estilo,guion_completo,notas\n"
        "Test video,es-419,2026-01-01,60,DRAMA,Guion de prueba,"
        "hook:conflicto|tesis:La verdad siempre sale|elemento_viral:carta oculta\n"
    )
    csv_file = tmp_path / "test.csv"
    csv_file.write_text(csv_content, encoding="utf-8")

    mod = _import_script()
    fichas = mod._cargar_fichas_csv(csv_file, 5)
    assert len(fichas) == 1
    assert fichas[0]["tesis_central"] == "La verdad siempre sale"
    assert fichas[0]["hook_categoria"] == "conflicto"
    assert fichas[0]["mecanismo_original"] == "carta oculta"


def test_cargar_estilo_devuelve_dict_con_campos():
    """_cargar_estilo devuelve un dict con id, nombre y style_prompt."""
    mod = _import_script()
    estilo = mod._cargar_estilo("fruta_disney")
    assert "id" in estilo
    assert "nombre" in estilo
    assert "style_prompt" in estilo


def test_cargar_estilo_fallback_para_id_desconocido():
    """_cargar_estilo devuelve un dict válido para un id que no existe."""
    mod = _import_script()
    estilo = mod._cargar_estilo("estilo_que_no_existe_xyz")
    assert estilo["id"] == "estilo_que_no_existe_xyz"
    assert len(estilo["nombre"]) > 0


def test_imprimir_tabla_no_lanza_sin_variante(capsys):
    """_imprimir_tabla no lanza con filas sin variante."""
    mod = _import_script()
    filas = [
        {"titulo": "Test A", "estilo": "Drama", "score_actual": 3.5, "aprobado_actual": True},
        {"titulo": "Test B", "estilo": "Fruta", "score_actual": 2.1, "aprobado_actual": False},
    ]
    mod._imprimir_tabla(filas, umbral=3.0)
    out = capsys.readouterr().out
    assert "Test A" in out
    assert "Test B" in out
    assert "3.50" in out


def test_imprimir_tabla_no_lanza_con_variante(capsys):
    """_imprimir_tabla muestra delta cuando hay score_variante."""
    mod = _import_script()
    filas = [
        {"titulo": "Test A", "estilo": "Drama", "score_actual": 3.0, "aprobado_actual": True,
         "score_variante": 4.0},
    ]
    mod._imprimir_tabla(filas, umbral=3.0)
    out = capsys.readouterr().out
    assert "+1.00" in out


def test_imprimir_tabla_vacia_no_lanza(capsys):
    """_imprimir_tabla no lanza con lista vacía."""
    mod = _import_script()
    mod._imprimir_tabla([], umbral=3.0)
    out = capsys.readouterr().out
    assert "Sin resultados" in out


def test_dry_run_no_llama_al_llm(capsys):
    """_dry_run imprime prompts sin llamar al orquestador."""
    mod = _import_script()
    fichas = mod.FICHAS_SINTETICAS[:1]

    # Si _dry_run llama al LLM, lanzaría porque no hay claves. No debe lanzar.
    mod._dry_run(fichas, "historia")
    out = capsys.readouterr().out
    assert "CASO 1" in out
    assert "SISTEMA" in out


def test_evaluar_devuelve_score_cero_cuando_revisor_falla():
    """_evaluar devuelve score_prom=0 y aprobado=False si el revisor no responde.
    
    Nota: la lógica 'aprueba por defecto si falla' vive en revisar() (Fase 5),
    no en _evaluar(). _evaluar es el evaluador offline del script de comparación
    y registra el fallo explícitamente para que aparezca en la tabla.
    """
    mod = _import_script()
    with patch("llm.revisor._llamar_revisor", return_value=None):
        resultado = mod._evaluar("historia", {"version_1": {}, "version_2": {}, "version_3": {}}, {})
    assert resultado["score_prom"] == 0.0
    assert len(resultado["problemas"]) > 0


def test_evaluar_score_bajo_no_aprueba():
    """_evaluar devuelve aprobado=False con scores bajos."""
    mod = _import_script()
    rubrica_baja = {
        "scores": {"coherencia_tesis": 1, "concrecion": 2, "distincion": 1, "longitud_sinopsis": 1, "gancho_especifico": 1},
        "problemas": ["Genérico"],
        "instruccion": "Mejora la concreción.",
    }
    with patch("llm.revisor._llamar_revisor", return_value=rubrica_baja):
        resultado = mod._evaluar("historia", {"version_1": {}}, {})
    assert resultado["aprobado"] is False
    assert resultado["score_prom"] < 3.0
