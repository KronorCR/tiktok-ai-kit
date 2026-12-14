"""tests/test_validators_fase4.py -- Regresion Fase 4.

Verifica:
- validar_desglose con modo nueva_historia/segunda_parte usa solo personajes de la version.
- validar_continuacion: solapamiento Jaccard y referencia al cliffhanger.
"""
from __future__ import annotations

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _escena(sid: str, action: str = "algo pasa", personajes: list | None = None, dialogos: list | None = None) -> dict:
    return {
        "id": sid,
        "titulo": f"Escena {sid}",
        "duration_sec": 8,
        "action": action,
        "characters_present": personajes or [],
        "dialogues": dialogos or [],
        "escenario": "coral reef",
        "camara": "wide shot",
    }


_FICHA = {
    "personajes": [
        {"id": "NEMO", "nombre": "Nemo"},
        {"id": "DORY", "nombre": "Dory"},
        {"id": "MARLINO", "nombre": "Marlino"},
    ],
    "planos": [
        {"descripcion": "Nemo nada hacia la cueva misteriosa", "dialogo": "Voy a explorar"},
        {"descripcion": "Dory sigue a Nemo sin que el note", "dialogo": "Espera Nemo!"},
    ],
    "estructura_narrativa": {
        "remate": "La ballena resulta ser guardiana del coral",
        "cliffhanger": "La sombra gigante bloquea la salida",
    },
}

_VERSION = {
    "personajes": [
        {"id": "NEMO", "nombre": "Nemo"},
        {"id": "DORY", "nombre": "Dory"},
    ],
}


# ---------------------------------------------------------------------------
# validar_desglose: personajes por modo
# ---------------------------------------------------------------------------

def test_remake_exige_todos_los_personajes_de_la_ficha():
    """En remake, todos los personajes de la ficha deben aparecer."""
    from llm.validators import validar_desglose

    # Solo NEMO y DORY aparecen; MARLINO esta en la ficha pero no en la version
    desglose = {
        "scenes": [
            _escena("1", personajes=["NEMO"]),
            _escena("2", personajes=["NEMO", "DORY"]),
        ]
    }
    ok, errors = validar_desglose(desglose, _FICHA, _VERSION, modo="remake")
    # MARLINO no aparece -> error en remake
    assert not ok
    assert any("MARLINO" in e for e in errors)


def test_nueva_historia_solo_exige_personajes_de_la_version():
    """En nueva_historia, solo se exigen los personajes de la version (no todos los de la ficha)."""
    from llm.validators import validar_desglose

    # NEMO y DORY estan en la version; MARLINO no -> no deberia fallar
    desglose = {
        "scenes": [
            _escena("1", personajes=["NEMO"]),
            _escena("2", personajes=["NEMO", "DORY"]),
        ]
    }
    ok, errors = validar_desglose(desglose, _FICHA, _VERSION, modo="nueva_historia")
    personaje_errors = [e for e in errors if "MARLINO" in e]
    assert not personaje_errors, f"nueva_historia no deberia exigir MARLINO: {personaje_errors}"


def test_segunda_parte_solo_exige_personajes_de_la_version():
    """En segunda_parte, igual que nueva_historia: solo personajes de la version."""
    from llm.validators import validar_desglose

    desglose = {
        "scenes": [
            _escena("1", personajes=["NEMO"]),
            _escena("2", personajes=["NEMO", "DORY"]),
        ]
    }
    ok, errors = validar_desglose(desglose, _FICHA, _VERSION, modo="segunda_parte")
    personaje_errors = [e for e in errors if "MARLINO" in e]
    assert not personaje_errors, f"segunda_parte no deberia exigir MARLINO: {personaje_errors}"


def test_nueva_historia_falla_si_falta_personaje_de_la_version():
    """En nueva_historia, si falta un personaje de la version si debe fallar."""
    from llm.validators import validar_desglose

    # DORY no aparece en ninguna escena
    desglose = {
        "scenes": [
            _escena("1", personajes=["NEMO"]),
            _escena("2", personajes=["NEMO"]),
        ]
    }
    ok, errors = validar_desglose(desglose, _FICHA, _VERSION, modo="nueva_historia")
    assert any("DORY" in e for e in errors)


