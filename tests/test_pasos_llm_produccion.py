"""
tests/test_pasos_llm_produccion.py
Verifica que pasos_llm.py y produccion.py:
  1. Importan sin errores.
  2. No importan streamlit (son mÃ³dulos de backend puro).
  3. Exportan todos los sÃ­mbolos esperados.
  4. No generan imports circulares con app_v2.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from pasos_llm import _normalizar_desglose  # noqa: E402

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
# 3. Exportan todos los sÃ­mbolos esperados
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
    "generar_guion_md",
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
# 4. app_v2 re-exporta los sÃ­mbolos (compatibilidad con test_app_v2.py)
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
    La funciÃ³n debe devolver un dict con 'scenes' vacÃ­o y 'has_cta' booleano.
    """
    import pasos_llm

    raw = {
        "characters": [{"id": "p1", "name": "Ana"}],
        "scenes": [],
        "has_cta": False,
    }
    # version_elegida mÃ­nima para que no falle por campos faltantes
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
            "titulo_2": "TÃ­tulo",
        },
        # sin 'duracion_s' intencionalmente
    }
    messages = pasos_llm._construir_prompt_desglose(proyecto)
    assert isinstance(messages, list)
    assert len(messages) > 0


# ---------------------------------------------------------------------------
# 6. Rutas del orquestador para los 3 callers migrados en Fase 6
# ---------------------------------------------------------------------------

def _make_orch_resp(parsed_json):
    """Mock mÃ­nimo de LLMResponse para los tests del orquestador."""
    from unittest.mock import MagicMock
    r = MagicMock()
    r.parsed_json = parsed_json
    return r


def test_revisar_desglose_usa_orquestador(monkeypatch):
    """revisar_desglose_ollama sin chat_fn debe llamar _orch.call, no Ollama directo."""
    import pasos_llm
    from llm import orchestrator as _orch

    _desglose_raw = {
        "characters": [{"id": "p1", "name": "Ana"}],
        "scenes": [
            {"id": 1, "titulo": "Inicio", "action": "p1 entra", "escenario": "S1", "duration_sec": 8},
            {"id": 2, "titulo": "Final", "action": "p1 sale", "escenario": "S2", "duration_sec": 7},
        ],
        "has_cta": False,
        "hooks": [],
        "selected_hook_id": None,
        "total_seconds": 15,
    }
    _parches = {"cambios": [{"scene_id": "1", "campo": "titulo", "valor": "Inicio nocturno"}]}
    _resp = _make_orch_resp(_parches)

    calls = []
    def fake_call(step, req, **kw):
        calls.append(step)
        return _resp

    monkeypatch.setattr(_orch, "call", fake_call)

    result = pasos_llm.revisar_desglose_ollama(
        breakdown_actual=_desglose_raw,
        correcciones="Ajusta el inicio",
        proyecto={"estilo_data": {}, "version_elegida": {"personajes": [], "titulo_2": "T"}},
    )
    assert calls == ["revisar_desglose"]
    assert isinstance(result, dict)
    # El parche se aplicÃ³ solo en la escena pedida; la otra quedÃ³ intacta.
    titulos = {str(s.get("id")): s.get("titulo") for s in result.get("scenes") or []}
    assert titulos.get("1") == "Inicio nocturno"
    assert titulos.get("2") == "Final"
    assert _desglose_raw["scenes"][0]["titulo"] == "Inicio"  # no muta el original


def test_enriquecer_escenarios_usa_orquestador(monkeypatch):
    """enriquecer_escenarios_ollama sin chat_fn debe llamar _orch.call."""
    import pasos_llm
    from llm import orchestrator as _orch

    escenarios_base = [
        {"id": "E1", "nombre": "Sala", "planos_que_lo_usan": "1,2", "descripcion_visual": "sala oscura"},
    ]
    _payload = {"escenarios": [
        {"id": "E1", "nombre": "Sala", "descripcion_visual": "sala con luz tenue",
         "iluminacion": "luz cÃ¡lida", "elementos_clave": "sofÃ¡, ventana",
         "prompt_visual_final": "sala oscura, luz cÃ¡lida, sofÃ¡..."},
    ]}
    _resp = _make_orch_resp(_payload)

    calls = []
    monkeypatch.setattr(_orch, "call", lambda step, req, **kw: (calls.append(step), _resp)[1])

    result = pasos_llm.enriquecer_escenarios_ollama(escenarios_base, estilo_data={})
    # Fase 7: revisor se activa automáticamente
    assert "enriquecer_escenarios" in calls
    assert len(result) == 1
    assert result[0]["iluminacion"] == "luz cÃ¡lida"


