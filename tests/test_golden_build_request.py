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

from llm.steps import build_historia_request, build_personajes_request, _negative_rules_lineas  # noqa: E402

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


# ---------------------------------------------------------------------------
# Golden tests para nueva_historia (ficha sin video real)
# ---------------------------------------------------------------------------

from llm.steps import build_desglose_request  # noqa: E402  (import al final para no romper orden)

# Ficha que representa exactamente lo que genera generar_ficha_desde_idea:
# sin planos de video real, con hook_apertura propio y personajes con especie.
FICHA_IDEA = {
    "idioma": "es-419",
    "duracion_s": 60,
    "total_planos": 7,
    "tesis_central": "Un pez descubre que la confianza se gana bajo el agua",
    "arco_emocional": "Desconfianza → confirmación → alianza inesperada",
    "mecanismo": "Un paquete sellado bajo el coral",
    "regla_central": "Los peces no hablan entre bancos rivales",
    "hook_texto": "¿Por qué mi vecino nunca duerme?",
    "hook_apertura": "¿Por qué mi vecino nunca duerme?",
    "hook_categoria": "pregunta_retorica",
    "cta_texto": "Sígueme para la siguiente parte",
    "personajes": [
        {
            "id": "P1",
            "nombre": "Nemo",
            "especie": "pez payaso",
            "tipo": "pez payaso",
            "rol": "protagonista",
            "descripcion_visual": "Pez naranja con rayas blancas, ojos grandes y expresivos",
        },
        {
            "id": "P2",
            "nombre": "Sombra",
            "especie": "pez linterna",
            "tipo": "pez linterna",
            "rol": "antagonista",
            "descripcion_visual": "Pez oscuro con luz bioluminiscente en la frente",
        },
    ],
    "audio_timeline": [],
    "planos": [
        {"orden": 1, "inicio": 0.0, "fin": 6.0, "accion": "Nemo ve luz extraña en el coral del vecino", "duracion_s": 6},
        {"orden": 2, "inicio": 6.0, "fin": 14.0, "accion": "Nemo sigue a Sombra hasta una cueva", "duracion_s": 8},
        {"orden": 3, "inicio": 14.0, "fin": 20.0, "accion": "Descubre el paquete sellado", "duracion_s": 6},
        {"orden": 4, "inicio": 20.0, "fin": 24.0, "accion": "Sombra lo atrapa", "duracion_s": 4},
        {"orden": 5, "inicio": 24.0, "fin": 32.0, "accion": "Revelan que son del mismo equipo", "duracion_s": 8},
        {"orden": 6, "inicio": 32.0, "fin": 38.0, "accion": "Alianza sellada con el paquete", "duracion_s": 6},
        {"orden": 7, "inicio": 38.0, "fin": 60.0, "accion": "Cliffhanger: tercera sombra en el fondo", "duracion_s": 6},
    ],
    "_generada_desde_idea": True,
}

VERSION_ELEGIDA_IDEA = {
    "titulo": "El pez espía",
    "angulo": "Thriller submarin",
    "sinopsis": (
        "Nemo descubre que su vecino nunca duerme y lo sigue hasta una cueva donde "
        "encuentra un paquete sellado. Sombra lo atrapa, pero revelan que ambos trabajan "
        "para el mismo equipo secreto. Sellan una alianza. Una tercera sombra aparece."
    ),
    "tesis_central": "Un pez descubre que la confianza se gana bajo el agua",
    "hook_categoria": "pregunta_retorica",
    "hook_apertura": "¿Por qué mi vecino nunca duerme?",
    "gancho_final": "Una tercera sombra aparece en el fondo del arrecife",
    "personajes": FICHA_IDEA["personajes"],
}

PROYECTO_DESGLOSE_IDEA = {
    "modo": "nueva_historia",
    "version_elegida": VERSION_ELEGIDA_IDEA,
    "ficha_maestra": FICHA_IDEA,
    "estilo_data": CAT["Animales marinos"],
    "duracion_s": 60,
    "idioma": "es-419",
}

ESTILOS_IDEA = ["animales_marinos"]  # un estilo representativo es suficiente para golden