# ---------------------------------------------------------------------------
# validar_continuacion
# ---------------------------------------------------------------------------

def _planos_originales() -> list:
    return [
        {"descripcion": "Nemo nada hacia la cueva misteriosa azul", "dialogo": "Voy a explorar el coral"},
        {"descripcion": "Dory sigue a Nemo sin que el note la presencia", "dialogo": "Espera Nemo por favor"},
        {"descripcion": "Una ballena antigua aparece bloqueando la salida del arrecife", "dialogo": ""},
    ]


def test_continuacion_ok_con_cliffhanger_y_sin_overlap():
    """Desglose original que menciona el cliffhanger y no repite el video anterior."""
    from llm.validators import validar_continuacion

    desglose = {
        "scenes": [
            _escena("1", action="La sombra gigante retrocede y la luz llena el coral",
                    dialogos=[{"character_id": "NEMO", "text": "La sombra se alejo"}]),
            _escena("2", action="Nemo encuentra el tesoro escondido del arrecife",
                    dialogos=[{"character_id": "DORY", "text": "Lo encontramos por fin"}]),
        ]
    }
    cliffhanger = "La sombra gigante bloquea la salida del arrecife"
    ok, errors = validar_continuacion(desglose, _planos_originales(), cliffhanger)
    assert ok, f"Desglose valido fallo: {errors}"


def test_continuacion_falla_si_copia_video_anterior():
    """Desglose que copia literalmente los planos del video anterior falla por overlap."""
    from llm.validators import validar_continuacion

    # Las escenas repiten exactamente el texto de los planos originales
    desglose = {
        "scenes": [
            _escena("1", action="Nemo nada hacia la cueva misteriosa azul explorando el coral",
                    dialogos=[{"character_id": "NEMO", "text": "Voy a explorar el coral"}]),
            _escena("2", action="Dory sigue a Nemo sin que el note la presencia en el arrecife",
                    dialogos=[{"character_id": "DORY", "text": "Espera Nemo por favor cueva"}]),
            _escena("3", action="Una ballena antigua aparece bloqueando la salida del arrecife coral",
                    dialogos=[]),
        ]
    }
    cliffhanger = "La sombra gigante bloquea la salida"
    ok, errors = validar_continuacion(desglose, _planos_originales(), cliffhanger)
    assert not ok
    assert any("solapamiento" in e.lower() or "tokens" in e.lower() for e in errors)


def test_continuacion_falla_si_no_menciona_cliffhanger():
    """Desglose que no menciona el cliffhanger falla."""
    from llm.validators import validar_continuacion

    desglose = {
        "scenes": [
            _escena("1", action="El pez dorado nada hacia el horizonte brillante",
                    dialogos=[{"character_id": "NEMO", "text": "Que hermoso dia hace hoy"}]),
            _escena("2", action="La estrella de mar descansa sobre la roca calida",
                    dialogos=[{"character_id": "DORY", "text": "Mira esa estrella tan bonita"}]),
        ]
    }
    cliffhanger = "La sombra gigante bloquea la salida"
    ok, errors = validar_continuacion(desglose, _planos_originales(), cliffhanger)
    assert not ok
    assert any("cliffhanger" in e.lower() for e in errors)


def test_continuacion_cliffhanger_vacio_no_exige_referencia():
    """Si el cliffhanger esta vacio, no se exige referencia en el desglose."""
    from llm.validators import validar_continuacion

    desglose = {
        "scenes": [
            _escena("1", action="El pez dorado nada hacia el horizonte brillante"),
            _escena("2", action="La estrella de mar descansa sobre la roca"),
        ]
    }
    ok, errors = validar_continuacion(desglose, [], cliffhanger="")
    # Sin planos ni cliffhanger solo se verifica que haya escenas
    assert ok, f"No deberia fallar con cliffhanger vacio: {errors}"


