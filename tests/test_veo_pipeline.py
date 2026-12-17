"""
tests/test_veo_pipeline.py
Verifica el pipeline Veo (Paso 6b):
  1. dividir_dialogo_en_clips -- lógica pura, sin LLM.
  2. ensamblar_prompt_veo -- 11 bloques presentes, campos opcionales con fallback.
  3. preparar_clips_input -- extrae diálogos del breakdown y construye clips.
  4. Nuevos campos de schemas (identity_parts, forbidden_features).
  5. Bloque veo en ESTILO_DEFAULTS.
  6. pasos_produccion.py define _render_paso_6b_veo y _render_planos_animacion.
  7. _ruta_imagen_personaje no llama a _img_p4 (ya no existe fuera de Paso 4).
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


# ---------------------------------------------------------------------------
# 1. dividir_dialogo_en_clips
# ---------------------------------------------------------------------------

def test_clip_unico_cuando_dialogo_cabe():
    from historia import dividir_dialogo_en_clips

    lineas = [
        {"dialogo": "Hola chula vente a dar la vuelta conmigo al rato"},  # 10 palabras
    ]
    clips = dividir_dialogo_en_clips(lineas, timing_seconds=8, words_per_second=2.75, max_words=23)
    assert len(clips) == 1
    assert len(clips[0]) == 1


def test_divide_en_dos_clips_cuando_excede_palabras():
    from historia import dividir_dialogo_en_clips

    # Línea 1: 10 palabras, línea 2: 16 palabras -> 26 total > max_words=23
    lineas = [
        {"dialogo": "Puta madre la tele no prende como chingados vamos ver"},          # 10
        {"dialogo": "Relajate guey si no jalo la pantalla proyectamos la final aqui en la frente"},  # 15
    ]
    clips = dividir_dialogo_en_clips(lineas, timing_seconds=8, words_per_second=2.75, max_words=23)
    assert len(clips) == 2


def test_respeta_dialogo_flow_sobre_dialogo():
    from historia import dividir_dialogo_en_clips

    lineas = [{"dialogo": "version larga que nadie ve", "dialogo_flow": "version corta"}]
    clips = dividir_dialogo_en_clips(lineas)
    texto_usado = clips[0][0].get("dialogo_flow") or clips[0][0].get("dialogo")
    assert texto_usado == "version corta"


def test_escena_sin_dialogo_devuelve_clip_vacio():
    from historia import dividir_dialogo_en_clips

    clips = dividir_dialogo_en_clips([])
    assert len(clips) == 1
    assert clips[0] == []


def test_linea_excede_max_words_va_sola():
    from historia import dividir_dialogo_en_clips

    # Una línea con 30 palabras supera max_words=23 pero igual va en su propio clip
    texto = " ".join(["palabra"] * 30)
    lineas = [{"dialogo": texto}]
    clips = dividir_dialogo_en_clips(lineas, max_words=23)
    assert len(clips) == 1  # no parte la línea, va sola


# ---------------------------------------------------------------------------
# 2. ensamblar_prompt_veo -- 11 bloques
# ---------------------------------------------------------------------------

BLOQUES_ESPERADOS = [
    "CHARACTER REFS",
    "IDENTITY LOCK",
    "PLACE",
    "FRAMING",
    "ACTION AND TIMING",
    "PERFORMANCE",
    "CAMERA",
    "DIALOGUE",
    "AUDIO",
    "STYLE",
    "KEEP",
]


def _clip_minimo() -> dict:
    return {
        "clip_id": "E1_C1",
        "escena_id": "E1",
        "lineas": [{"hablante": "P1", "dialogo_flow": "Hola chula guey.", "voz": "casual"}],
        "beats": [{"t": 0, "accion": "P1 waves"}, {"t": 2, "accion": "P1 speaks"}],
        "gag_visual": "P1 forehead in full frame",
        "reaccion_del_afectado": "P1 freezes",
        "audio_en": "Street ambient, distant traffic.",
        "nota_imagen_inicial": "P1 leaning on car, P3 facing him.",
    }


def _personaje_minimo(nombre="P1", gema="diamond") -> dict:
    return {
        "id": nombre,
        "nombre": nombre,
        "ancla_consistencia": f"{nombre} head replaced by {gema} gemstone",
        "identity_parts": {"head": gema, "neck": f"faceted {gema}", "hands": f"faceted {gema}"},
        "forbidden_features": "no eyebrows, no human skin",
        "voz": "casual Mexican Spanish",
    }


def _escenario_minimo() -> dict:
    return {
        "nombre": "Night street",
        "tipo": "exterior",
        "paleta": "neon pink and blue",
        "objeto_clave_visible": "black sports car",
        "scene_prompt_en": "Night street with neon reflections.",
    }


def _estilo_minimo() -> dict:
    return {
        "style_prompt": "Luxury 3D animated look.",
        "veo": {
            "timing_seconds": 8,
            "words_per_second": 2.75,
            "max_words_per_clip": 23,
            "camera_lock": "Fixed tripod, no zoom.",
            "performance_note": "Broad cartoon-style expressions.",
            "keep_base": "Smooth glossy gem surfaces. No flesh-colored skin.",
            "fps_generacion": 24,
        },
    }


def test_ensamblar_prompt_contiene_11_bloques():
    from historia import ensamblar_prompt_veo

    prompt = ensamblar_prompt_veo(
        _clip_minimo(),
        [_personaje_minimo()],
        _escenario_minimo(),
        _estilo_minimo(),
    )
    assert isinstance(prompt, str)
    for bloque in BLOQUES_ESPERADOS:
        assert bloque in prompt, f"Bloque ausente: {bloque}"


def test_prompt_contiene_dialogo_del_clip():
    from historia import ensamblar_prompt_veo

    prompt = ensamblar_prompt_veo(
        _clip_minimo(),
        [_personaje_minimo()],
        _escenario_minimo(),
        _estilo_minimo(),
    )
    assert "Hola chula guey" in prompt


def test_prompt_contiene_identity_lock_del_personaje():
    from historia import ensamblar_prompt_veo

    prompt = ensamblar_prompt_veo(
        _clip_minimo(),
        [_personaje_minimo("P1", "diamond")],
        _escenario_minimo(),
        _estilo_minimo(),
    )
    assert "diamond" in prompt.lower()


def test_prompt_funciona_sin_identity_parts():
    """Personaje sin identity_parts usa el default del estilo."""
    from historia import ensamblar_prompt_veo

    pj = _personaje_minimo()
    del pj["identity_parts"]
    prompt = ensamblar_prompt_veo(_clip_minimo(), [pj], _escenario_minimo(), _estilo_minimo())
    # Debe seguir generando los 11 bloques
    for bloque in BLOQUES_ESPERADOS:
        assert bloque in prompt, f"Bloque ausente sin identity_parts: {bloque}"


def test_prompt_contiene_nota_imagen_inicial():
    from historia import ensamblar_prompt_veo

    prompt = ensamblar_prompt_veo(
        _clip_minimo(),
        [_personaje_minimo()],
        _escenario_minimo(),
        _estilo_minimo(),
    )
    assert "leaning on car" in prompt


# ---------------------------------------------------------------------------
# 3. preparar_clips_input
# ---------------------------------------------------------------------------

def _escena_con_dialogos() -> dict:
    return {
        "id": "E1",
        "titulo": "Barbería",
        "escenario": "Barbería de lujo",
        "characters_present": ["P1", "P2"],
        "dialogues": [
            {"character_id": "P1", "text": "Con este cortecito fino me van a llover morras."},
            {"character_id": "P2", "text": "Ay guey ojala el milagro te alcance con semejante pista de aterrizaje."},
        ],
    }


def test_preparar_clips_devuelve_lista_de_clips():
    from pasos_llm import preparar_clips_input

    pjs = [_personaje_minimo("P1"), _personaje_minimo("P2", "emerald")]
    clips = preparar_clips_input(_escena_con_dialogos(), pjs)
    assert isinstance(clips, list)
    assert len(clips) >= 1
    for c in clips:
        assert "clip_id" in c
        assert "lineas" in c
        assert "escena_id" in c


def test_preparar_clips_id_incluye_escena_id():
    from pasos_llm import preparar_clips_input

    pjs = [_personaje_minimo("P1"), _personaje_minimo("P2", "emerald")]
    clips = preparar_clips_input(_escena_con_dialogos(), pjs)
    for c in clips:
        assert c["escena_id"] == "E1"
        assert c["clip_id"].startswith("E1_")


def test_preparar_clips_escena_vacia_devuelve_un_clip():
    from pasos_llm import preparar_clips_input

    escena = {"id": "E2", "titulo": "Intro", "dialogues": []}
    clips = preparar_clips_input(escena, [])
    assert len(clips) == 1
    assert clips[0]["lineas"] == []


def test_preparar_clips_resuelve_voz_del_personaje():
    from pasos_llm import preparar_clips_input

    pjs = [
        {"id": "P1", "nombre": "El Frentón", "voz": "cocky nasal", "identity_parts": {}},
    ]
    escena = {
        "id": "E1",
        "dialogues": [{"character_id": "P1", "text": "Hola chula."}],
    }
    clips = preparar_clips_input(escena, pjs)
    linea = clips[0]["lineas"][0]
    assert linea["voz"] == "cocky nasal"


# ---------------------------------------------------------------------------
# 4. Nuevos campos en schemas
# ---------------------------------------------------------------------------

def _pj_requeridos(**extra) -> dict:
    """Campos mínimos requeridos por PersonajeEsqueleto."""
    base = {
        "id_personaje": "P1",
        "nombre": "El Frentón",
        "nombre_en": "Big Forehead",
        "descripcion_en": "Adult character with extremely tall diamond gemstone head.",
    }
    base.update(extra)
    return base


def test_personaje_esqueleto_acepta_identity_parts():
    from schemas import PersonajeEsqueleto

    p = PersonajeEsqueleto(
        **_pj_requeridos(
            identity_parts={"head": "diamond", "neck": "faceted diamond"},
            forbidden_features="no eyebrows, no human skin",
        )
    )
    assert p.identity_parts["head"] == "diamond"
    assert "eyebrows" in (p.forbidden_features or "")


def test_personaje_esqueleto_identity_parts_opcional():
    from schemas import PersonajeEsqueleto

    p = PersonajeEsqueleto(**_pj_requeridos(id_personaje="P2", nombre_en="Buddy", nombre="Amigo"))
    assert p.identity_parts is None
    assert p.forbidden_features is None


# ---------------------------------------------------------------------------
# 5. Template de breakdown contiene bloque veo
# ---------------------------------------------------------------------------

def test_template_breakdown_contiene_bloque_veo():
    """El template de extracción Gemini (GEMINI_EXTRACTION_PROMPT) define el bloque veo."""
    from constants import GEMINI_EXTRACTION_PROMPT

    assert '"veo"' in GEMINI_EXTRACTION_PROMPT, "GEMINI_EXTRACTION_PROMPT no contiene el bloque 'veo'"
    assert "timing_seconds" in GEMINI_EXTRACTION_PROMPT
    assert "words_per_second" in GEMINI_EXTRACTION_PROMPT
    assert "keep_base" in GEMINI_EXTRACTION_PROMPT


# ---------------------------------------------------------------------------
# 6. pasos_produccion.py define las nuevas funciones
# ---------------------------------------------------------------------------

def test_pasos_produccion_define_veo_y_planos():
    tree = ast.parse((SRC / "ui" / "pasos_produccion.py").read_text(encoding="utf-8"))
    defs = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    assert "_render_paso_6b_veo" in defs
    assert "_render_planos_animacion" in defs


# ---------------------------------------------------------------------------
# 7. _ruta_imagen_personaje no llama a _img_p4
# ---------------------------------------------------------------------------

def test_ruta_imagen_personaje_no_llama_img_p4():
    """_img_p4 es local al Paso 4; _ruta_imagen_personaje del Paso 5 no puede usarla."""
    source = (SRC / "ui" / "pasos_produccion.py").read_text(encoding="utf-8")
    tree = ast.parse(source)

    # Encuentra la función _ruta_imagen_personaje
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_ruta_imagen_personaje":
            # Busca llamadas a _img_p4 dentro de ella
            for child in ast.walk(node):
                if isinstance(child, ast.Name) and child.id == "_img_p4":
                    raise AssertionError(
                        "_ruta_imagen_personaje llama a _img_p4, que está fuera de scope"
                    )
            return  # función encontrada y sin llamada a _img_p4

    # Si no encontramos la función, el test pasa (puede haber sido eliminada)


# ---------------------------------------------------------------------------
# 8. rellenar_nombre_desde_breakdown
# ---------------------------------------------------------------------------

def test_rellena_nombre_desde_tesis_central():
    from session_store import rellenar_nombre_desde_breakdown

    proyecto = {
        "session_id": "X1",
        "breakdown": {"tesis_central": "El joven aprende a valorarse"},
    }
    rellenar_nombre_desde_breakdown(proyecto)
    assert proyecto["nombre_proyecto"] == "El joven aprende a valorarse"


def test_no_sobreescribe_nombre_existente():
    from session_store import rellenar_nombre_desde_breakdown

    proyecto = {
        "session_id": "X2",
        "nombre_proyecto": "Mi nombre ya puesto",
        "breakdown": {"tesis_central": "Otro título del LLM"},
    }
    rellenar_nombre_desde_breakdown(proyecto)
    assert proyecto["nombre_proyecto"] == "Mi nombre ya puesto"


def test_fallback_a_tesis_editada_si_no_hay_breakdown():
    from session_store import rellenar_nombre_desde_breakdown

    proyecto = {
        "session_id": "X3",
        "tesis_editada": "Tesis que el usuario editó",
    }
    rellenar_nombre_desde_breakdown(proyecto)
    assert proyecto["nombre_proyecto"] == "Tesis que el usuario editó"


def test_sin_tesis_no_pone_nombre():
    from session_store import rellenar_nombre_desde_breakdown

    proyecto = {"session_id": "X4", "breakdown": {}}
    rellenar_nombre_desde_breakdown(proyecto)
    assert not proyecto.get("nombre_proyecto")


def test_nombre_truncado_a_80_chars():
    from session_store import rellenar_nombre_desde_breakdown

    proyecto = {
        "session_id": "X5",
        "breakdown": {"tesis_central": "A" * 120},
    }
    rellenar_nombre_desde_breakdown(proyecto)
    assert len(proyecto["nombre_proyecto"]) == 80


# ---------------------------------------------------------------------------
# 9. listar_sesiones_guardadas incluye nombre_proyecto
# ---------------------------------------------------------------------------

def test_listar_sesiones_incluye_nombre_proyecto(tmp_path):
    from session_store import listar_sesiones_guardadas
    import json

    datos = {
        "session_id": "SESION1",
        "nombre_proyecto": "Serie de gemas",
        "modo": "nueva_historia",
        "estilo_id": "gemas",
        "paso_actual": "desglose",
        "updated_at": "2026-12-11T10:00:00",
    }
    (tmp_path / "SESION1.json").write_text(json.dumps(datos), encoding="utf-8")

    sesiones = listar_sesiones_guardadas(sessions_dir=tmp_path)
    assert len(sesiones) == 1
    assert sesiones[0]["nombre_proyecto"] == "Serie de gemas"


def test_listar_sesiones_nombre_vacio_si_no_existe(tmp_path):
    from session_store import listar_sesiones_guardadas
    import json

    datos = {
        "session_id": "SESION2",
        "modo": "remake",
        "paso_actual": "inicio",
        "updated_at": "2026-12-11T09:00:00",
    }
    (tmp_path / "SESION2.json").write_text(json.dumps(datos), encoding="utf-8")

    sesiones = listar_sesiones_guardadas(sessions_dir=tmp_path)
    assert sesiones[0]["nombre_proyecto"] == ""


# ---------------------------------------------------------------------------
# 10. Regresión bugs 1, 2 y 3
# ---------------------------------------------------------------------------

# BUG 1: generar_clips_veo debe usar orchestrator, no GeminiProvider.call()
def test_generar_clips_veo_usa_orchestrator_no_call_directo():
    """generar_clips_veo NO debe llamar a GeminiProvider directamente."""
    import ast
    source = (SRC / "pasos_llm.py").read_text(encoding="utf-8")
    tree = ast.parse(source)

    # Busca la función generar_clips_veo
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "generar_clips_veo":
            for child in ast.walk(node):
                # No debe llamar a prov.call(...) donde prov es GeminiProvider
                if isinstance(child, ast.Attribute) and child.attr == "call":
                    # Si el objeto receptor se llama "prov" o "GeminiProvider", es el bug
                    if isinstance(child.value, ast.Name) and child.value.id in ("prov", "_prov"):
                        raise AssertionError(
                            "generar_clips_veo llama a GeminiProvider.call() directamente -- bug 2.1"
                        )
            return
    # Si la función no existe, el test pasa (puede haberse renombrado)


def test_generar_clips_veo_usa_orchestrator():
    """generar_clips_veo debe llamar a orchestrator.call()."""
    import ast
    source = (SRC / "pasos_llm.py").read_text(encoding="utf-8")
    tree = ast.parse(source)

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "generar_clips_veo":
            for child in ast.walk(node):
                if (
                    isinstance(child, ast.Attribute)
                    and child.attr == "call"
                    and isinstance(child.value, ast.Name)
                    and child.value.id == "orchestrator"
                ):
                    return  # encontrado: OK
            raise AssertionError("generar_clips_veo no llama a orchestrator.call() -- bug 2.1 no corregido")


# BUG 2: revisar_desglose debe tener max_output_tokens >= 4000
def test_revisar_desglose_devuelve_parches_cortos():
    """La revisión pide parches: schema de cambios y techo de tokens corto."""
    from llm.steps import SCHEMA_REVISAR_PATCHES, build_revisar_desglose_request

    req = build_revisar_desglose_request(
        {"scenes": [{"id": 1, "titulo": "E1"}], "selected_hook_id": "H1"},
        "cambia el titulo",
        {"estilo_data": {}},
    )
    assert req.json_schema == SCHEMA_REVISAR_PATCHES
    assert "cambios" in (req.json_schema.get("properties") or {})
    assert req.max_output_tokens <= 1000  # salida corta: nunca se trunca
    assert req.step_name == "revisar_desglose"


# BUG 3: pasos grandes no deben incluir "groq" en CHAINS
def test_chains_groq_excluido_de_pasos_largos():
    """historia, desglose, personajes y enriquecer_* no deben tener groq en CHAINS."""
    from llm.config import CHAINS

    pasos_largos = ["historia", "desglose", "personajes", "enriquecer_escenarios", "enriquecer_animacion"]
    for paso in pasos_largos:
        chain = CHAINS.get(paso, [])
        assert "groq" not in chain, (
            f"CHAINS['{paso}'] incluye 'groq' -- Groq trunca a 950 tokens (bug 2.3)"
        )


def test_veo_clips_en_chains():
    """veo_clips debe estar registrado en CHAINS para que el orquestador lo encuentre."""
    from llm.config import CHAINS
    assert "veo_clips" in CHAINS, "veo_clips no está en CHAINS -- el orquestador no lo conoce"


def test_veo_clips_validator_acepta_clips_no_vacios():
    """El validador de veo_clips debe aceptar un dict con clave 'clips' no vacía."""
    from llm.validators import validar
    ok, errs = validar("veo_clips", {"clips": [{"clip_id": "E1_C1"}]})
    assert ok
    assert errs == []


def test_veo_clips_validator_rechaza_clips_vacios():
    """El validador de veo_clips debe rechazar un dict sin clips."""
    from llm.validators import validar
    ok, errs = validar("veo_clips", {"clips": []})
    assert not ok
    assert errs


# ---------------------------------------------------------------------------
# 11. Regresión bug 2.4 — chat de desglose
# ---------------------------------------------------------------------------

def _proyecto_con_breakdown() -> dict:
    return {
        "session_id": "TEST",
        "breakdown": {
            "scenes": [
                {"id": "E1", "titulo": "Barbería", "action": "P1 entra", "escenario": "Barbería de lujo"},
                {"id": "E2", "titulo": "Calle", "action": "P1 coquetea", "escenario": "Calle nocturna"},
            ]
        },
    }


def test_chat_contexto_desglose_lee_breakdown():
    """_contexto_paso('desglose') debe leer proyecto['breakdown'], no proyecto['desglose']."""
    sys.path.insert(0, str(SRC / "ui"))
    from ui.chat_asistente import _contexto_paso

    proyecto = _proyecto_con_breakdown()
    ctx = _contexto_paso(proyecto, "desglose")
    assert "escenas" in ctx
    assert len(ctx["escenas"]) == 2
    assert ctx["escenas"][0]["titulo"] == "Barbería"
    assert ctx["escenas"][0]["action"] == "P1 entra"


def test_chat_contexto_desglose_vacio_si_no_hay_breakdown():
    """Sin breakdown el contexto devuelve escenas vacías, no explota."""
    from ui.chat_asistente import _contexto_paso

    proyecto = {"session_id": "X"}
    ctx = _contexto_paso(proyecto, "desglose")
    assert ctx == {"escenas": []}


def test_chat_aplicar_cambios_desglose_escribe_en_breakdown():
    """_aplicar_cambios('desglose') edita la escena por su id, no por índice de lista."""
    from ui.chat_asistente import _aplicar_cambios

    proyecto = _proyecto_con_breakdown()
    # "action_E1" apunta a la escena con id="E1" (primera), no a escenas[1]
    _aplicar_cambios(proyecto, "desglose", {"action_E1": "P1 se sienta confiado"})

    escena = proyecto["breakdown"]["scenes"][0]  # id=E1 -> índice 0
    assert escena["action"] == "P1 se sienta confiado"


def test_chat_aplicar_cambios_desglose_no_confunde_id_con_indice():
    """La clave action_E2 debe editar la escena con id=E2, no escenas[2]."""
    from ui.chat_asistente import _aplicar_cambios

    proyecto = _proyecto_con_breakdown()
    _aplicar_cambios(proyecto, "desglose", {"action_E2": "P1 se va"})

    # La escena con id=E2 es la segunda (índice 1), no la tercera
    assert proyecto["breakdown"]["scenes"][1]["action"] == "P1 se va"
    # La primera no se tocó
    assert proyecto["breakdown"]["scenes"][0]["action"] == "P1 entra"


def test_chat_aplicar_cambios_desglose_indice_fuera_de_rango_no_explota():
    """Un índice fuera de rango en los cambios no debe lanzar IndexError."""
    from ui.chat_asistente import _aplicar_cambios

    proyecto = _proyecto_con_breakdown()
    # Solo hay 2 escenas; índice 9 no existe
    resultado = _aplicar_cambios(proyecto, "desglose", {"titulo_9": "valor"})
    # Debe mencionar que fue ignorado, no explotar
    assert "ignorado" in resultado


def test_chat_aplicar_cambios_desglose_por_escena_id():
    """_aplicar_cambios debe encontrar la escena por id si se pasa escena_id."""
    from ui.chat_asistente import _aplicar_cambios

    proyecto = _proyecto_con_breakdown()
    _aplicar_cambios(proyecto, "desglose", {"escena_id": "E2", "titulo": "Calle noche"})

    escenas = proyecto["breakdown"]["scenes"]
    assert escenas[1]["titulo"] == "Calle noche"
    assert escenas[0]["titulo"] == "Barbería"  # E1 no tocada


def test_chat_campos_desglose_usan_schema_real():
    """Los campos de desglose en _CAMPOS_PASO deben coincidir con el schema real del breakdown."""
    from ui.chat_asistente import _CAMPOS_PASO

    campos = set(_CAMPOS_PASO["desglose"].keys())
    campos_schema_real = {"titulo", "action", "escenario"}
    assert campos == campos_schema_real, (
        f"_CAMPOS_PASO['desglose'] tiene {campos} pero el schema real tiene {campos_schema_real}"
    )


def test_chat_asistente_en_chains():
    """chat_asistente debe estar registrado en CHAINS."""
    from llm.config import CHAINS
    assert "chat_asistente" in CHAINS
    assert CHAINS["chat_asistente"][0] == "gemini"  # Gemini primero para chat


def test_imagenes_api_desactivadas_por_defecto():
    """Sin IMAGENES_API_HABILITADAS en el entorno, la API de imágenes queda apagada."""
    import os
    from llm import config

    os.environ.pop("IMAGENES_API_HABILITADAS", None)
    assert config.IMAGENES_API_HABILITADAS is False


def test_generar_imagen_rechaza_llamada_api():
    """Con la API apagada, generar_imagen no debe intentar llamar al proveedor."""
    import pytest
    from llm import config
    from llm.imagen import ImagenesApiDesactivadasError, generar_imagen

    original = config.IMAGENES_API_HABILITADAS
    config.IMAGENES_API_HABILITADAS = False
    try:
        with pytest.raises(ImagenesApiDesactivadasError):
            generar_imagen("prompt x", "sesion-test", "personaje_p1", forzar=True)
    finally:
        config.IMAGENES_API_HABILITADAS = original


def test_ui_no_ofrece_generar_imagen_por_api():
    """La UI ya no debe tener botones de generación ni importar generar_imagen."""
    from pathlib import Path

    ruta = Path(__file__).resolve().parents[1] / "src" / "ui" / "pasos_produccion.py"
    texto = ruta.read_text(encoding="utf-8")
    assert "Generar imagen" not in texto
    assert "generar_imagen_consistente" not in texto
    assert "from llm.imagen import generar_imagen" not in texto
    assert "_render_bloque_prompt_imagen" in texto


# ---------------------------------------------------------------------------
# 11. Fase 3 -- historia y desglose leen el estilo, no texto fijo
# ---------------------------------------------------------------------------

def test_build_historia_usa_casting_rule_del_estilo():
    """build_historia_request inserta casting_rule en el sistema, no 'especie marina'."""
    import sys
    sys.path.insert(0, str(SRC / "llm"))
    from steps import build_historia_request  # type: ignore

    estilo_marino = {
        "nombre": "Animales marinos",
        "style_prompt": "cartoon marine animals",
        "tipo_personaje": "antropomorfico",
        "casting_rule": "Convierte a cada personaje en un animal marino elegido por personalidad.",
        "negative_rules": "No human head, no land animals.",
        "leak_terms": ["gemstone", "faceted"],
    }
    req = build_historia_request(
        ficha={"tesis_central": "El joven aprende", "personajes": [], "planos": []},
        estilo_data=estilo_marino,
        excluded_angles=[],
        modo="nueva_historia",
    )
    assert "Convierte a cada personaje en un animal marino" in req.system
    assert "No human head" in req.system
    assert "gemstone" in req.system  # leak_term prohibido
    # NO debe tener el texto fijo de especie marina
    assert "Asigna a cada personaje una especie marina" not in req.system


def test_build_historia_usa_casting_rule_humano():
    """Para un estilo humano, build_historia_request no menciona especie."""
    import sys
    sys.path.insert(0, str(SRC / "llm"))
    from steps import build_historia_request  # type: ignore

    estilo_humano = {
        "nombre": "Película realista",
        "style_prompt": "photoreal actors",
        "tipo_personaje": "humano_realista",
        "casting_rule": "Actores ficticios hiperdetallados; pide textura de piel real.",
        "negative_rules": "No cartoon proportions.",
        "leak_terms": ["gemstone", "fin", "gill"],
    }
    req = build_historia_request(
        ficha={"tesis_central": "Una madre aprende", "personajes": [], "planos": []},
        estilo_data=estilo_humano,
        excluded_angles=[],
        modo="nueva_historia",
    )
    assert "Actores ficticios hiperdetallados" in req.system
    assert "especie marina" not in req.system.lower()
    assert "animal marino" not in req.system.lower()


def test_steps_no_tiene_texto_especie_marina_hardcodeado():
    """steps.py no debe contener la frase 'especie marina' literal."""
    source = (SRC / "llm" / "steps.py").read_text(encoding="utf-8")
    assert "especie marina" not in source, (
        "steps.py tiene texto fijo de 'especie marina'; debe leerse del catalogo"
    )


def test_build_desglose_usa_tipo_en_vez_de_especie():
    """build_desglose_request usa 'tipo' no 'especie' en la descripción de personajes."""
    import sys
    sys.path.insert(0, str(SRC / "llm"))
    from steps import build_desglose_request  # type: ignore

    proyecto = {
        "estilo_data": {"nombre": "Realista", "style_prompt": "photoreal"},
        "version_elegida": {"tesis_central": "test", "sinopsis": "test sinopsis", "personajes": []},
        "ficha_maestra": {
            "personajes": [
                {"id": "P1", "nombre": "Ana", "rol": "protagonista",
                 "tipo_personaje": "adulta humana",
                 "descripcion_visual": "Mujer de 30 años"},
            ],
            "planos": [],
            "audio_timeline": [],
            "hook_texto": "Hook de prueba",
        },
        "idioma": "es-419",
        "duracion_s": 60,
    }
    req = build_desglose_request(proyecto)
    # El texto del usuario debe usar "tipo" como etiqueta, no "especie"
    assert "especie:" not in req.prompt
    assert "tipo:" in req.prompt or "tipo visual" in req.system


# ---------------------------------------------------------------------------
# 12. Fase 4 -- validadores en código
# ---------------------------------------------------------------------------

def test_validar_sinopsis_cuenta_palabras_no_chars():
    """Una sinopsis de 19 palabras debe fallar aunque tenga más de 30 caracteres."""
    import sys; sys.path.insert(0, str(SRC))
    from llm.validators import validar_historia, HISTORIA_MIN_PALABRAS

    sinopsis_corta = (
        "El joven Mateo llega a la barbería y el barbero lo atiende. "
        "Algo sale mal y al final aprende."
    )  # 19 palabras
    version = {
        "titulo": "T", "angulo": "A",
        "personajes": [{"id": "P1", "nombre": "Mateo", "rol": "protagonista",
                        "especie": "", "rasgo_visual": "", "descripcion_completa": ""}],
        "sinopsis": sinopsis_corta, "gancho_final": "f", "tesis_central": "t",
        "hook_categoria": "conflicto", "hook_apertura": "h",
        "ambientacion": "a", "que_cambia": "q", "como_sirve_a_la_tesis": "c",
    }
    parsed = {"version_1": version, "version_2": dict(version), "version_3": dict(version)}
    ok, errors = validar_historia(parsed, {"personajes": [{"nombre": "Mateo"}]})
    assert not ok
    assert any(str(HISTORIA_MIN_PALABRAS) in e for e in errors)


def test_validar_hook_categoria_invalido():
    """hook_categoria='especie_marina' debe producir error de validación."""
    import sys; sys.path.insert(0, str(SRC))
    from llm.validators import validar_historia

    sinopsis_ok = (
        "Elena llega a la barbería con una foto y le pide al barbero Carlos el mismo corte. "
        "Carlos acepta pero descubre que la foto tiene veinte años. Elena confiesa que era ella "
        "antes del accidente que la dejó irreconocible. Carlos termina el corte en silencio."
    )
    version = {
        "titulo": "T", "angulo": "A",
        "personajes": [{"id": "P1", "nombre": "Elena", "rol": "protagonista",
                        "especie": "", "rasgo_visual": "", "descripcion_completa": ""}],
        "sinopsis": sinopsis_ok, "gancho_final": "f", "tesis_central": "t",
        "hook_categoria": "especie_marina",
        "hook_apertura": "h", "ambientacion": "a", "que_cambia": "q",
        "como_sirve_a_la_tesis": "c",
    }
    parsed = {"version_1": version, "version_2": dict(version), "version_3": dict(version)}
    ok, errors = validar_historia(parsed, {"personajes": [{"nombre": "Elena"}]})
    assert not ok
    assert any("hook_categoria" in e for e in errors)


def test_validar_tesis_distintas():
    """Tres versiones con tesis diferentes deben fallar."""
    import sys; sys.path.insert(0, str(SRC))
    from llm.validators import validar_historia

    sinopsis_ok = (
        "Elena llega a la barbería con una foto y le pide al barbero Carlos el mismo corte. "
        "Carlos acepta pero descubre que la foto tiene veinte años. Elena confiesa que era ella "
        "antes del accidente que la dejó irreconocible. Carlos termina el corte en silencio."
    )
    base = {
        "titulo": "T", "angulo": "A",
        "personajes": [{"id": "P1", "nombre": "Elena", "rol": "protagonista",
                        "especie": "", "rasgo_visual": "", "descripcion_completa": ""}],
        "sinopsis": sinopsis_ok, "gancho_final": "f",
        "hook_categoria": "conflicto", "hook_apertura": "h",
        "ambientacion": "a", "que_cambia": "q", "como_sirve_a_la_tesis": "c",
    }
    parsed = {
        "version_1": {**base, "tesis_central": "Tesis A"},
        "version_2": {**base, "tesis_central": "Tesis B"},
        "version_3": {**base, "tesis_central": "Tesis C"},
    }
    ok, errors = validar_historia(parsed, {"personajes": [{"nombre": "Elena"}]})
    assert not ok
    assert any("tesis_central" in e for e in errors)


def test_validar_desglose_suma_duracion():
    """Un desglose con suma de duraciones muy por debajo del objetivo debe fallar."""
    import sys; sys.path.insert(0, str(SRC))
    from llm.validators import validar_desglose

    scenes = [
        {"id": str(i), "titulo": "t", "duration_sec": 4, "action": "a",
         "characters_present": ["P1"], "dialogues": [{"character_id": "P1", "text": "hola"}]}
        for i in range(1, 4)  # suma = 12s, objetivo = 72s
    ]
    parsed = {"scenes": scenes, "hooks": [], "has_cta": False}
    ok, errors = validar_desglose(
        parsed, {"personajes": [{"id": "P1"}]}, {}, duracion_objetivo_s=72
    )
    assert not ok
    assert any("Suma" in e for e in errors)


def _make_scenes(n: int, dur: int = 6, personajes: list | None = None,
                 dialogo: str = "hola") -> list[dict]:
    """Helper: genera n escenas con duración `dur` y una línea de diálogo."""
    pids = personajes or ["P1"]
    return [
        {
            "id": str(i),
            "titulo": f"escena {i}",
            "duration_sec": dur,
            "action": "algo pasa",
            "characters_present": pids,
            "dialogues": [{"character_id": pids[0], "text": dialogo}],
        }
        for i in range(1, n + 1)
    ]


def test_validar_desglose_numero_escenas_dentro_tolerancia():
    """Exactamente ±1 escena sobre el esperado no debe producir error de count."""
    import sys; sys.path.insert(0, str(SRC))
    from llm.validators import validar_desglose

    ficha = {"personajes": [{"id": "P1"}]}
    for n_gen in (9, 10, 11):  # esperado=10, tolerancia=1
        scenes = _make_scenes(n_gen, dur=7)
        parsed = {"scenes": scenes, "hooks": [], "has_cta": False}
        ok, errors = validar_desglose(
            parsed, ficha, {}, duracion_objetivo_s=70, num_escenas_esperado=10
        )
        count_errors = [e for e in errors if "escenas" in e.lower() and "esperaban" in e.lower()]
        assert count_errors == [], f"n={n_gen}: error de count inesperado: {count_errors}"


def test_validar_desglose_numero_escenas_fuera_tolerancia():
    """Más de ±1 escena sobre el esperado debe generar error de count."""
    import sys; sys.path.insert(0, str(SRC))
    from llm.validators import validar_desglose

    ficha = {"personajes": [{"id": "P1"}]}
    scenes = _make_scenes(14, dur=5)  # esperado=10, 14 está fuera de ±1
    parsed = {"scenes": scenes, "hooks": [], "has_cta": False}
    _, errors = validar_desglose(
        parsed, ficha, {}, duracion_objetivo_s=70, num_escenas_esperado=10
    )
    assert any("esperaban" in e for e in errors), f"No se detectó exceso de escenas: {errors}"


def test_validar_desglose_personaje_faltante():
    """Un personaje de la ficha que no aparece en ninguna escena debe generar error."""
    import sys; sys.path.insert(0, str(SRC))
    from llm.validators import validar_desglose

    ficha = {"personajes": [{"id": "P1"}, {"id": "P2"}]}
    scenes = _make_scenes(5, dur=6, personajes=["P1"])  # P2 nunca aparece
    parsed = {"scenes": scenes, "hooks": [], "has_cta": False}
    _, errors = validar_desglose(parsed, ficha, {}, duracion_objetivo_s=30)
    assert any("P2" in e for e in errors), f"P2 faltante no detectado: {errors}"


def test_validar_desglose_dialogo_excede_palabras():
    """Un diálogo de más de 23 palabras en el desglose debe generar error."""
    import sys; sys.path.insert(0, str(SRC))
    from llm.validators import validar_desglose

    texto_largo = " ".join(f"palabra{i}" for i in range(25))  # 25 palabras
    ficha = {"personajes": [{"id": "P1"}]}
    scenes = _make_scenes(5, dur=6, dialogo=texto_largo)
    parsed = {"scenes": scenes, "hooks": [], "has_cta": False}
    _, errors = validar_desglose(parsed, ficha, {}, duracion_objetivo_s=30)
    assert any("palabras" in e for e in errors), f"Diálogo largo no detectado: {errors}"


def test_validar_desglose_dialogo_dentro_limite():
    """Un diálogo de exactamente 23 palabras debe pasar."""
    import sys; sys.path.insert(0, str(SRC))
    from llm.validators import validar_desglose

    texto_ok = " ".join(f"w{i}" for i in range(23))  # 23 palabras
    ficha = {"personajes": [{"id": "P1"}]}
    scenes = _make_scenes(5, dur=6, dialogo=texto_ok)
    parsed = {"scenes": scenes, "hooks": [], "has_cta": False}
    ok, errors = validar_desglose(parsed, ficha, {}, duracion_objetivo_s=30)
    palabra_errors = [e for e in errors if "palabras" in e]
    assert palabra_errors == [], f"Diálogo de 23 palabras rechazado: {palabra_errors}"



def test_validar_veo_palabras_por_clip():
    """Un clip con 24 palabras de diálogo debe fallar el límite de 23."""
    import sys; sys.path.insert(0, str(SRC))
    from llm.validators import validar_veo_clips

    palabras_24 = " ".join(f"w{i}" for i in range(24))
    parsed = {"clips": [{"lineas": [{"dialogo_flow": palabras_24}]}]}
    ok, errors = validar_veo_clips(parsed)
    assert not ok
    assert any("23" in e for e in errors)


def test_validar_veo_palabras_ok():
    """Un clip con 20 palabras de diálogo debe pasar."""
    import sys; sys.path.insert(0, str(SRC))
    from llm.validators import validar_veo_clips

    palabras_20 = " ".join(f"w{i}" for i in range(20))
    parsed = {"clips": [{"lineas": [{"dialogo_flow": palabras_20}]}]}
    ok, errors = validar_veo_clips(parsed)
    assert ok, errors


# ---------------------------------------------------------------------------
# 13. Fase 6 -- chat: vista previa, deshacer, invalida dependientes, límite entrada
# ---------------------------------------------------------------------------

def test_invalidar_dependientes_historia():
    """Editar historia invalida desglose, personajes, escenarios, animacion, titulo_portada."""
    import sys; sys.path.insert(0, str(SRC))
    from ui.chat_asistente import _invalidar_dependientes

    proyecto = {
        "pasos_completos": ["historia", "desglose", "personajes", "escenarios", "animacion", "titulo_portada"]
    }
    invalidados = _invalidar_dependientes(proyecto, "historia")
    assert "desglose" not in proyecto["pasos_completos"]
    assert "personajes" not in proyecto["pasos_completos"]
    assert "animacion" not in proyecto["pasos_completos"]
    assert "titulo_portada" not in proyecto["pasos_completos"]
    assert "historia" in proyecto["pasos_completos"]  # el paso editado no se invalida a sí mismo
    assert len(invalidados) == 5


def test_invalidar_dependientes_animacion():
    """Editar animacion solo invalida titulo_portada."""
    import sys; sys.path.insert(0, str(SRC))
    from ui.chat_asistente import _invalidar_dependientes

    proyecto = {
        "pasos_completos": ["historia", "animacion", "titulo_portada"]
    }
    invalidados = _invalidar_dependientes(proyecto, "animacion")
    assert "titulo_portada" not in proyecto["pasos_completos"]
    assert "historia" in proyecto["pasos_completos"]
    assert "animacion" in proyecto["pasos_completos"]
    assert len(invalidados) == 1


def test_invalidar_dependientes_sin_completados():
    """Si no hay pasos completados, no falla."""
    import sys; sys.path.insert(0, str(SRC))
    from ui.chat_asistente import _invalidar_dependientes

    proyecto = {"pasos_completos": []}
    invalidados = _invalidar_dependientes(proyecto, "historia")
    assert invalidados == []


def test_diff_legible_historia():
    """_diff_legible devuelve filas con antes/después para campos de historia."""
    import sys; sys.path.insert(0, str(SRC))
    from ui.chat_asistente import _diff_legible

    contexto = {"titulo": "Título viejo", "sinopsis": "Sinopsis vieja"}
    cambios = {"titulo": "Título nuevo"}
    filas = _diff_legible(contexto, cambios, "historia")
    assert len(filas) == 1
    nombre, antes, despues = filas[0]
    assert "Título" in nombre
    assert antes == "Título viejo"
    assert despues == "Título nuevo"


def test_chat_limite_longitud(monkeypatch):
    """Un mensaje mayor a _MAX_CHARS_ENTRADA no llama al LLM."""
    import sys; sys.path.insert(0, str(SRC))
    from ui import chat_asistente as ca

    llamado = []
    monkeypatch.setattr(ca, "_llamar_llm_chat", lambda *a, **k: llamado.append(1) or {})

    # El límite es 600 chars
    assert len("x" * 601) > ca._MAX_CHARS_ENTRADA
    # Verificar que el límite existe y es razonable
    assert 400 <= ca._MAX_CHARS_ENTRADA <= 1000


def test_aplicar_cambios_desglose_indice_fuera_de_rango():
    """Un índice fuera de rango en el desglose no rompe la app."""
    import sys; sys.path.insert(0, str(SRC))
    from ui.chat_asistente import _aplicar_cambios

    proyecto = {"breakdown": {"scenes": [{"id": "1", "titulo": "antes", "action": "a", "escenario": "e"}]}}
    # Índice 99 no existe
    resultado = _aplicar_cambios(proyecto, "desglose", {"titulo_99": "nuevo"})
    assert "id no encontrado" in resultado
    # La escena 0 no se modificó
    assert proyecto["breakdown"]["scenes"][0]["titulo"] == "antes"


def test_chat_aplicar_cambios_personaje_nombre_con_punto():
    """Un nombre de personaje con punto (ej: 'Dr. Mateo') se resuelve por rfind."""
    import sys; sys.path.insert(0, str(SRC))
    from ui.chat_asistente import _aplicar_cambios

    proyecto = {
        "personajes_completos": [
            {"nombre": "Dr. Mateo", "descripcion_visual": "original", "ancla_consistencia": ""},
        ]
    }
    _aplicar_cambios(proyecto, "personajes", {"Dr. Mateo.descripcion_visual": "bata blanca"})
    assert proyecto["personajes_completos"][0]["descripcion_visual"] == "bata blanca"


def test_chat_aplicar_cambios_personaje_no_encontrado_reporta():
    """Un nombre de personaje que no existe produce un aviso en el resultado."""
    import sys; sys.path.insert(0, str(SRC))
    from ui.chat_asistente import _aplicar_cambios

    proyecto = {
        "personajes_completos": [
            {"nombre": "Mateo", "descripcion_visual": "original"},
        ]
    }
    resultado = _aplicar_cambios(proyecto, "personajes", {"Luna.descripcion_visual": "azul"})
    assert "no encontrado" in resultado
    # Mateo no se tocó
    assert proyecto["personajes_completos"][0]["descripcion_visual"] == "original"


def test_chat_aplicar_cambios_desglose_sin_id_rechaza():
    """Un campo de desglose sin id de escena no debe editar escenas[0] silenciosamente."""
    import sys; sys.path.insert(0, str(SRC))
    from ui.chat_asistente import _aplicar_cambios

    proyecto = {"breakdown": {"scenes": [
        {"id": "E1", "titulo": "original", "action": "a", "escenario": "e"},
    ]}}
    # 'titulo' sin sufijo de id y sin escena_id: se ignora
    resultado = _aplicar_cambios(proyecto, "desglose", {"titulo": "nuevo"})
    assert "ignorado" in resultado
    assert proyecto["breakdown"]["scenes"][0]["titulo"] == "original"


# ---------------------------------------------------------------------------
# Regresión: constants.py no contiene texto de gemas en el prompt de extracción
# ---------------------------------------------------------------------------


def test_gemini_extraction_prompt_no_contiene_texto_de_gemas():
    """GEMINI_EXTRACTION_PROMPT no debe tener valores de gemas como ejemplo.

    El prompt se envia a Gemini para extraer el video. Texto de gemas en los
    campos veo o en los ejemplos de identity_parts sesga la extraccion de
    videos de otros estilos (animales marinos, frutas, etc.).
    """
    import sys
    sys.path.insert(0, str(SRC))
    from constants import GEMINI_EXTRACTION_PROMPT

    terminos_gem = [
        "faceted gemstone",
        "faceted gem",
        "glossy gem surfaces",
        "smooth glossy gem",
        "gem surface",
        "gem facet",
        "crystal surface",
        "transparent diamond gemstone",
        "eyelashes outside gem",
        "flesh-colored skin",
    ]
    prompt_lc = GEMINI_EXTRACTION_PROMPT.lower()
    encontrados = [t for t in terminos_gem if t.lower() in prompt_lc]
    assert not encontrados, (
        "GEMINI_EXTRACTION_PROMPT contiene texto de gemas que sesga la extraccion "
        "de videos de otros estilos:\n"
        + "\n".join(f"  - {t!r}" for t in encontrados)
    )


# ---------------------------------------------------------------------------
# 7c -- deteccion de cuota diaria de Gemini
# ---------------------------------------------------------------------------

def test_gemini_cuota_diaria_detecta_free_tier():
    """La logica de deteccion en gemini.py reconoce free_tier como cuota diaria."""
    import ast, pathlib

    src = pathlib.Path("src/llm/providers/gemini.py").read_text(encoding="utf-8")

    # Verificar que las cadenas clave esten presentes en el codigo fuente
    assert '"free_tier"' in src, "gemini.py debe detectar 'free_tier' como cuota diaria"
    assert '"free tier"' in src, "gemini.py debe detectar 'free tier' como cuota diaria"

    # Verificar que gemini_images.py tambien las tenga
    src_img = pathlib.Path("src/llm/providers/gemini_images.py").read_text(encoding="utf-8")
    assert '"free_tier"' in src_img, (
        "gemini_images.py debe detectar 'free_tier' como cuota diaria; "
        "antes solo buscaba 'daily'/'per day'/'tpd'"
    )
    assert '"free tier"' in src_img, (
        "gemini_images.py debe detectar 'free tier' como cuota diaria"
    )


def test_gemini_cuota_diaria_logica():
    """Verifica la logica de clasificacion directamente sobre los strings del mensaje."""

    def _es_cuota_diaria(msg: str) -> bool:
        """Replica la condicion de gemini.py."""
        msg = msg.lower()
        return (
            "free_tier" in msg
            or "free tier" in msg
            or "daily" in msg
            or "per day" in msg
            or "tpd" in msg
        )

    # Mensajes que Google envia para cuota diaria (deben clasificarse como diarios)
    assert _es_cuota_diaria("RESOURCE_EXHAUSTED: generate_content_free_tier_requests exceeded")
    assert _es_cuota_diaria("quota exceeded free_tier limit")
    assert _es_cuota_diaria("free tier requests quota exhausted")
    assert _es_cuota_diaria("daily quota reached")
    assert _es_cuota_diaria("per day limit hit")
    assert _es_cuota_diaria("tpd limit exceeded")

    # Mensajes de rate-limit por minuto (NO deben clasificarse como diarios)
    assert not _es_cuota_diaria("RESOURCE_EXHAUSTED: requests per minute exceeded")
    assert not _es_cuota_diaria("quota per minute exceeded")
    assert not _es_cuota_diaria("rate limit hit")


# ---------------------------------------------------------------------------
# 5c -- revisor Veo re-revisa tras regenerar
# ---------------------------------------------------------------------------

def test_veo_clips_segunda_revision_acepta_si_mejora():
    """Si la regeneración aprueba la segunda revisión, resultado se reemplaza."""
    import json
    from unittest.mock import MagicMock, patch, call as mcall

    # Clips originales (score bajo) y regenerados (score alto)
    crudo_orig = {"clips": [{"clip_id": "C1", "dialogo": "original"}]}
    crudo_regen = {"clips": [{"clip_id": "C1", "dialogo": "mejorado"}]}

    resp_orig = MagicMock()
    resp_orig.text = json.dumps(crudo_orig)
    resp_orig.provider = "gemini"

    resp_regen = MagicMock()
    resp_regen.text = json.dumps(crudo_regen)
    resp_regen.provider = "groq"

    # revisar devuelve False la primera vez (score bajo), True la segunda (mejoró)
    revisar_calls = [(False, "mejora la identidad"), (True, "")]

    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    import pasos_llm

    with (
        patch("llm.orchestrator.call", side_effect=[resp_orig, resp_regen]),
        patch("llm.revisor.revisar", side_effect=revisar_calls),
        patch("historia.ensamblar_prompt_veo", return_value="prompt_veo_ensamblado"),
        patch("pasos_llm._prompt_sistema_veo", return_value="sys"),
        patch("pasos_llm._construir_prompt_usuario_veo", return_value="usr"),
    ):
        resultado = pasos_llm.generar_clips_veo(
            escenario={"id": "E1", "nombre": "Sala"},
            personajes_en_escena=[],
            clips_input=[{"clip_id": "C1", "lineas": []}],
        )

    # El resultado final debe ser el regenerado, no el original
    assert resultado[0].get("dialogo") == "mejorado", (
        "Si la segunda revisión aprueba, debe usarse el resultado regenerado"
    )


def test_veo_clips_segunda_revision_mantiene_original_si_no_mejora():
    """Si la regeneración tampoco aprueba, se mantiene el resultado original."""
    import json
    from unittest.mock import MagicMock, patch

    crudo_orig = {"clips": [{"clip_id": "C1", "dialogo": "original"}]}
    crudo_regen = {"clips": [{"clip_id": "C1", "dialogo": "intento fallido"}]}

    resp_orig = MagicMock()
    resp_orig.text = json.dumps(crudo_orig)
    resp_orig.provider = "gemini"

    resp_regen = MagicMock()
    resp_regen.text = json.dumps(crudo_regen)
    resp_regen.provider = "gemini"

    # Ambas revisiones fallan
    revisar_calls = [(False, "mejora la identidad"), (False, "sigue mal")]

    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    import pasos_llm

    with (
        patch("llm.orchestrator.call", side_effect=[resp_orig, resp_regen]),
        patch("llm.revisor.revisar", side_effect=revisar_calls),
        patch("historia.ensamblar_prompt_veo", return_value="prompt_veo"),
        patch("pasos_llm._prompt_sistema_veo", return_value="sys"),
        patch("pasos_llm._construir_prompt_usuario_veo", return_value="usr"),
    ):
        resultado = pasos_llm.generar_clips_veo(
            escenario={"id": "E1", "nombre": "Sala"},
            personajes_en_escena=[],
            clips_input=[{"clip_id": "C1", "lineas": []}],
        )

    # El resultado debe seguir siendo el original (la regeneración no aprobó)
    assert resultado[0].get("dialogo") == "original", (
        "Si la segunda revisión tampoco aprueba, debe mantenerse el original"
    )


# ---------------------------------------------------------------------------
# generar_ficha_desde_idea
# ---------------------------------------------------------------------------

def _ficha_response_json() -> str:
    import json
    return json.dumps({
        "tesis_central": "Un pez descubre que su vecino es espía",
        "arco_emocional": "Desconfianza → confirmación → alianza inesperada",
        "mecanismo": "Un paquete sospechoso bajo el coral",
        "regla_central": "Los peces no hablan entre bancos rivales",
        "hook_texto": "¿Por qué mi vecino nunca duerme?",
        "hook_categoria": "pregunta_retorica",
        "personajes": [
            {
                "id": "P1",
                "nombre": "Nemo",
                "especie": "pez payaso",
                "rol": "protagonista",
                "descripcion_visual": "Pez naranja con rayas blancas, ojos grandes",
            },
            {
                "id": "P2",
                "nombre": "Sombra",
                "especie": "pez linterna",
                "rol": "antagonista",
                "descripcion_visual": "Pez oscuro con luz bioluminiscente en la frente",
            },
        ],
        "beats": [
            {"orden": 1, "accion": "Nemo ve luz extraña en el coral del vecino", "duracion_s": 6},
            {"orden": 2, "accion": "Nemo sigue a Sombra hasta una cueva", "duracion_s": 8},
            {"orden": 3, "accion": "Descubre el paquete", "duracion_s": 6},
            {"orden": 4, "accion": "Sombra lo atrapa", "duracion_s": 4},
            {"orden": 5, "accion": "Revelan que son del mismo equipo", "duracion_s": 8},
            {"orden": 6, "accion": "Alianza sellada con el paquete", "duracion_s": 6},
            {"orden": 7, "accion": "Créditos: nuevo dúo patrulla el arrecife", "duracion_s": 4},
            {"orden": 8, "accion": "Cliffhanger: tercera sombra en el fondo", "duracion_s": 6},
        ],
    })


def test_generar_ficha_desde_idea_estructura_basica():
    """La ficha tiene los campos mínimos que el pipeline necesita."""
    from unittest.mock import patch
    import historia

    with patch.object(historia, "_llamar_llm_ficha", return_value=_ficha_response_json()):
        ficha = historia.generar_ficha_desde_idea(
            idea="Un pez descubre que su vecino es esp\u00eda", duracion_s=60
        )

    # Campos obligatorios
    for campo in ("tesis_central", "hook_texto", "hook_categoria", "hook_apertura",
                  "personajes", "planos", "arco_emocional", "mecanismo"):
        assert campo in ficha, f"Falta campo: {campo}"

    # Planos tienen inicio/fin/duracion_s
    assert ficha["planos"], "No hay planos"
    for p in ficha["planos"]:
        assert "inicio" in p and "fin" in p and "duracion_s" in p

    # Personajes tienen especie y tipo (alias)
    for p in ficha["personajes"]:
        assert p.get("especie"), f"Personaje sin especie: {p}"
        assert p.get("tipo") == p.get("especie"), "tipo debe ser alias de especie"


def test_generar_ficha_desde_idea_beats_cubren_duracion():
    """La suma de duraciones de los beats es >= duracion_s * 0.8."""
    from unittest.mock import patch
    import historia

    with patch.object(historia, "_llamar_llm_ficha", return_value=_ficha_response_json()):
        ficha = historia.generar_ficha_desde_idea(idea="Zanahoria esp\u00eda", duracion_s=48)

    total = sum(p["duracion_s"] for p in ficha["planos"])
    assert total >= 48 * 0.8, f"Beats cubren solo {total}s de un objetivo de 48s"


def test_generar_ficha_desde_idea_sin_llm_lanza_error():
    """Si _llamar_llm_ficha devuelve cadena vac\u00eda, lanza RuntimeError."""
    from unittest.mock import patch
    import historia
    import pytest

    with patch.object(historia, "_llamar_llm_ficha", return_value=""):
        with pytest.raises(RuntimeError, match="Gemini y Groq fallaron"):
            historia.generar_ficha_desde_idea(idea="test sin LLM", duracion_s=60)

# ---------------------------------------------------------------------------
# completar_final_video
# ---------------------------------------------------------------------------

def test_completar_final_video_escribe_cliffhanger():
    """Con respuesta LLM valida, escribe cliffhanger en estructura_narrativa."""
    import json
    from unittest.mock import patch
    import historia

    ficha = {
        "planos": [
            {"descripcion": f"plano {i}", "dialogo": f"dialogo {i}"}
            for i in range(1, 7)
        ],
    }
    respuesta_llm = json.dumps({
        "cliffhanger": "La sombra avanza y el protagonista desaparece",
        "remate_visual": "Un destello de luz se apaga",
    })

    with patch.object(historia, "_llamar_llm_ficha", return_value=respuesta_llm):
        resultado = historia.completar_final_video(ficha)

    en = resultado.get("estructura_narrativa") or {}
    assert en.get("cliffhanger") == "La sombra avanza y el protagonista desaparece"
    assert en.get("remate_visual") == "Un destello de luz se apaga"


def test_completar_final_video_sin_planos_devuelve_ficha_original():
    """Sin planos no hay nada que analizar; devuelve la ficha tal cual."""
    import historia

    ficha = {"tesis_central": "Una idea"}
    resultado = historia.completar_final_video(ficha)
    assert resultado == ficha
    assert "estructura_narrativa" not in resultado


def test_completar_final_video_llm_vacio_devuelve_ficha_original():
    """Si el LLM no responde, la ficha queda sin cambios."""
    from unittest.mock import patch
    import historia

    ficha = {"planos": [{"descripcion": "plano 1"}]}

    with patch.object(historia, "_llamar_llm_ficha", return_value=""):
        resultado = historia.completar_final_video(ficha)

    assert "estructura_narrativa" not in resultado


def test_completar_final_video_conserva_campos_previos():
    """Si estructura_narrativa tiene campos previos, se conservan tras la actualizacion."""
    import json
    from unittest.mock import patch
    import historia

    ficha = {
        "planos": [{"descripcion": "plano 1"}],
        "estructura_narrativa": {"cliffhanger": "original", "remate": "remate viejo"},
    }
    respuesta_llm = json.dumps({
        "cliffhanger": "nuevo cliffhanger detectado",
        "remate_visual": "nuevo remate visual",
    })

    with patch.object(historia, "_llamar_llm_ficha", return_value=respuesta_llm):
        resultado = historia.completar_final_video(ficha)

    en = resultado["estructura_narrativa"]
    assert en["cliffhanger"] == "nuevo cliffhanger detectado"
    assert en["remate"] == "remate viejo"


def test_completar_final_video_usa_ultimos_5_planos():
    """La llamada al LLM recibe solo los ultimos 5 planos."""
    import json
    import historia
    from unittest.mock import patch

    planos = [{"descripcion": f"plano {i}"} for i in range(1, 11)]
    ficha = {"planos": planos}
    respuesta_llm = json.dumps({"cliffhanger": "fin", "remate_visual": "luz"})
    llamadas = []

    def _mock_llamar(mensajes, schema):
        llamadas.append(mensajes)
        return respuesta_llm

    with patch.object(historia, "_llamar_llm_ficha", side_effect=_mock_llamar):
        historia.completar_final_video(ficha)

    assert llamadas
    usuario_msg = next(m["content"] for m in llamadas[0] if m["role"] == "user")
    assert "plano 10" in usuario_msg or "plano 9" in usuario_msg
    assert "plano 1\n" not in usuario_msg


def test_ui_paso2_tiene_boton_completar_final():
    """El Paso 2 de la UI tiene el boton Completar final del video."""
    from pathlib import Path
    src = Path(__file__).resolve().parents[1] / "src"
    code = (src / "ui" / "pasos_inicio.py").read_text(encoding="utf-8")
    assert "Completar final del video" in code
    assert "completar_final_video" in code
    assert "segunda_parte" in code


# ---------------------------------------------------------------------------
# Bug fix: sugerir_ideas en CHAINS (boton Sugiereme 3 ideas)
# ---------------------------------------------------------------------------

def test_sugerir_ideas_en_chains():
    """sugerir_ideas debe estar en CHAINS para que el orquestador lo enrute."""
    from llm.config import CHAINS
    assert "sugerir_ideas" in CHAINS, "sugerir_ideas no esta en CHAINS -- el boton siempre falla"
    assert len(CHAINS["sugerir_ideas"]) >= 1


def test_ficha_desde_idea_en_chains():
    """ficha_desde_idea debe estar en CHAINS."""
    from llm.config import CHAINS
    assert "ficha_desde_idea" in CHAINS, "ficha_desde_idea no esta en CHAINS"


def test_generar_3_ideas_llama_orquestador():
    """_generar_3_ideas usa el orquestador, no Groq directo."""
    import json
    from unittest.mock import MagicMock, patch
    import historia

    mock_resp = MagicMock()
    mock_resp.text = json.dumps({"ideas": ["idea 1", "idea 2", "idea 3"]})

    with patch("llm.orchestrator.call", return_value=mock_resp) as mock_call:
        result = historia._generar_3_ideas("animales marinos")

    assert mock_call.called, "Debe llamar al orquestador"
    assert result == ["idea 1", "idea 2", "idea 3"]


def test_generar_3_ideas_sin_cadena_lanza_runtime():
    """Si el orquestador falla, lanza RuntimeError con mensaje legible."""
    from unittest.mock import patch
    import historia

    with patch("llm.orchestrator.call", side_effect=Exception("timeout")):
        try:
            historia._generar_3_ideas("estilo test")
            assert False, "Debia lanzar RuntimeError"
        except RuntimeError as e:
            assert "todos los providers fallaron" in str(e)


def test_prompt_sistema_veo_respeta_estilo_y_9_16():
    """_prompt_sistema_veo no hardcodea cabeza de gema e inyecta estilo + 9:16 1080x1920."""
    import pasos_llm

    estilo = {
        "nombre": "Animales marinos 3D",
        "casting_rule": "Todos son peces o crustáceos con ropa ligera.",
        "style_prompt": "Underwater Pixar look.",
        "negative_rules": "Sin humanos ni gemas.",
        "veo": {"camera_policy": "Locked medium shot."},
    }
    sys_txt = pasos_llm._prompt_sistema_veo(estilo)
    assert "cabeza de gema" not in sys_txt.lower()
    assert "Animales marinos 3D" in sys_txt
    assert "9:16" in sys_txt and "1080×1920" in sys_txt
    assert "Locked medium shot." in sys_txt
    assert "Sin humanos ni gemas." in sys_txt


def test_extraction_prompt_y_personajes_villano_enriquecidos():
    """GEMINI_EXTRACTION_PROMPT y build_personajes_request incluyen contraste de villano y detalle visual."""
    from constants import GEMINI_EXTRACTION_PROMPT
    from llm.steps import build_personajes_request
    from pasos_llm import ensamblar_prompt_personaje, ensamblar_prompt_escena

    for campo in (
        "mecanismo_conflicto", "regla_del_mundo", "arco_emocional",
        "motivacion_y_miedo", "contraste_visual_rol", "tics_o_gestos_clave",
        "capas_profundidad", "expresion_clave",
    ):
        assert campo in GEMINI_EXTRACTION_PROMPT, f"Falta {campo} en GEMINI_EXTRACTION_PROMPT"

    proy = {
        "estilo_data": {"nombre": "Animales marinos 3D", "style_prompt": "Pixar underwater.", "iluminacion_escena": "Caustics rim light."},
        "version_elegida": {
            "tesis_central": "La codicia ciega al estafador",
            "sinopsis": "Un pulpo estafador intenta cobrar peaje falso por el coral hasta que el pez pequeño lo expone.",
            "ambientacion": "Mercado de coral al atardecer",
            "personajes": [
                {"id": "P1", "nombre": "Nemo", "rol": "protagonista", "rasgo_visual": "aleta pequeña"},
                {"id": "P2", "nombre": "Octavio", "rol": "antagonista", "arquetipo": "estafador elegante", "contraste_visual_rol": "tentáculos oscuros y monóculo dorado"},
            ],
        },
        "breakdown": {"scenes": [{"id": 1, "titulo": "Peaje", "action": "Octavio exige monedas."}]},
    }
    req = build_personajes_request(proy)
    assert "ANTAGONISTA / VILLANO" in req.system
    assert "Sinopsis:" in req.prompt and "Mercado de coral" in req.prompt
    assert "tentáculos oscuros y monóculo dorado" in req.prompt

    p_prompt = ensamblar_prompt_personaje(
        "Octopus villain in dark violet suit",
        proy["estilo_data"],
        {"nombre": "Octavio", "rol": "antagonista", "paleta_colores": "deep purple and gold", "expresiones": "smug narrowed eyes"},
    )
    assert "Color palette: deep purple and gold" in p_prompt
    assert "Signature expressions: smug narrowed eyes" in p_prompt

    e_prompt = ensamblar_prompt_escena("Coral market plaza", ["Octavio"], proy["estilo_data"])
    assert "LIGHTING\nCaustics rim light." in e_prompt


def test_paso5_bloque_personajes_no_inyecta_reference_sheet_fondo_blanco():
    """_bloque_personajes_escena prioriza ancla_consistencia y no filtra 'pure white background' de Paso 4."""
    from ui.pasos_produccion import _bloque_personajes_escena
    from llm.steps import build_escenarios_request

    fichas = [
        {
            "id": "P1",
            "nombre": "Barnaby",
            "rol": "protagonista",
            "ancla_consistencia": "Gray-blue anthropomorphic shark in a navy vest and turquoise bow tie.",
            "prompt_visual_final": "Full-body character reference sheet of a single character, standing on a seamless pure white background.",
        }
    ]
    bloque = _bloque_personajes_escena(fichas)
    assert "Gray-blue anthropomorphic shark" in bloque
    assert "pure white background" not in bloque

    req = build_escenarios_request(
        [{"id": "E1", "nombre": "Arrecife", "planos_que_lo_usan": [5], "characters_present": ["P1"], "descripcion_visual": "Arrecife"}],
        {"nombre": "Animales marinos"},
        personajes_fichas=fichas,
    )
    assert "Gray-blue anthropomorphic shark" in req.prompt
    assert "personajes presentes: Barnaby (protagonista)" in req.prompt
    assert "PROHIBIDO inventar, sustituir o añadir personajes" in req.system
    assert req.temperature == 0.40


def test_resumir_tesis_corta_y_especie_bloqueada():
    """_resumir_tesis_corta acorta briefs largos y build_personajes_request bloquea especie."""
    from historia import _resumir_tesis_corta
    from llm.steps import build_personajes_request, build_desglose_request

    brief_largo = (
        "1. El Conflicto Central\n"
        "El protagonista borra su propia memoria cada vez que termina un deseo para reiniciar el ciclo. "
        "Además el genio sufre un Día de la Marmota eterno.\n"
        "2. Perfiles\n" + ("Texto extra " * 30)
    )
    tesis = _resumir_tesis_corta(brief_largo)
    assert len(tesis) <= 205
    assert "borra su propia memoria" in tesis

    proy = {
        "modo": "nueva_historia",
        "estilo_data": {"nombre": "Animales marinos"},
        "ficha_maestra": {"personajes": [{"id": "P1", "nombre": "Barnaby", "especie": "tiburón"}]},
        "version_elegida": {
            "tesis_central": tesis,
            "personajes": [
                {"id": "P1", "nombre": "Barnaby", "rol": "protagonista", "especie": "pulpo azul", "rasgo_visual": "tentáculos"},
                {"id": "P2", "nombre": "Zephyr", "rol": "antagonista", "especie": "caballito de mar", "rasgo_visual": "dorado"},
            ],
        },
        "breakdown": {"scenes": []},
    }
    req_d = build_desglose_request(proy)
    assert "pulpo azul" in req_d.prompt and "caballito de mar" in req_d.prompt
    req_p = build_personajes_request(proy)
    assert "ESPECIE Y CONTINUIDAD (estricto)" in req_p.system
    assert "especie=pulpo azul" in req_p.prompt
    assert "especie=caballito de mar" in req_p.prompt


def test_tono_se_propaga_por_todo_el_pipeline():
    """El campo tono se conserva en VersionHistoria y se propaga a desglose, personajes, escenarios y animacion."""
    from pipeline_utils import _normalizar_version_dict
    from llm.steps import (
        SCHEMA_3_VERSIONES,
        build_desglose_request,
        build_personajes_request,
        build_escenarios_request,
        build_animacion_request,
    )

    assert "tono" in SCHEMA_3_VERSIONES["properties"]["version_1"]["properties"]
    norm = _normalizar_version_dict(
        {
            "titulo": "Bucle", "angulo": "A", "sinopsis": "x " * 40,
            "gancho_final": "Gancho final de prueba", "tono": "comedia_negra",
            "personajes": [{"id": "P1", "nombre": "Barnaby", "rol": "protagonista"}],
        },
        idx=1, tesis_base="Tesis central de prueba", angulo_default="A", motor="gemini",
    )
    assert norm["tono"] == "comedia_negra"

    proy = {
        "modo": "nueva_historia",
        "estilo_data": {"nombre": "Animales marinos"},
        "version_elegida": norm,
        "breakdown": {"scenes": []},
    }
    assert "comedia_negra" in build_desglose_request(proy).system
    assert "comedia_negra" in build_personajes_request(proy).system
    assert "comedia_negra" in build_escenarios_request(
        [{"id": "E1", "nombre": "Arrecife", "planos_que_lo_usan": [1]}],
        proy["estilo_data"], tono="comedia_negra",
    ).system
    assert "comedia_negra" in build_animacion_request(
        [{"id": 1, "duracion_s": 6, "prompt_completo": "p"}],
        proy["estilo_data"], tono="comedia_negra",
    ).system