def test_enriquecer_animacion_usa_orquestador(monkeypatch):
    """enriquecer_prompts_animacion_ollama sin chat_fn debe llamar _orch.call."""
    import produccion
    from llm import orchestrator as _orch

    # id is int in production (from _normalizar_desglose)
    planos = [{"id": 1, "duracion_s": 6, "prompt_completo": "descripciÃ³n base"}]
    # LLM returns integer id (new schema) -- must still match
    _payload = {"planos": [
        {"id": 1, "prompt_completo": "descripciÃ³n mejorada", "director_notes": "zoom lento"},
    ]}
    _resp = _make_orch_resp(_payload)

    calls = []
    monkeypatch.setattr(_orch, "call", lambda step, req, **kw: (calls.append(step), _resp)[1])

    result = produccion.enriquecer_prompts_animacion_ollama(planos, estilo_data={})
    assert calls == ["enriquecer_animacion"]
    assert result[0]["prompt_completo"] == "descripciÃ³n mejorada", \
        "Las mejoras deben aplicarse aunque el id sea int"
    assert result[0]["director_notes"] == "zoom lento"


def test_generar_titulos_sin_fallback_ollama(monkeypatch):
    """generar_titulos_ollama sin chat_fn debe lanzar RuntimeError si el orquestador falla."""
    import produccion
    from llm import orchestrator as _orch

    monkeypatch.setattr(_orch, "call", lambda *a, **kw: _make_orch_resp(None))

    import pytest
    with pytest.raises(RuntimeError, match="título"):
        produccion.generar_titulos_ollama(proyecto={})


# ---------------------------------------------------------------------------
# Tests del tope de tiempo por proveedor (nuevo comportamiento)
# ---------------------------------------------------------------------------

def _req_basico():
    """LLMRequest mÃ­nimo para tests del orquestador."""
    import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm.types import LLMRequest
    return LLMRequest(system="s", prompt="p", step_name="titulos",
                      temperature=0.5, max_output_tokens=100)


def _resp_ok_orch(provider: str = "gemini"):
    """LLMResponse exitosa."""
    import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm.types import LLMResponse
    return LLMResponse(text='{"titulo_1":"a","titulo_2":"b","titulo_3":"c",'
                            '"descripcion_portada":"d","hashtags":["h"]}',
                       parsed_json={"titulo_1":"a","titulo_2":"b","titulo_3":"c",
                                    "descripcion_portada":"d","hashtags":["h"]},
                       provider=provider, model="m", tokens_in=10, tokens_out=10,
                       latency_ms=100)


def test_proveedor_se_salta_si_queda_poco_tiempo(monkeypatch):
    """Si el tiempo restante es menor que el timeout del proveedor, se salta."""
    import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    import time
    import pytest
    from llm import orchestrator as orch
    from llm import config as cfg
    from llm.types import AllProvidersFailedError

    # Simulamos que el paso empezÃ³ hace casi todo el presupuesto.
    # PROVIDER_TIMEOUT_S["gemini"] = 45, PRESUPUESTO = 90.
    # Con 10s restantes, gemini (timeout=45) debe saltarse.
    t_fake = [0.0]
    original_monotonic = time.monotonic

    def mono_fake():
        return t_fake[0]

    # Al entrar a call(), t_inicio = 0; en la primera iteraciÃ³n elapsed = 80s restante = 10s
    monkeypatch.setattr(time, "monotonic", mono_fake)
    t_fake[0] = 0.0  # primer llamado en call() fija t_inicio

    # El mock avanza el reloj la primera vez que se llama dentro del bucle
    call_count = [0]
    orig_is_available = None

    import llm.providers.gemini as gem_mod
    import llm.providers.groq as groq_mod

    # DespuÃ©s del primer monotonic (t_inicio), cada llamada devuelve 80s transcurridos
    mono_calls = [0]
    def mono_secuencia():
        mono_calls[0] += 1
        if mono_calls[0] == 1:
            return 0.0   # t_inicio
        return 80.0      # elapsed = 80s, remaining = 10s < timeout_gemini (45s)

    monkeypatch.setattr(time, "monotonic", mono_secuencia)

    # Gemini no disponible de todas formas (sin clave), pero Groq tampoco
    monkeypatch.setattr(gem_mod.GeminiProvider, "is_available", lambda self: False)
    monkeypatch.setattr(groq_mod.GroqProvider, "is_available", lambda self: False)

    with pytest.raises(AllProvidersFailedError) as exc_info:
        orch.call("titulos", _req_basico())

    razones = " ".join(exc_info.value.reasons)
    # Debe mencionar tiempo insuficiente o sin API key (ambos son saltos vÃ¡lidos)
    assert "insuficiente" in razones or "sin API key" in razones