def test_continuacion_sin_escenas_falla():
    """Un desglose sin escenas siempre falla."""
    from llm.validators import validar_continuacion

    ok, errors = validar_continuacion({"scenes": []}, _planos_originales(), "sombra gigante")
    assert not ok
    assert errors


def test_continuacion_exportada_desde_validators():
    """validar_continuacion es exportable desde llm.validators."""
    from llm import validators
    assert hasattr(validators, "validar_continuacion"), "validar_continuacion no exportada"
    assert callable(validators.validar_continuacion)


# ---------------------------------------------------------------------------
# Integración: validar() llama validar_continuacion en segunda_parte
# ---------------------------------------------------------------------------

def _ficha_con_planos() -> dict:
    return {
        "planos": _planos_originales(),
        "personajes": [{"id": "NEMO", "nombre": "Nemo"}],
        "estructura_narrativa": {
            "cliffhanger": "La sombra avanza",
            "remate": "El pez desaparece en la oscuridad",
        },
        "hook_texto": "inicio del video",
    }


def _version_con_personaje() -> dict:
    return {"personajes": [{"id": "NEMO", "nombre": "Nemo"}]}


def _desglose_ok_segunda_parte() -> dict:
    """Desglose que pasa validar_continuacion: escenas originales + cliffhanger nombrado."""
    return {
        "hooks": [{"id": "H1", "categoria": "hook", "texto_preview": "g",
                   "dialogues": [{"character_id": "NEMO", "text": "g"}]}],
        "selected_hook_id": "H1",
        "characters": [{"id": "NEMO", "nombre": "Nemo", "ancla_consistencia": "pez",
                         "prompt_visual_final": "orange fish"}],
        "scenes": [
            {
                "id": i, "titulo": f"Escena nueva {i}", "duration_sec": 8,
                "characters_present": ["NEMO"],
                # Texto completamente distinto al del video original; menciona "sombra" del cliffhanger
                "action": f"Una criatura nueva enfrenta la sombra avanza en el coral {i}",
                "encuadre": "plano medio", "escenario": "nuevo lugar",
                "dialogues": [],
            }
            for i in range(1, 9)
        ],
        "has_cta": False,
        "total_seconds": 64,
    }


def _desglose_copia_video_original() -> dict:
    """Desglose que falla validar_continuacion: copia los planos del video original."""
    planos = _planos_originales()
    scenes = []
    for i, p in enumerate(planos, 1):
        scenes.append({
            "id": i, "titulo": f"Escena {i}", "duration_sec": 8,
            "characters_present": ["NEMO"],
            "action": p["descripcion"],  # copia exacta del plano original
            "encuadre": "plano medio", "escenario": "coral",
            "dialogues": [{"character_id": "NEMO", "text": p.get("dialogo", "")}],
        })
    return {
        "hooks": [{"id": "H1", "categoria": "hook", "texto_preview": "g",
                   "dialogues": [{"character_id": "NEMO", "text": "g"}]}],
        "selected_hook_id": "H1",
        "characters": [{"id": "NEMO", "nombre": "Nemo", "ancla_consistencia": "pez",
                         "prompt_visual_final": "orange fish"}],
        "scenes": scenes,
        "has_cta": False,
        "total_seconds": len(planos) * 8,
    }


def test_validar_segunda_parte_ok_pasa_ambas_validaciones():
    """validar('desglose') con modo='segunda_parte' pasa cuando el desglose es nuevo."""
    from llm.validators import validar

    ok, errors = validar(
        "desglose",
        _desglose_ok_segunda_parte(),
        ficha=_ficha_con_planos(),
        version=_version_con_personaje(),
        modo="segunda_parte",
        duracion_objetivo_s=64,
        num_escenas_esperado=8,
    )
    assert ok, f"Debe pasar; errores: {errors}"