@pytest.mark.parametrize("estilo_key", ESTILOS_IDEA)
def test_golden_historia_nueva_historia_system(estilo_key: str) -> None:
    """System de build_historia_request en nueva_historia con ficha-idea."""
    nombre = NOMBRES[estilo_key]
    estilo_data = CAT[nombre]
    req = build_historia_request(FICHA_IDEA, estilo_data, [], "nueva_historia")

    golden_path = GOLDEN_DIR / f"historia_nueva_historia__{estilo_key}__system.txt"
    if REGENERAR:
        golden_path.write_text(req.system, encoding="utf-8")
        pytest.skip("Golden regenerado")

    esperado = golden_path.read_text(encoding="utf-8")
    assert req.system == esperado, (
        f"[historia nueva_historia system · {estilo_key}]\n"
        f"Actual:\n{req.system[:600]}\n\nEsperado:\n{esperado[:600]}"
    )


@pytest.mark.parametrize("estilo_key", ESTILOS_IDEA)
def test_golden_historia_nueva_historia_user(estilo_key: str) -> None:
    """User de build_historia_request en nueva_historia con ficha-idea."""
    nombre = NOMBRES[estilo_key]
    estilo_data = CAT[nombre]
    req = build_historia_request(FICHA_IDEA, estilo_data, [], "nueva_historia")

    golden_path = GOLDEN_DIR / f"historia_nueva_historia__{estilo_key}__user.txt"
    if REGENERAR:
        golden_path.write_text(req.prompt, encoding="utf-8")
        pytest.skip("Golden regenerado")

    esperado = golden_path.read_text(encoding="utf-8")
    assert req.prompt == esperado, (
        f"[historia nueva_historia user · {estilo_key}]\n"
        f"Actual:\n{req.prompt[:600]}\n\nEsperado:\n{esperado[:600]}"
    )


@pytest.mark.parametrize("estilo_key", ESTILOS_IDEA)
def test_golden_desglose_nueva_historia_system(estilo_key: str) -> None:
    """System de build_desglose_request en nueva_historia no menciona 'video original'."""
    nombre = NOMBRES[estilo_key]
    proyecto = dict(PROYECTO_DESGLOSE_IDEA, estilo_data=CAT[nombre])
    req = build_desglose_request(proyecto)

    golden_path = GOLDEN_DIR / f"desglose_nueva_historia__{estilo_key}__system.txt"
    if REGENERAR:
        golden_path.write_text(req.system, encoding="utf-8")
        pytest.skip("Golden regenerado")

    esperado = golden_path.read_text(encoding="utf-8")
    assert req.system == esperado, (
        f"[desglose nueva_historia system · {estilo_key}]\n"
        f"Actual:\n{req.system[:600]}\n\nEsperado:\n{esperado[:600]}"
    )


@pytest.mark.parametrize("estilo_key", ESTILOS_IDEA)
def test_golden_desglose_nueva_historia_user(estilo_key: str) -> None:
    """User de build_desglose_request en nueva_historia usa hook_apertura y beats."""
    nombre = NOMBRES[estilo_key]
    proyecto = dict(PROYECTO_DESGLOSE_IDEA, estilo_data=CAT[nombre])
    req = build_desglose_request(proyecto)

    golden_path = GOLDEN_DIR / f"desglose_nueva_historia__{estilo_key}__user.txt"
    if REGENERAR:
        golden_path.write_text(req.prompt, encoding="utf-8")
        pytest.skip("Golden regenerado")

    esperado = golden_path.read_text(encoding="utf-8")
    assert req.prompt == esperado, (
        f"[desglose nueva_historia user · {estilo_key}]\n"
        f"Actual:\n{req.prompt[:600]}\n\nEsperado:\n{esperado[:600]}"
    )


# ---------------------------------------------------------------------------
# Tests de propiedad: invariantes del prompt nueva_historia (no dependen de golden)
# ---------------------------------------------------------------------------

def test_historia_nueva_historia_no_menciona_video_base() -> None:
    """El system de historia en nueva_historia no dice 'datos del video original'."""
    estilo_data = CAT["Animales marinos"]
    req = build_historia_request(FICHA_IDEA, estilo_data, [], "nueva_historia")
    # Estas frases son propias del modo remake; no deben aparecer en nueva_historia
    for frase in ("datos del video original", "conserva la secuencia"):
        assert frase not in req.system, f"Frase de modo remake en system nueva_historia: '{frase}'"