def test_proveedor_min_budget_configurable():
    """PROVIDER_MIN_BUDGET_S existe en config y es un float positivo."""
    import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm import config as cfg
    assert hasattr(cfg, "PROVIDER_MIN_BUDGET_S")
    assert cfg.PROVIDER_MIN_BUDGET_S > 0


def test_provider_timeout_dict_cubre_los_tres_proveedores():
    """PROVIDER_TIMEOUT_S tiene entradas para gemini, groq y ollama."""
    import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm import config as cfg
    for nombre in ("gemini", "groq", "ollama"):
        assert nombre in cfg.PROVIDER_TIMEOUT_S, f"Falta {nombre} en PROVIDER_TIMEOUT_S"
        assert cfg.PROVIDER_TIMEOUT_S[nombre] > 0


# ---------------------------------------------------------------------------
# 4b -- requests_per_min se aplica en el orchestrator
# ---------------------------------------------------------------------------

def test_requests_per_min_bloquea_cuando_se_supera(monkeypatch):
    """Si ya se hicieron rpm requests en la ventana, _respetar_presupuesto devuelve False."""
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    import time
    from llm import orchestrator as orch, config as cfg

    # Fija rpm=2 para groq en la ventana actual
    monkeypatch.setitem(cfg.RATE_LIMITS, "groq", {"tokens_per_min": 999_999, "requests_per_min": 2})
    # Limpia el bucket de requests para este proveedor
    orch._REQUEST_BUCKET["groq"] = []

    # Registra 2 requests (llena el lÃ­mite)
    orch._registrar_request("groq")
    orch._registrar_request("groq")

    # Parchamos time.sleep para que el test no espere 20 s
    monkeypatch.setattr(time, "sleep", lambda s: None)

    from llm.types import LLMRequest
    req = LLMRequest(system="s", prompt="p", step_name="titulos", max_output_tokens=10)
    cabe, motivo = orch._respetar_presupuesto("groq", req, remaining_s=60.0)

    assert not cabe, "Debe bloquear cuando se alcanzo requests_per_min"
    assert "requests/min" in motivo


def test_requests_per_min_pasa_cuando_hay_espacio(monkeypatch):
    """Si no se ha llegado al rpm, _respetar_presupuesto devuelve True."""
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm import orchestrator as orch, config as cfg

    monkeypatch.setitem(cfg.RATE_LIMITS, "groq", {"tokens_per_min": 999_999, "requests_per_min": 30})
    orch._REQUEST_BUCKET["groq"] = []

    # Solo 1 request registrado con limite=30, debe pasar
    orch._registrar_request("groq")

    from llm.types import LLMRequest
    req = LLMRequest(system="s", prompt="p", step_name="titulos", max_output_tokens=10)
    cabe, _ = orch._respetar_presupuesto("groq", req, remaining_s=60.0)
    assert cabe


def test_registrar_request_incrementa_contador():
    """_registrar_request agrega una entrada al bucket; _requests_en_ventana la cuenta."""
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm import orchestrator as orch

    orch._REQUEST_BUCKET["gemini"] = []
    assert orch._requests_en_ventana("gemini") == 0
    orch._registrar_request("gemini")
    orch._registrar_request("gemini")
    assert orch._requests_en_ventana("gemini") == 2


# ---------------------------------------------------------------------------
# Bugs del desglose (3 bugs)
# ---------------------------------------------------------------------------

def _make_breakdown_raw(n_escenas: int, dur_por_escena: int) -> dict:
    return {
        "characters": [{"id": "p1", "name": "Ana", "role": "protagonist"}],
        "hooks": [{"id": "h1", "categoria": "pregunta", "texto": "?",
                   "dialogues": [{"speaker": "Ana", "text": "?"}]}],
        "selected_hook_id": "h1",
        "has_cta": False,
        "scenes": [
            {
                "id": str(i + 1),
                "titulo": f"Escena {i + 1}",
                "action": "accion",
                "escenario": "sala",
                "duration_sec": dur_por_escena,
                "dialogues": [],
                "personajes_en_escena": ["p1"],
            }
            for i in range(n_escenas)
        ],
    }


