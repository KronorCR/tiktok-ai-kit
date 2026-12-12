"""
Golden tests para build_historia_request y build_personajes_request.

Capturan el texto exacto de los prompts del sistema y del usuario para los
3 estilos de referencia (animales_marinos, piedra_preciosa, pelicula_realista).

Si un cambio futuro altera estos prompts de forma no intencional, el test falla
y muestra exactamente qué parte cambió. Para un cambio intencional:
  1. Ejecuta con GOLDEN_REGENERAR=1 para sobreescribir los archivos de referencia.
  2. Revisa el diff con `git diff tests/golden/build_request/`.
  3. Commitea los nuevos goldens junto al código.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))

from llm.steps import build_historia_request, build_personajes_request  # noqa: E402

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

GOLDEN_DIR = pathlib.Path(__file__).parent / "golden" / "build_request"
REGENERAR = os.getenv("GOLDEN_REGENERAR", "0") == "1"

# Mapa clave_interna -> nombre en el catálogo (con tildes y mayúsculas)
NOMBRES = {
    "animales_marinos": "Animales marinos",
    "piedra_preciosa": "Piedra preciosa",
    "pelicula_realista": "Película realista",
}

# Entrada fija (idéntica a la usada para generar los goldens)
FICHA = {
    "tesis_central": "La amistad vence al miedo",
    "hook_texto": "Nunca pensé que eso pasaría",
    "hook_categoria": "conflicto",
    "arco_emocional": "De la duda al coraje",
    "mecanismo_original": "Carta de disculpa",
    "regla_original": "El primero en llegar decide",
    "personajes": [
        {
            "id": "P1",
            "nombre": "Mateo",
            "rol": "protagonista",
            "descripcion_visual": "naranja sonriente con sombrero",
        },
        {
            "id": "P2",
            "nombre": "Luna",
            "rol": "secundario",
            "descripcion_visual": "estrella de mar azul",
        },
    ],
    "planos": [
        {"inicio": "0:00", "fin": "0:05", "accion": "Mateo encuentra la carta"},
        {"inicio": "0:05", "fin": "0:12", "accion": "Luna aparece sorprendida"},
    ],
}

PROYECTO_PERSONAJES = {
    "ficha_maestra": FICHA,
    "version_elegida": {
        "tesis_central": FICHA["tesis_central"],
        "personajes": FICHA["personajes"],
    },
    "breakdown": {
        "characters": FICHA["personajes"],
        "scenes": [
            {"id": 1, "titulo": "Inicio", "action": "Mateo encuentra la carta"},
            {"id": 2, "titulo": "Giro", "action": "Luna aparece sorprendida"},
        ],
    },
    "idioma": "es-419",
}


def _cargar_catalogo() -> dict:
    """Devuelve dict nombre_estilo -> pack desde estilos_catalogo.json."""
    ruta = pathlib.Path(__file__).parent.parent / "data" / "estilos_catalogo.json"
    with open(ruta, encoding="utf-8") as f:
        raw = json.load(f)
    cat: dict = {}
    for categoria in raw:
        for estilo in categoria.get("estilos", []):
            cat[estilo["nombre"]] = estilo
    return cat


CAT = _cargar_catalogo()


def _golden(nombre_archivo: str) -> str:
    return (GOLDEN_DIR / nombre_archivo).read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Parámetros de test
# ---------------------------------------------------------------------------

ESTILOS = list(NOMBRES.keys())  # ["animales_marinos", "piedra_preciosa", "pelicula_realista"]


# ---------------------------------------------------------------------------
# Tests de historia
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("estilo_key", ESTILOS)
def test_golden_historia_system(estilo_key: str) -> None:
    """El system de build_historia_request no cambió para este estilo."""
    nombre = NOMBRES[estilo_key]
    estilo_data = CAT[nombre]
    req = build_historia_request(FICHA, estilo_data, [], "nueva_historia")

    golden_path = GOLDEN_DIR / f"historia__{estilo_key}__system.txt"
    if REGENERAR:
        golden_path.write_text(req.system, encoding="utf-8")
        pytest.skip("Golden regenerado")

    esperado = golden_path.read_text(encoding="utf-8")
    assert req.system == esperado, (
        f"[historia system · {estilo_key}]\n"
        f"Actual (primeros 400 chars):\n{req.system[:400]}\n\n"
        f"Esperado (primeros 400 chars):\n{esperado[:400]}"
    )


@pytest.mark.parametrize("estilo_key", ESTILOS)
def test_golden_historia_user(estilo_key: str) -> None:
    """El user de build_historia_request no cambió para este estilo."""
    nombre = NOMBRES[estilo_key]
    estilo_data = CAT[nombre]
    req = build_historia_request(FICHA, estilo_data, [], "nueva_historia")

    golden_path = GOLDEN_DIR / f"historia__{estilo_key}__user.txt"
    if REGENERAR:
        golden_path.write_text(req.prompt, encoding="utf-8")
        pytest.skip("Golden regenerado")

    esperado = golden_path.read_text(encoding="utf-8")
    assert req.prompt == esperado, (
        f"[historia user · {estilo_key}]\n"
        f"Actual (primeros 400 chars):\n{req.prompt[:400]}\n\n"
        f"Esperado (primeros 400 chars):\n{esperado[:400]}"
    )


# ---------------------------------------------------------------------------
# Tests de personajes
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("estilo_key", ESTILOS)
def test_golden_personajes_system(estilo_key: str) -> None:
    """El system de build_personajes_request no cambió para este estilo."""
    nombre = NOMBRES[estilo_key]
    estilo_data = CAT[nombre]
    proyecto = dict(PROYECTO_PERSONAJES, estilo_data=estilo_data)
    req = build_personajes_request(proyecto)

    golden_path = GOLDEN_DIR / f"personajes__{estilo_key}__system.txt"
    if REGENERAR:
        golden_path.write_text(req.system, encoding="utf-8")
        pytest.skip("Golden regenerado")

    esperado = golden_path.read_text(encoding="utf-8")
    assert req.system == esperado, (
        f"[personajes system · {estilo_key}]\n"
        f"Actual (primeros 400 chars):\n{req.system[:400]}\n\n"
        f"Esperado (primeros 400 chars):\n{esperado[:400]}"
    )


@pytest.mark.parametrize("estilo_key", ESTILOS)
def test_golden_personajes_user(estilo_key: str) -> None:
    """El user de build_personajes_request no cambió para este estilo."""
    nombre = NOMBRES[estilo_key]
    estilo_data = CAT[nombre]
    proyecto = dict(PROYECTO_PERSONAJES, estilo_data=estilo_data)
    req = build_personajes_request(proyecto)

    golden_path = GOLDEN_DIR / f"personajes__{estilo_key}__user.txt"
    if REGENERAR:
        golden_path.write_text(req.prompt, encoding="utf-8")
        pytest.skip("Golden regenerado")

    esperado = golden_path.read_text(encoding="utf-8")
    assert req.prompt == esperado, (
        f"[personajes user · {estilo_key}]\n"
        f"Actual (primeros 400 chars):\n{req.prompt[:400]}\n\n"
        f"Esperado (primeros 400 chars):\n{esperado[:400]}"
    )


# ---------------------------------------------------------------------------
# Test de no-regresión: texto de gemas no contamina estilos no-gema
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "estilo_key,campo",
    [
        ("animales_marinos", "system"),
        ("pelicula_realista", "system"),
    ],
)
def test_historia_no_contiene_texto_gemas(estilo_key: str, campo: str) -> None:
    """El system del prompt de historia no tiene texto de gemas para estilos no-gema."""
    nombre = NOMBRES[estilo_key]
    estilo_data = CAT[nombre]
    req = build_historia_request(FICHA, estilo_data, [], "nueva_historia")
    texto = req.system if campo == "system" else req.prompt
    for termino in ("gemstone", "faceted gemstone", "Every surface that is not clothing"):
        assert termino not in texto, (
            f"[{estilo_key}] El system del prompt de historia contiene '{termino}' "
            f"(texto de gemas en estilo no-gema)"
        )


@pytest.mark.parametrize(
    "estilo_key",
    ["animales_marinos", "pelicula_realista"],
)
def test_personajes_no_contiene_texto_gemas(estilo_key: str) -> None:
    """El system del prompt de personajes no tiene texto de gemas para estilos no-gema."""
    nombre = NOMBRES[estilo_key]
    estilo_data = CAT[nombre]
    proyecto = dict(PROYECTO_PERSONAJES, estilo_data=estilo_data)
    req = build_personajes_request(proyecto)
    for termino in ("gemstone", "faceted gemstone", "crystal"):
        assert termino not in req.system, (
            f"[{estilo_key}] El system del prompt de personajes contiene '{termino}' "
            f"(texto de gemas en estilo no-gema)"
        )