def test_desglose_nueva_historia_no_menciona_video_original() -> None:
    """El system+user del desglose en nueva_historia no dicen 'video original' ni 'copia exactos'."""
    proyecto = dict(PROYECTO_DESGLOSE_IDEA)
    req = build_desglose_request(proyecto)
    texto = req.system + req.prompt
    for frase in ("video original", "copia exactos", "Planos del video original",
                  "Diálogos originales"):
        assert frase not in texto, f"Frase de modo video en nueva_historia: '{frase}'"


def test_desglose_nueva_historia_usa_hook_apertura() -> None:
    """La línea de hook del desglose usa hook_apertura, no gancho_final."""
    proyecto = dict(PROYECTO_DESGLOSE_IDEA)
    req = build_desglose_request(proyecto)
    # La línea "Hook de apertura (usa este...)" debe contener hook_apertura
    linea_hook = [l for l in req.prompt.splitlines() if "Hook de apertura" in l]
    assert linea_hook, "No se encontró la línea 'Hook de apertura' en el prompt de desglose"
    assert "¿Por qué mi vecino nunca duerme?" in linea_hook[0], \
        f"El hook_apertura no está en la línea de hook: {linea_hook[0]}"


def test_desglose_nueva_historia_usa_beats_como_guia() -> None:
    """Si hay planos en la ficha expandida, el user los incluye como beats de guía."""
    proyecto = dict(PROYECTO_DESGLOSE_IDEA)
    req = build_desglose_request(proyecto)
    # Uno de los textos de los beats debe aparecer en el prompt
    assert "Nemo ve luz extraña" in req.prompt, \
        "Los beats de la ficha expandida no aparecen en el prompt de desglose"



# ---------------------------------------------------------------------------
# Tests de regresion: segunda_parte
# ---------------------------------------------------------------------------

PROYECTO_DESGLOSE_SEGUNDA_PARTE: dict = {
    "modo": "segunda_parte",
    "duracion_s": 60,
    "idioma": "es-419",
    "estilo_data": {"nombre": "Animales marinos", "style_prompt": "underwater CGI"},
    "version_elegida": {
        "id": 1,
        "titulo": "El oceano responde",
        "angulo": "continuacion directa",
        "sinopsis": "Nemo regresa al arrecife y descubre que el coral ha cambiado de color durante la noche.",
        "tesis_central": "La confianza se gana bajo el agua",
        "gancho_final": "El coral se apaga y una sombra enorme aparece desde las profundidades",
        "hook_apertura": "Algo cambio mientras dormias",
        "hook_categoria": "conflicto",
        "personajes": [{"id": "P1", "nombre": "Nemo", "rol": "protagonista", "rasgo_visual": "pez payaso curioso", "descripcion_completa": "pez payaso", "especie": "pez payaso"}],
    },
    "ficha_maestra": {
        "tesis_central": "La confianza se gana bajo el agua",
        "hook_texto": "Hook de apertura original del video anterior",
        "hook_categoria": "conflicto",
        "planos": [
            {"id": 1, "inicio": "0:00", "fin": "0:06", "accion": "Nemo nada hacia el arrecife", "encuadre": "plano general"},
            {"id": 2, "inicio": "0:06", "fin": "0:12", "accion": "Nemo ve el coral brillando", "encuadre": "plano medio"},
            {"id": 3, "inicio": "0:12", "fin": "0:18", "accion": "Nemo se acerca con cautela", "encuadre": "primer plano"},
            {"id": 4, "inicio": "0:18", "fin": "0:24", "accion": "El coral cambia de color", "encuadre": "detalle"},
            {"id": 5, "inicio": "0:24", "fin": "0:30", "accion": "Una sombra aparece en las profundidades", "encuadre": "contrapicado"},
        ],
        "estructura_narrativa": {
            "planteamiento": "Nemo descubre el cambio en el arrecife",
            "remate": "La sombra revela ser una criatura nunca vista que custodia el coral",
        },
        "personajes": [{"id": "P1", "nombre": "Nemo", "rol": "protagonista", "descripcion_visual": "pez payaso curioso", "especie_o_tipo": "pez payaso"}],
        "audio_timeline": [],
    },
}


def test_desglose_segunda_parte_no_copia_planos_originales() -> None:
    """El desglose de segunda_parte no dice 'copia los textos exactos' ni 'Planos del video original'."""
    req = build_desglose_request(dict(PROYECTO_DESGLOSE_SEGUNDA_PARTE))
    texto = req.system + req.prompt
    for frase in ("copia los textos exactos", "Planos del video original", "Diálogos originales"):
        assert frase not in texto, f"Frase de remake en segunda_parte: '{frase}'"