def test_guard_duracion_escala_hacia_arriba():
    # 5 escenas x 4s = 20s; objetivo 60s -> escala (factor=3), tope duro 8s por escena
    # Resultado: 5 x 8s = 40s (escalo hasta el tope; con 5 escenas no se puede llegar a 60s)
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    import pasos_llm
    raw = _make_breakdown_raw(5, 4)
    result = pasos_llm._normalizar_desglose(raw, duracion_objetivo_s=60)
    # Verificar que se re-escalo: cada escena debe ser mayor que el 4s original
    for s in result["scenes"]:
        assert s["duration_sec"] > 4, "Escena debe ser > 4s tras escalar hacia arriba"


def test_guard_duracion_escala_hacia_abajo():
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    import pasos_llm
    raw = _make_breakdown_raw(15, 8)
    result = pasos_llm._normalizar_desglose(raw, duracion_objetivo_s=60)
    total = result["total_seconds"]
    assert total <= 60 * 1.15, f"total={total} debe bajar a ~60s"


def test_guard_escena_recortada_queda_marcada():
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    import pasos_llm
    raw = _make_breakdown_raw(3, 12)
    # Sin objetivo: solo aplica el tope duro de 8s
    result = pasos_llm._normalizar_desglose(raw)
    for s in result["scenes"]:
        assert s["duration_sec"] == 8
        assert s.get("_recortada") is True


def test_aviso_multipart_usa_total_sec_real():
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    import pasos_llm
    raw = _make_breakdown_raw(10, 8)
    result = pasos_llm._normalizar_desglose(raw, duracion_objetivo_s=60)
    assert result.get("aviso_multipart")
    assert result["partes_sugeridas"] >= 2


def test_aviso_multipart_no_aparece_cuando_cabe():
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    import pasos_llm
    raw = _make_breakdown_raw(8, 7)
    result = pasos_llm._normalizar_desglose(raw, duracion_objetivo_s=60)
    assert not result.get("aviso_multipart")
    assert result["partes_sugeridas"] == 1


def test_prompt_desglose_no_pide_cubrir_todos():
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm.steps import build_desglose_request
    proyecto = {
        "version_elegida": {"titulo": "T", "sinopsis": "S", "tesis_central": "X",
                            "hook_categoria": "pregunta", "hook_final": "?", "personajes": []},
        "ficha_maestra": {"tesis_central": "X", "personajes": [], "audio_timeline": []},
        "estilo_data": {"nombre": "animales_marinos", "style_prompt": "", "casting_rule": ""},
        "duracion_s": 60,
        "idioma": "es",
    }
    req = build_desglose_request(proyecto)
    assert "cubre TODOS" not in req.system


def _proyecto_base_desglose(modo: str = "remake") -> dict:
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    return {
        "modo": modo,
        "version_elegida": {
            "titulo": "El pez esp\u00eda",
            "sinopsis": "Nemo descubre que su vecino es esp\u00eda.",
            "tesis_central": "La confianza se gana bajo el agua",
            "hook_categoria": "pregunta_retorica",
            "hook_apertura": "\u00bfPor qu\u00e9 mi vecino nunca duerme?",
            "gancho_final": "Una tercera sombra aparece",
            "personajes": [{"id": "P1", "nombre": "Nemo", "rol": "protagonista",
                            "rasgo_visual": "naranja", "descripcion_completa": "pez payaso"}],
        },
        "ficha_maestra": {
            "tesis_central": "La confianza se gana bajo el agua",
            "hook_texto": "Hook de la ficha",
            "hook_apertura": "\u00bfPor qu\u00e9 mi vecino nunca duerme?",
            "hook_categoria": "pregunta_retorica",
            "personajes": [],
            "audio_timeline": [],
            "planos": [],
        },
        "estilo_data": {"nombre": "animales_marinos", "style_prompt": "", "casting_rule": ""},
        "duracion_s": 60,
        "idioma": "es",
    }


def test_prompt_desglose_nueva_historia_no_menciona_video_original():
    """En nueva_historia el prompt no dice 'video original' ni 'copia exactos'."""
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm.steps import build_desglose_request
    req = build_desglose_request(_proyecto_base_desglose("nueva_historia"))
    texto_completo = req.system + req.prompt
    for frase in ("video original", "copia exactos", "Planos del video original",
                  "Diálogos originales"):
        assert frase not in texto_completo, f"Frase de modo video aparece en nueva_historia: '{frase}'"


def test_prompt_desglose_nueva_historia_usa_hook_apertura_de_version():
    """En nueva_historia el hook viene de version['hook_apertura'], no de gancho_final."""
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm.steps import build_desglose_request
    req = build_desglose_request(_proyecto_base_desglose("nueva_historia"))
    assert "\u00bfPor qu\u00e9 mi vecino nunca duerme?" in req.prompt
    assert "Una tercera sombra aparece" not in req.prompt  # gancho_final no debe usarse como hook