def test_validar_segunda_parte_falla_si_copia_video_original():
    """validar('desglose') con modo='segunda_parte' falla si el desglose copia el video anterior."""
    from llm.validators import validar

    ok, errors = validar(
        "desglose",
        _desglose_copia_video_original(),
        ficha=_ficha_con_planos(),
        version=_version_con_personaje(),
        modo="segunda_parte",
        duracion_objetivo_s=64,
    )
    assert not ok, "Debe fallar porque copia el video original"
    assert any("repite" in e.lower() or "solapamiento" in e.lower() for e in errors), \
        f"Debe mencionar solapamiento; errores: {errors}"


def test_validar_remake_no_llama_validar_continuacion():
    """validar('desglose') con modo='remake' no aplica validar_continuacion."""
    from llm.validators import validar

    # El desglose copia el video original, pero modo='remake' no debe fallar por eso
    ok, errors = validar(
        "desglose",
        _desglose_copia_video_original(),
        ficha=_ficha_con_planos(),
        version=_version_con_personaje(),
        modo="remake",
        duracion_objetivo_s=64,
    )
    # Puede fallar por otras razones (num_escenas, etc.) pero NO por solapamiento
    overlap_errors = [e for e in errors if "repite" in e.lower() or "solapamiento" in e.lower()]
    assert not overlap_errors, \
        f"remake no debe fallar por solapamiento; errores de overlap: {overlap_errors}"


def test_validar_segunda_parte_pasa_planos_de_ficha_si_no_se_pasan_explicitamente():
    """Sin planos_originales explícitos, validar usa ficha['planos'] como fuente."""
    from llm.validators import validar

    ok, errors = validar(
        "desglose",
        _desglose_ok_segunda_parte(),
        ficha=_ficha_con_planos(),
        version=_version_con_personaje(),
        modo="segunda_parte",
        duracion_objetivo_s=64,
        num_escenas_esperado=8,
        # planos_originales NO se pasa; debe caer a ficha["planos"]
    )
    assert ok, f"Debe pasar usando ficha['planos'] como fuente; errores: {errors}"


def test_validar_continuacion_detecta_solapamiento_con_clave_accion():
    """validar_continuacion debe detectar copia cuando planos_originales usa 'accion' (formato pipeline/Gemini)."""
    from llm.validators import validar_continuacion

    planos_accion = [
        {"accion": "El tiburon gigante persigue al pez payaso entre los corales rojos del arrecife"},
        {"accion": "La corriente submarina arrastra el cofre brillante hacia la cueva oscura"},
    ]
    desglose_copia = {
        "scenes": [
            {
                "id": 1,
                "action": "El tiburon gigante persigue al pez payaso entre los corales rojos del arrecife",
                "dialogues": [],
            },
            {
                "id": 2,
                "action": "La corriente submarina arrastra el cofre brillante hacia la cueva oscura",
                "dialogues": [],
            },
        ]
    }
    ok, errors = validar_continuacion(desglose_copia, planos_accion, cliffhanger="cueva oscura")
    assert not ok
    assert any("solapamiento" in e.lower() or "repite" in e.lower() for e in errors)


def test_validar_personajes_prioriza_version_en_segunda_parte():
    """En segunda_parte/nueva_historia, validar_personajes prioriza los IDs de version_elegida sobre ficha."""
    from llm.validators import validar_personajes

    ficha = {"personajes": [{"id": "P1"}, {"id": "P2"}]}
    version = {"personajes": [{"id": "P1"}, {"id": "P3"}]}  # P2 salió, P3 entró como personaje nuevo
    parsed = {
        "personajes": [
            {"id": "P1", "nombre": "A", "rol": "protagonista", "ancla_consistencia": "x", "prompt_visual_final": "y"},
            {"id": "P3", "nombre": "B", "rol": "antagonista", "ancla_consistencia": "x", "prompt_visual_final": "y"},
        ]
    }
    ok, errors = validar_personajes(parsed, ficha, version, modo="segunda_parte")
    assert ok, f"No debe exigir P2 de ficha si version_elegida tiene P1 y P3; errores: {errors}"