def test_desglose_segunda_parte_incluye_bloque_ya_ocurrio() -> None:
    """El system del desglose en segunda_parte incluye el bloque 'ESTO YA PASO'."""
    req = build_desglose_request(dict(PROYECTO_DESGLOSE_SEGUNDA_PARTE))
    assert "ESTO YA" in req.system, "Falta el bloque 'ESTO YA PASO' en segunda_parte"
    # Debe incluir el remate del video anterior
    assert "custodia el coral" in req.system, "El remate del video anterior no aparece en el system"


def test_desglose_segunda_parte_usa_hook_apertura_como_hook() -> None:
    """En segunda_parte, el hook de apertura de la version elegida (hook_apertura) tiene prioridad
    sobre gancho_final para abrir la parte 2."""
    req = build_desglose_request(dict(PROYECTO_DESGLOSE_SEGUNDA_PARTE))
    linea_hook = [l for l in req.prompt.splitlines() if "Hook de apertura" in l]
    assert linea_hook, "No se encontro la linea 'Hook de apertura' en el prompt"
    assert "Algo cambio mientras dormias" in linea_hook[0], \
        f"hook_apertura no es el hook en segunda_parte: {linea_hook[0]}"


def test_desglose_segunda_parte_num_escenas_desde_duracion() -> None:
    """En segunda_parte, el numero de escenas se calcula desde duracion_s, no desde planos."""
    # 60s // 6 = 10 escenas; los 5 planos del video anterior no deben contar
    req = build_desglose_request(dict(PROYECTO_DESGLOSE_SEGUNDA_PARTE))
    assert "Número de escenas: 10" in req.system, \
        f"Numero de escenas incorrecto en segunda_parte (esperado 10 desde duracion): {req.system[:300]}"


# ---------------------------------------------------------------------------
# Tests de regresion: historia segunda_parte
# ---------------------------------------------------------------------------

_FICHA_SEGUNDA_PARTE: dict = {
    "tesis_central": "La confianza se gana bajo el agua",
    "hook_texto": "Hook de apertura original del video",
    "hook_categoria": "conflicto",
    "arco_emocional": "miedo -> decision -> confianza",
    "mecanismo_original": "la luz del coral",
    "regla_original": "quien controla la luz controla el arrecife",
    "planos": [
        {"id": 1, "inicio": "0:00", "fin": "0:06", "accion": "Nemo nada hacia el arrecife al amanecer", "encuadre": "plano general"},
        {"id": 2, "inicio": "0:06", "fin": "0:12", "accion": "Nemo ve el coral brillando", "encuadre": "plano medio"},
        {"id": 3, "inicio": "0:12", "fin": "0:18", "accion": "Nemo se acerca con cautela", "encuadre": "primer plano"},
        {"id": 4, "inicio": "0:18", "fin": "0:24", "accion": "El coral cambia de color abruptamente", "encuadre": "detalle"},
        {"id": 5, "inicio": "0:24", "fin": "0:30", "accion": "Una sombra enorme aparece desde las profundidades", "encuadre": "contrapicado"},
        {"id": 6, "inicio": "0:30", "fin": "0:36", "accion": "Nemo reconoce la silueta de una ballena antigua", "encuadre": "plano general"},
    ],
    "estructura_narrativa": {
        "planteamiento": "Nemo llega al arrecife y nota algo extrano",
        "remate": "La ballena antigua resulta ser la guardiana del coral que Nemo buscaba",
    },
    "gancho_final": "La ballena abre los ojos y Nemo ve su propio reflejo en ellos",
    "personajes": [
        {"id": "P1", "nombre": "Nemo", "rol": "protagonista", "descripcion_visual": "pez payaso curioso con aleta izquierda pequenya"},
        {"id": "P2", "nombre": "Ballena", "rol": "antagonista", "descripcion_visual": "ballena azul antigua con cicatrices de coral"},
    ],
}

_ESTILO_SEGUNDA_PARTE = {"nombre": "Animales marinos", "style_prompt": "underwater CGI vivid"}