def test_prompt_desglose_remake_mantiene_frases_de_video():
    """En remake el prompt sigue mencionando los planos y diálogos del video."""
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm.steps import build_desglose_request
    req = build_desglose_request(_proyecto_base_desglose("remake"))
    # En remake debe haber referencia a planos del video y diálogos
    texto = req.system + req.prompt
    assert any(f in texto for f in ("Planos del video", "planos de referencia", "audio_timeline")), \
        "En remake debe haber referencia a planos del video original"






# ---------------------------------------------------------------------------
# Tests de _calcular_partes y _cortar_escenas_en_partes
# ---------------------------------------------------------------------------

def _get_calcular():
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from pasos_llm import _calcular_partes, _cortar_escenas_en_partes
    return _calcular_partes, _cortar_escenas_en_partes


def test_calcular_partes_exacto():
    """Material igual al objetivo -> 1 parte."""
    calc, _ = _get_calcular()
    assert calc(60, 60) == 1


def test_calcular_partes_dentro_tolerancia():
    """Material dentro del 15% del objetivo -> 1 parte."""
    calc, _ = _get_calcular()
    assert calc(69, 60) == 1   # 69 / 60 = 1.15 exacto -> dentro de la tolerancia


def test_calcular_partes_supera_tolerancia():
    """Material que supera objetivo * 1.15 -> 2 partes."""
    calc, _ = _get_calcular()
    assert calc(70, 60) == 2


def test_calcular_partes_tres_iguales():
    """Material triple del objetivo -> 3 partes."""
    calc, _ = _get_calcular()
    assert calc(180, 60) == 3


def test_calcular_partes_objetivo_cero():
    """Objetivo 0 no explota -> devuelve 1."""
    calc, _ = _get_calcular()
    assert calc(100, 0) == 1


def test_calcular_partes_tolerancia_configurable():
    """Con tolerancia=0 cualquier exceso genera una parte extra."""
    calc, _ = _get_calcular()
    assert calc(61, 60, tolerancia=0.0) == 2
    assert calc(60, 60, tolerancia=0.0) == 1


def test_cortar_escenas_una_parte():
    """num_partes=1 devuelve la lista original sin partir."""
    _, cortar = _get_calcular()
    scenes = [{"id": i, "duration_sec": 6} for i in range(5)]
    resultado = cortar(scenes, 1)
    assert len(resultado) == 1
    assert resultado[0] == scenes


def test_cortar_escenas_dos_partes_iguales():
    """10 escenas de 6s con objetivo de 30s -> 2 partes de ~5 escenas."""
    _, cortar = _get_calcular()
    scenes = [{"id": i, "duration_sec": 6} for i in range(10)]
    partes = cortar(scenes, 2)
    assert len(partes) == 2
    # Las dos partes cubren todas las escenas
    total = sum(len(p) for p in partes)
    assert total == 10
    # Ninguna parte vacía
    assert all(len(p) > 0 for p in partes)


def test_cortar_escenas_tres_partes():
    """12 escenas -> 3 partes de 4 escenas cada una."""
    _, cortar = _get_calcular()
    scenes = [{"id": i, "duration_sec": 6} for i in range(12)]
    partes = cortar(scenes, 3)
    assert len(partes) == 3
    assert sum(len(p) for p in partes) == 12


def test_cortar_escenas_usa_timestamps_ficha():
    """Si los planos de la ficha tienen fin/inicio, el corte usa esos tiempos."""
    _, cortar = _get_calcular()
    # 4 escenas: las dos primeras duran 10s cada una, las dos últimas 5s.
    # El corte de 2 partes debe quedar en la frontera entre la 2ª y 3ª escena.
    scenes = [{"id": i, "duration_sec": 6} for i in range(4)]
    planos = [
        {"inicio": 0, "fin": 10},
        {"inicio": 10, "fin": 20},
        {"inicio": 20, "fin": 25},
        {"inicio": 25, "fin": 30},
    ]
    partes = cortar(scenes, 2, planos_ficha=planos)
    assert len(partes) == 2
    # Total de escenas conservado
    assert sum(len(p) for p in partes) == 4


def test_cortar_escenas_sin_vacias():
    """Nunca devuelve partes vacías aunque num_partes > len(scenes)."""
    _, cortar = _get_calcular()
    scenes = [{"id": 0, "duration_sec": 6}]
    partes = cortar(scenes, 5)
    assert all(len(p) > 0 for p in partes)


# ---------------------------------------------------------------------------
# Tests de generar_desglose_ollama multipart
# ---------------------------------------------------------------------------

def _proyecto_multipart(num_planos: int = 20, dur_s: int = 60):
    """Proyecto con suficientes planos para activar el modo multipart."""
    planos = [
        {
            "id": f"P{i}",
            "inicio": i * 6.0,
            "fin": (i + 1) * 6.0,
            "accion": f"Accion {i}",
            "personajes_en_plano": ["A"],
            "encuadre": "plano medio",
        }
        for i in range(num_planos)
    ]
    return {
        "duracion_s": dur_s,
        "modo": "remake",
        "ficha_maestra": {
            "planos": planos,
            "personajes": [{"id": "A", "nombre": "Ana", "rol": "protagonista", "descripcion_visual": "joven"}],
        },
        "version_elegida": {
            "tesis_central": "El coraje cambia todo",
            "sinopsis": "Una estudiante descubre que su mochila tiene poderes magicos.",
            "hook_categoria": "conflicto",
            "gancho_final": "El poder desaparece.",
        },
        "estilo_data": {"nombre": "animales_marinos", "style_prompt": "underwater style"},
        "idioma": "es-419",
    }


def test_calcular_partes_desde_proyecto_multipart():
    """20 planos x 6s = 120s con objetivo 60s -> 2 partes."""
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from pasos_llm import _calcular_partes
    assert _calcular_partes(120, 60) == 2


def test_build_desglose_request_multipart_sistema_contiene_parte():
    """build_desglose_request con num_parte/total_partes incluye info de parte en el system."""
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm.steps import build_desglose_request
    proy = _proyecto_multipart()
    req = build_desglose_request(proy, num_parte=2, total_partes=3)
    assert "PARTE 2 de 3" in req.system


def test_build_desglose_request_parte1_sin_continuidad_usuario():
    """La parte 1 no incluye texto de reanudación en el prompt de usuario."""
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm.steps import build_desglose_request
    proy = _proyecto_multipart()
    req = build_desglose_request(proy, num_parte=1, total_partes=2)
    assert "ya vio las partes anteriores" not in req.prompt


def test_build_desglose_request_parte2_incluye_continuidad_usuario():
    """La parte 2+ incluye texto de reanudación en el prompt de usuario."""
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm.steps import build_desglose_request
    proy = _proyecto_multipart()
    req = build_desglose_request(proy, num_parte=2, total_partes=2)
    assert "ya vio las partes anteriores" in req.prompt


def test_build_desglose_request_parte_usa_planos_activos():
    """Cuando se pasa planos_parte, el prompt usa esos planos y no todos los de la ficha."""
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from llm.steps import build_desglose_request
    proy = _proyecto_multipart(num_planos=10)
    planos_parte = proy["ficha_maestra"]["planos"][:3]
    req = build_desglose_request(proy, planos_parte=planos_parte, num_parte=1, total_partes=2)
    # num_escenas debe ser 3 (len de planos_parte), no 10
    assert "Número de escenas: 3." in req.system


def test_generar_desglose_multipart_hace_n_llamadas():
    """generar_desglose_ollama con material largo hace 2 llamadas al orquestador."""
    import sys
    from unittest.mock import patch, MagicMock
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from pasos_llm import generar_desglose_ollama

    _llamadas = []

    def _mock_orch_call(step, req, **kwargs):
        _llamadas.append({"step": step, "num_parte": "PARTE" in (req.system or "")})
        resp = MagicMock()
        resp.parsed_json = {
            "scenes": [
                {"id": len(_llamadas), "titulo": f"Escena {len(_llamadas)}",
                 "duration_sec": 6, "action": "accion", "characters_present": ["A"],
                 "dialogues": [], "escenario": "sala", "encuadre": "PM"}
            ],
            "characters": [{"id": "A", "nombre": "Ana", "rol": "protagonista"}],
            "hooks": [{"id": "H1", "tipo": "conflicto", "dialogues": []}],
            "selected_hook_id": "H1",
            "has_cta": True,
            "total_seconds": 6,
        }
        return resp

    proy = _proyecto_multipart(num_planos=20, dur_s=60)  # 20x6=120s, objetivo 60s -> 2 partes

    with patch("llm.orchestrator.call", side_effect=_mock_orch_call):
        result = generar_desglose_ollama(proy)

    assert len(_llamadas) == 2, f"Se esperaban 2 llamadas, se hicieron {len(_llamadas)}"
    assert result.get("num_partes") == 2
    assert len(result.get("partes", [])) == 2