def test_historia_segunda_parte_no_dice_video_original() -> None:
    """El system de segunda_parte no dice 'Con los datos del video original'."""
    req = build_historia_request(_FICHA_SEGUNDA_PARTE, _ESTILO_SEGUNDA_PARTE, [], "segunda_parte")
    assert "Con los datos del video original" not in req.system, \
        "segunda_parte no debe usar la intro de remake"


def test_historia_segunda_parte_angulos_de_consecuencia() -> None:
    """El system de segunda_parte usa angulos de consecuencia/escalada/giro, no remake."""
    req = build_historia_request(_FICHA_SEGUNDA_PARTE, _ESTILO_SEGUNDA_PARTE, [], "segunda_parte")
    assert "Consecuencia directa" in req.system, "Falta angulo version_1 (Consecuencia directa)"
    assert "Escalada inesperada" in req.system, "Falta angulo version_2 (Escalada inesperada)"
    assert "Giro de expectativa" in req.system, "Falta angulo version_3 (Giro de expectativa)"
    # No deben aparecer los angulos de remake
    assert "Adaptacion fiel" not in req.system and "Adaptación fiel" not in req.system, \
        "El angulo de remake (Adaptacion fiel) no debe aparecer en segunda_parte"


def test_historia_segunda_parte_usa_ultimos_planos() -> None:
    """El user de segunda_parte incluye los ultimos planos como estado final, no todos."""
    req = build_historia_request(_FICHA_SEGUNDA_PARTE, _ESTILO_SEGUNDA_PARTE, [], "segunda_parte")
    # El ultimo plano (id=6) debe aparecer
    assert "ballena antigua" in req.prompt.lower(), \
        "El ultimo plano con la ballena no aparece en el user de segunda_parte"
    # El plano 1 (inicio del video) no debe aparecer como 'Eventos clave del video'
    assert "Eventos clave del video" not in req.prompt, \
        "segunda_parte no debe listar 'Eventos clave del video' (eso es de remake)"


def test_historia_segunda_parte_incluye_cliffhanger() -> None:
    """El user de segunda_parte incluye el cliffhanger usando resolver_cliffhanger.

    La fixture tiene estructura_narrativa.remate, así que ese es el valor esperado
    (resolver_cliffhanger prioriza remate sobre gancho_final de la ficha).
    """
    req = build_historia_request(_FICHA_SEGUNDA_PARTE, _ESTILO_SEGUNDA_PARTE, [], "segunda_parte")
    # resolver_cliffhanger devuelve estructura_narrativa.remate (prioridad 3)
    assert "guardiana del coral" in req.prompt, \
        "El cliffhanger (resolver_cliffhanger → remate) no aparece en el user de segunda_parte"
    # hook_texto NO debe ser el cliffhanger
    assert "Hook de apertura original del video" not in req.prompt or "Cliffhanger exacto" not in req.prompt, \
        "El hook de apertura del video original se está usando como cliffhanger (bug)"


def test_historia_segunda_parte_incluye_remate() -> None:
    """El user de segunda_parte incluye el remate narrativo del video anterior."""
    req = build_historia_request(_FICHA_SEGUNDA_PARTE, _ESTILO_SEGUNDA_PARTE, [], "segunda_parte")
    assert "guardiana del coral" in req.prompt, \
        "El remate narrativo del video anterior no aparece en segunda_parte"


def test_historia_segunda_parte_no_usa_version_gancho_final() -> None:
    """resolver_cliffhanger NUNCA usa version.gancho_final.

    version.gancho_final es el cliffhanger de la versión NUEVA que se está generando,
    no el del video anterior. Usarlo como punto de partida es un bucle sin sentido.
    La función resolver_cliffhanger solo lee la ficha.
    """
    ficha_con_remate = {**_FICHA_SEGUNDA_PARTE}
    version_con_gancho = {"gancho_final": "GANCHO_DE_VERSION_NUEVA_NO_USAR"}
    req = build_historia_request(
        ficha_con_remate, _ESTILO_SEGUNDA_PARTE, [], "segunda_parte",
        version=version_con_gancho,
    )
    # El cliffhanger real viene de estructura_narrativa.remate (resolver_cliffhanger)
    assert "guardiana del coral" in req.prompt, \
        "resolver_cliffhanger no está usando estructura_narrativa.remate como cliffhanger"
    # El gancho de la version nueva NO debe aparecer como cliffhanger de inicio
    assert "GANCHO_DE_VERSION_NUEVA_NO_USAR" not in req.prompt, \
        "version.gancho_final se está usando como cliffhanger de segunda_parte (bug F2)"