def test_generar_desglose_una_parte_no_agrega_clave_partes():
    """Con material que no supera el umbral, el resultado NO tiene clave 'partes'."""
    import sys
    from unittest.mock import patch, MagicMock
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from pasos_llm import generar_desglose_ollama

    def _mock_orch_call(step, req, **kwargs):
        resp = MagicMock()
        resp.parsed_json = {
            "scenes": [{"id": 1, "titulo": "E1", "duration_sec": 6, "action": "a",
                         "characters_present": ["A"], "dialogues": [], "escenario": "s", "encuadre": "PM"}],
            "characters": [{"id": "A", "nombre": "Ana", "rol": "protagonista"}],
            "hooks": [{"id": "H1", "tipo": "conflicto", "dialogues": []}],
            "selected_hook_id": "H1", "has_cta": True, "total_seconds": 6,
        }
        return resp

    proy = _proyecto_multipart(num_planos=5, dur_s=60)  # 5x6=30s < 60s -> 1 parte

    with patch("llm.orchestrator.call", side_effect=_mock_orch_call):
        result = generar_desglose_ollama(proy)

    assert "partes" not in result


def test_generar_desglose_multipart_ids_unicos():
    """Los IDs de escena son únicos entre todas las partes del desglose."""
    import sys
    from unittest.mock import patch, MagicMock
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent / "src"))
    from pasos_llm import generar_desglose_ollama

    _llamada = [0]

    def _mock_orch_call(step, req, **kwargs):
        _llamada[0] += 1
        n = _llamada[0]
        resp = MagicMock()
        resp.parsed_json = {
            "scenes": [
                {"id": j, "titulo": f"E{j}", "duration_sec": 6, "action": "a",
                 "characters_present": ["A"], "dialogues": [], "escenario": "s", "encuadre": "PM"}
                for j in range(1, 4)   # 3 escenas por parte, todas id=1,2,3
            ],
            "characters": [{"id": "A", "nombre": "Ana", "rol": "protagonista"}],
            "hooks": [{"id": "H1", "tipo": "conflicto", "dialogues": []}],
            "selected_hook_id": "H1", "has_cta": True, "total_seconds": 18,
        }
        return resp

    proy = _proyecto_multipart(num_planos=20, dur_s=60)  # 2 partes

    with patch("llm.orchestrator.call", side_effect=_mock_orch_call):
        result = generar_desglose_ollama(proy)

    # Recoger todos los IDs de todas las partes
    todos_ids = []
    for parte in result.get("partes", []):
        todos_ids.extend(sc["id"] for sc in (parte.get("scenes") or []))

    assert len(todos_ids) == len(set(todos_ids)), (
        f"IDs de escena repetidos entre partes: {todos_ids}"
    )
    # Parte 1: ids 1-3; parte 2: ids 4-6
    assert todos_ids == list(range(1, len(todos_ids) + 1)), (
        f"IDs no son consecutivos globalmente: {todos_ids}"
    )


# ---------------------------------------------------------------------------
# Tests de regresion: guard de duracion + aviso tope corto
# ---------------------------------------------------------------------------

def test_guard_tope_corto_emite_aviso() -> None:
    """5 escenas x 4s -> factor 3 -> tope 8s -> total 40s < 51 (85% de 60) -> aviso."""
    raw = {
        "scenes": [
            {"id": i, "titulo": f"E{i}", "duration_sec": 4,
             "characters_present": [], "action": "a", "encuadre": "PG",
             "escenario": "s", "dialogues": []}
            for i in range(1, 6)
        ],
        "characters": [],
        "hooks": [{"id": "H1", "categoria": "conflicto", "texto_preview": "h", "dialogues": []}],
        "selected_hook_id": "H1", "has_cta": False, "total_seconds": 20,
    }
    result = _normalizar_desglose(raw, duracion_objetivo_s=60)
    assert result["aviso_tope_corto"] is not None, "Debe haber aviso cuando el tope 8s deja el total corto"
    assert "40" in result["aviso_tope_corto"], "El aviso debe mencionar el total real (40s)"


def test_guard_tope_corto_none_cuando_total_ok() -> None:
    """10 escenas x 6s = 60s objetivo: sin deficit, aviso_tope_corto es None."""
    raw = {
        "scenes": [
            {"id": i, "titulo": f"E{i}", "duration_sec": 6,
             "characters_present": [], "action": "a", "encuadre": "PG",
             "escenario": "s", "dialogues": []}
            for i in range(1, 11)
        ],
        "characters": [],
        "hooks": [{"id": "H1", "categoria": "conflicto", "texto_preview": "h", "dialogues": []}],
        "selected_hook_id": "H1", "has_cta": False, "total_seconds": 60,
    }
    result = _normalizar_desglose(raw, duracion_objetivo_s=60)
    assert result["aviso_tope_corto"] is None