def test_historia_remake_angulos_no_cambian() -> None:
    """Los angulos de remake siguen siendo los originales (no se rompieron)."""
    req = build_historia_request(_FICHA_SEGUNDA_PARTE, _ESTILO_SEGUNDA_PARTE, [], "remake")
    assert "Adaptaci" in req.system and "fiel" in req.system, \
        "El angulo version_1 de remake (Adaptacion fiel) desaparecio"
    assert "Giro del mecanismo" in req.system, "El angulo version_2 de remake desaparecio"
    assert "Cambio de regla" in req.system, "El angulo version_3 de remake desaparecio"


# ---------------------------------------------------------------------------
# Tests de regresion: leak_terms por palabra completa
# ---------------------------------------------------------------------------

def test_leak_terms_no_filtra_por_subcadena() -> None:
    """'fin' no se filtra si el texto propio solo contiene 'define' o 'infinite'."""
    estilo = {
        "style_prompt": "define the infinite beauty of the ocean",
        "leak_terms": ["fin", "fur"],
        # 'fin' esta dentro de 'define' y 'infinite' como subcadena
        # 'fur' no aparece como palabra en este texto
    }
    resultado = _negative_rules_lineas(estilo)
    # Ambas palabras deben aparecer en la prohibicion porque no son palabras
    # completas en el texto propio (solo subcadenas de 'define'/'infinite')
    assert "fin" in resultado, \
        "'fin' fue filtrado silenciosamente por subcadena de 'define'/'infinite'"
    assert "fur" in resultado, \
        "'fur' fue filtrado aunque no es palabra propia del estilo"


def test_leak_terms_si_filtra_palabra_completa() -> None:
    """Un termino que SI aparece como palabra completa en el texto propio se filtra."""
    estilo = {
        "style_prompt": "vibrant coral reef with fish swimming",
        "leak_terms": ["fish", "coral", "alien"],
        # 'fish' y 'coral' son palabras completas en style_prompt
        # 'alien' no aparece
    }
    resultado = _negative_rules_lineas(estilo)
    assert "fish" not in resultado, \
        "'fish' debe filtrarse porque es palabra completa en style_prompt"
    assert "coral" not in resultado, \
        "'coral' debe filtrarse porque es palabra completa en style_prompt"
    assert "alien" in resultado, \
        "'alien' no es palabra propia del estilo y debe aparecer en PROHIBIDO"


def test_leak_terms_vacio_devuelve_vacio() -> None:
    """Sin leak_terms ni negative_rules, la funcion devuelve cadena vacia."""
    assert _negative_rules_lineas({}) == ""
    assert _negative_rules_lineas({"leak_terms": []}) == ""


# ---------------------------------------------------------------------------
# Tests de Fase 1: unificación de constructores (escenas_esperadas + wrapper)
# ---------------------------------------------------------------------------

from llm.steps import escenas_esperadas  # noqa: E402


def test_escenas_esperadas_segunda_parte_ignora_planos() -> None:
    """segunda_parte siempre usa duracion // 6, sin importar cuántos planos haya."""
    assert escenas_esperadas("segunda_parte", 72, [{}] * 30) == 12
    assert escenas_esperadas("segunda_parte", 72, []) == 12
    assert escenas_esperadas("segunda_parte", 60, [{}] * 5) == 10


def test_escenas_esperadas_nueva_historia_ignora_planos() -> None:
    """nueva_historia siempre usa duracion // 6."""
    assert escenas_esperadas("nueva_historia", 72, [{}] * 30) == 12
    assert escenas_esperadas("nueva_historia", 48, None) == 8


def test_escenas_esperadas_remake_usa_planos() -> None:
    """remake usa len(planos) cuando los hay, duracion // 6 si no."""
    assert escenas_esperadas("remake", 72, [{}] * 10) == 10
    assert escenas_esperadas("remake", 72, [{}] * 40) == 36  # capped at 36
    assert escenas_esperadas("remake", 72, []) == 12