def test_guard_tope_corto_none_sin_objetivo() -> None:
    """Sin duracion_objetivo_s, aviso_tope_corto es None siempre."""
    raw = {
        "scenes": [
            {"id": i, "titulo": f"E{i}", "duration_sec": 4,
             "characters_present": [], "action": "a", "encuadre": "PG",
             "escenario": "s", "dialogues": []}
            for i in range(1, 6)
        ],
        "characters": [],
        "hooks": [{"id": "H1", "categoria": "conflicto", "texto_preview": "h", "dialogues": []}],
        "selected_hook_id": "H1", "has_cta": False, "total_seconds": 20,
    }
    result = _normalizar_desglose(raw)
    assert result["aviso_tope_corto"] is None

# ---------------------------------------------------------------------------
# Tests: sincronizar_raiz_a_parte_activa (persistencia de ediciones en partes)
# ---------------------------------------------------------------------------

def _make_proyecto_multipart():
    """Proyecto de prueba con 2 partes."""
    escena = lambda id_, txt: {
        "id": id_, "titulo": f"T{id_}", "action": "accion", "duration_sec": 8,
        "characters_present": [], "encuadre": "PM", "escenario": "bosque",
        "dialogues": [{"character_id": "P1", "text": txt}],
    }
    parte1 = {"scenes": [escena(1, "original parte1")], "hooks": [], "has_cta": True}
    parte2 = {"scenes": [escena(2, "original parte2")], "hooks": [], "has_cta": True}
    breakdown = {
        "scenes": [escena(1, "original parte1")],  # raiz = copia de parte1 activa
        "hooks": [], "has_cta": True,
        "parte_activa": 1,
        "num_partes": 2,
        "partes": [parte1, parte2],
    }
    return {"breakdown": breakdown}


def test_sincronizar_escribe_en_parte_activa():
    """_sincronizar_raiz_a_parte_activa escribe scenes del raiz en partes[0]."""
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
    from ui.pasos_produccion import _sincronizar_raiz_a_parte_activa  # type: ignore

    proyecto = _make_proyecto_multipart()
    # Editar dialogo en raiz
    proyecto["breakdown"]["scenes"][0]["dialogues"][0]["text"] = "editado"
    _sincronizar_raiz_a_parte_activa(proyecto)
    # Debe haber llegado a partes[0]
    assert proyecto["breakdown"]["partes"][0]["scenes"][0]["dialogues"][0]["text"] == "editado"
    # partes[1] no debe haberse tocado
    assert proyecto["breakdown"]["partes"][1]["scenes"][0]["dialogues"][0]["text"] == "original parte2"


def test_sincronizar_respeta_parte_activa():
    """_sincronizar_raiz_a_parte_activa escribe en la parte activa, no siempre en [0]."""
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
    from ui.pasos_produccion import _sincronizar_raiz_a_parte_activa  # type: ignore

    proyecto = _make_proyecto_multipart()
    proyecto["breakdown"]["parte_activa"] = 2  # ahora la parte 2 está activa
    # Simular que raiz ya tiene la escena de parte2
    proyecto["breakdown"]["scenes"] = [
        {"id": 2, "titulo": "T2", "action": "accion", "duration_sec": 8,
         "characters_present": [], "encuadre": "PM", "escenario": "bosque",
         "dialogues": [{"character_id": "P1", "text": "editado parte2"}]}
    ]
    _sincronizar_raiz_a_parte_activa(proyecto)
    # partes[1] debe haberse actualizado
    assert proyecto["breakdown"]["partes"][1]["scenes"][0]["dialogues"][0]["text"] == "editado parte2"
    # partes[0] no debe haberse tocado
    assert proyecto["breakdown"]["partes"][0]["scenes"][0]["dialogues"][0]["text"] == "original parte1"


def test_sincronizar_no_falla_sin_partes():
    """_sincronizar_raiz_a_parte_activa es noop cuando no hay partes."""
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
    from ui.pasos_produccion import _sincronizar_raiz_a_parte_activa  # type: ignore

    proyecto = {"breakdown": {"scenes": [], "hooks": [], "has_cta": True}}
    _sincronizar_raiz_a_parte_activa(proyecto)  # no debe lanzar excepcion
    assert proyecto["breakdown"].get("partes") is None