def test_construir_prompt_desglose_delega_en_build_desglose_request() -> None:
    """_construir_prompt_desglose produce el mismo system/prompt que build_desglose_request.

    Este test es la garantía de Fase 1: si divergen, falla aquí y no en producción.
    """
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
    from pasos_llm import _construir_prompt_desglose  # noqa: PLC0415

    proyecto = dict(PROYECTO_DESGLOSE_IDEA)
    mensajes = _construir_prompt_desglose(proyecto)
    req = build_desglose_request(proyecto)

    assert len(mensajes) == 2, "El wrapper debe devolver exactamente 2 mensajes (system + user)"
    assert mensajes[0]["role"] == "system"
    assert mensajes[1]["role"] == "user"
    assert mensajes[0]["content"] == req.system, (
        "system diverge entre _construir_prompt_desglose y build_desglose_request\n"
        f"wrapper:  {mensajes[0]['content'][:200]}\n"
        f"canonical: {req.system[:200]}"
    )
    assert mensajes[1]["content"] == req.prompt, (
        "prompt diverge entre _construir_prompt_desglose y build_desglose_request"
    )


def test_construir_prompt_desglose_segunda_parte_no_copia_planos() -> None:
    """El wrapper también produce el prompt correcto para segunda_parte."""
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
    from pasos_llm import _construir_prompt_desglose  # noqa: PLC0415

    proyecto = dict(PROYECTO_DESGLOSE_SEGUNDA_PARTE)
    mensajes = _construir_prompt_desglose(proyecto)
    texto = mensajes[0]["content"] + mensajes[1]["content"]
    for frase in ("copia los textos exactos", "Planos del video original"):
        assert frase not in texto, (
            f"El wrapper de segunda_parte sigue pasando frases de remake: '{frase}'"
        )


# ---------------------------------------------------------------------------
# Tests de Fase 2: resolver_cliffhanger
# ---------------------------------------------------------------------------

from llm.steps import resolver_cliffhanger  # noqa: E402


def test_resolver_cliffhanger_usa_campo_explicito() -> None:
    """Si estructura_narrativa.cliffhanger existe, lo devuelve primero."""
    ficha = {"estructura_narrativa": {"cliffhanger": "CAMPO_EXPLICITO", "remate": "remate"}}
    assert resolver_cliffhanger(ficha) == "CAMPO_EXPLICITO"


def test_resolver_cliffhanger_usa_remate_visual() -> None:
    """Si no hay cliffhanger explícito, usa remate_visual."""
    ficha = {"estructura_narrativa": {"remate_visual": "REMATE_VISUAL", "remate": "remate"}}
    assert resolver_cliffhanger(ficha) == "REMATE_VISUAL"


def test_resolver_cliffhanger_usa_remate() -> None:
    """Si no hay campo explícito ni remate_visual, usa remate."""
    ficha = {"estructura_narrativa": {"remate": "EL_REMATE"}}
    assert resolver_cliffhanger(ficha) == "EL_REMATE"


def test_resolver_cliffhanger_usa_ultimo_plano() -> None:
    """Si no hay estructura_narrativa útil, usa la acción del último plano."""
    ficha = {
        "planos": [
            {"id": 1, "accion": "primer plano"},
            {"id": 2, "accion": "ACCION_ULTIMO_PLANO"},
        ]
    }
    assert resolver_cliffhanger(ficha) == "ACCION_ULTIMO_PLANO"


def test_resolver_cliffhanger_usa_ultimo_dialogo() -> None:
    """Si no hay planos, usa el último diálogo."""
    ficha = {
        "audio_timeline": [
            {"dialogo": "primer dialogo"},
            {"dialogo": "ULTIMO_DIALOGO"},
        ]
    }
    assert resolver_cliffhanger(ficha) == "ULTIMO_DIALOGO"


def test_resolver_cliffhanger_fallback_nunca_vacio() -> None:
    """Sin ningún dato, devuelve el texto genérico (nunca cadena vacía)."""
    resultado = resolver_cliffhanger({})
    assert resultado  # no vacío
    assert "final no determinado" in resultado


def test_resolver_cliffhanger_nunca_usa_hook_texto() -> None:
    """hook_texto (inicio del video) NUNCA debe aparecer como cliffhanger."""
    ficha = {
        "hook_texto": "HOOK_DE_INICIO_DEL_VIDEO",
        "audio_timeline": [{"dialogo": "ULTIMO_DIALOGO"}],
    }
    resultado = resolver_cliffhanger(ficha)
    assert "HOOK_DE_INICIO_DEL_VIDEO" not in resultado, \
        "resolver_cliffhanger está usando hook_texto como cliffhanger (bug)"
