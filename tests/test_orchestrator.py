"""
test_orchestrator.py -- Tests del orquestador y el cliente Ollama.
Usa un servidor Ollama falso (mock de ollama.chat y ollama.embeddings).
NO requiere Ollama corriendo.
"""

from __future__ import annotations

import json
import uuid
from unittest.mock import MagicMock, patch

import pytest

import ollama_client as oc
import prompt_orchestrator as po
from schemas import EsqueletoGuion, PersonajeEsqueleto, ResultadoTitulos
from supervisor import Supervisor, SupervisorError
import config as cfg


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _resp(content: str, done_reason: str = "stop") -> MagicMock:
    """Respuesta sintética de ollama.chat."""
    r = MagicMock()
    r.message.content = content
    r.done_reason = done_reason
    r.prompt_eval_count = 100
    r.eval_count = 50
    r.eval_duration = 5_000_000_000
    r.prompt_eval_duration = 1_000_000_000
    r.load_duration = 200_000_000
    # soporte dict-like
    r.__getitem__ = lambda s, k: {
        "message": {"content": content},
        "done_reason": done_reason,
        "prompt_eval_count": 100,
        "eval_count": 50,
    }[k]
    return r


def _make_sup(tmp_path):
    sup = Supervisor(run_id=uuid.uuid4().hex, plan="B1",
                     timeout_min=60, checkpoint_dir=tmp_path)
    sup._SKIP_JOB_OBJECT = True
    sup.start()
    return sup


def _esqueleto_json(run_id: str = "test", dur: int = 72) -> str:
    """JSON mínimo válido para EsqueletoGuion."""
    return json.dumps({
        "run_id": run_id,
        "duracion_objetivo_s": dur,
        "estilo": "DRAMA",
        "tesis_central": "Aprende a cocinar en 72 segundos con estos trucos.",
        "hook_categoria": "pregunta_retorica",
        "hook_texto": "¿Sabías que puedes cocinar en 72 segundos?",
        "cta_tipo": "follow",
        "cta_texto": "Sígueme para más recetas rápidas.",
        "personajes": [],
        "utensilios": [],
        "bloques": [
            {"posicion": 0, "tipo": "hook",  "duracion_s": 4},
            {"posicion": 1, "tipo": "escena", "duracion_s": 32},
            {"posicion": 2, "tipo": "re_hook","duracion_s": 6},
            {"posicion": 3, "tipo": "escena", "duracion_s": 26},
            {"posicion": 4, "tipo": "cta",   "duracion_s": 4},
        ],
    })


# ---------------------------------------------------------------------------
# ollama_client: llamar()
# ---------------------------------------------------------------------------

def test_llamar_ok(tmp_path):
    with patch("ollama_client.ollama.chat", return_value=_resp('{"ok": true}')):
        texto, metricas = oc.llamar([{"role": "user", "content": "hola"}], etiqueta="test")
    assert texto == '{"ok": true}'
    assert "prompt_eval_count" in metricas


def test_llamar_reintenta_en_error(tmp_path):
    """Si la primera llamada falla, reintenta y acierta en el segundo intento."""
    llamadas = []
    def lado(model, messages, **kw):
        llamadas.append(1)
        if len(llamadas) == 1:
            raise ConnectionError("caído")
        return _resp("ok")

    with patch("ollama_client.ollama.chat", side_effect=lado):
        texto, _ = oc.llamar([{"role": "user", "content": "x"}],
                              max_retries=3, etiqueta="retry")
    assert texto == "ok"
    assert len(llamadas) == 2


def test_llamar_agota_reintentos():
    with patch("ollama_client.ollama.chat", side_effect=ConnectionError("down")):
        with pytest.raises(SupervisorError) as exc:
            oc.llamar([{"role": "user", "content": "x"}], max_retries=2)
    assert exc.value.code == "ERR_MAX_RETRIES"


def test_llamar_timeout_lanza_err():
    import time
    def lento(**kw):
        time.sleep(999)
    with patch("ollama_client.ollama.chat", side_effect=lento):
        with patch.object(cfg, "OLLAMA_TIMEOUT_S", 0.05):
            with pytest.raises(SupervisorError) as exc:
                oc.llamar([{"role": "user", "content": "x"}], max_retries=1)
    assert exc.value.code == "ERR_TIMEOUT_CALL"


def test_llamar_truncado_compacta_y_reintenta():
    llamadas: list[list[dict]] = []
    def lado(model, messages, **kw):
        llamadas.append(messages)
        if len(llamadas) == 1:
            return _resp("", done_reason="length")
        return _resp('{"ok": true}')

    # Parchamos _fue_truncado para que la primera respuesta sea truncada
    with patch("ollama_client.ollama.chat", side_effect=lado):
        texto, metricas = oc.llamar(
            [{"role": "system", "content": "[RAG]\ncontexto\n[/RAG]"},
             {"role": "user", "content": "pregunta"}],
            max_retries=3,
        )
    assert len(llamadas) == 2
    # En el segundo intento, el mensaje [RAG] fue eliminado
    assert all("[RAG]" not in m.get("content", "") for m in llamadas[1])


def test_llamar_json_invalido_reintenta():
    """Si el JSON no pasa Pydantic, reintenta."""
    llamadas = []
    def lado(**kw):
        llamadas.append(1)
        if len(llamadas) < 3:
            return _resp("no es json")
        return _resp('{"titulo_1":"Cocina rapido","titulo_2":"El truco chef","titulo_3":"Aprende ya hoy",'
                     '"descripcion_portada":"Chef cocinando velozmente.","hashtags":["a","b","c"]}')

    with patch("ollama_client.ollama.chat", side_effect=lado):
        texto, _ = oc.llamar(
            [{"role": "user", "content": "x"}],
            pydantic_model=ResultadoTitulos,
            max_retries=4,
        )
    assert "titulo_1" in texto
    assert len(llamadas) == 3


# ---------------------------------------------------------------------------
# ollama_client: compactación
# ---------------------------------------------------------------------------

def test_compactar_nivel1_quita_rag():
    msgs = [
        {"role": "system", "content": "[RAG]\ncontexto largo\n[/RAG]"},
        {"role": "user", "content": "pregunta"},
    ]
    result = oc._compactar(msgs, 1)
    assert all("[RAG]" not in m.get("content", "") for m in result)
    assert any(m["role"] == "user" for m in result)


def test_compactar_nivel4_modo_minimo():
    msgs = [
        {"role": "system", "content": "sistema 1"},
        {"role": "system", "content": "sistema 2"},
        {"role": "user", "content": "user 1"},
        {"role": "user", "content": "user 2"},
    ]
    result = oc._compactar(msgs, 4)
    assert len(result) == 2
    assert result[0]["role"] == "system"
    assert result[1]["content"] == "user 2"


# ---------------------------------------------------------------------------
# prompt_orchestrator: anti-clonación
# ---------------------------------------------------------------------------

def test_jaccard_idéntico():
    # Con 5-gramas se necesita al menos 5 palabras para que haya solapamiento
    texto = "alfa beta gamma delta epsilon"
    assert po.jaccard(texto, texto) == pytest.approx(1.0)


def test_jaccard_sin_solapamiento():
    assert po.jaccard("alfa beta gamma delta epsilon",
                      "uno dos tres cuatro cinco") == pytest.approx(0.0)


def test_jaccard_umbral_no_llama_coseno(monkeypatch):
    """Si Jaccard < umbral, no se llama a embed() para el coseno."""
    monkeypatch.setattr(cfg, "JACCARD_THRESHOLD", 0.99)
    llamadas = []
    monkeypatch.setattr("prompt_orchestrator.embed", lambda t: llamadas.append(t) or [1.0, 0.0])
    po.verificar_anticlone("texto único", ["completamente diferente xyzw"])
    # Solo se llamó a embed() para el guion original (una vez), no para la comparación coseno
    assert len(llamadas) == 1


def test_anticlone_lanza_si_coseno_alto(monkeypatch):
    """Si Jaccard >= umbral Y coseno >= umbral coseno, lanza ERR_ANTICLONE."""
    monkeypatch.setattr(cfg, "JACCARD_THRESHOLD", 0.0)
    monkeypatch.setattr(cfg, "COSINE_THRESHOLD", 0.5)
    # Texto con suficientes palabras para generar 5-gramas (Jaccard > 0)
    base = "uno dos tres cuatro cinco seis siete ocho nueve diez"
    # embed devuelve siempre el mismo vector -> coseno = 1.0 > 0.5
    with patch("prompt_orchestrator.embed", return_value=[1.0, 0.0, 0.0]):
        with pytest.raises(SupervisorError) as exc:
            po.verificar_anticlone(base, [base])
    assert exc.value.code == "ERR_ANTICLONE"


def test_anticlone_ok_con_lista_vacia(monkeypatch):
    monkeypatch.setattr("prompt_orchestrator.embed", lambda t: [1.0, 0.0])
    result = po.verificar_anticlone("cualquier texto", [])
    assert result["max_jaccard"] == 0.0
    assert result["max_coseno"] == 0.0


# ---------------------------------------------------------------------------
# Orchestrator: etapas integradas (con mocks)
# ---------------------------------------------------------------------------

def test_etapa_l2_ok(tmp_path):
    sup = _make_sup(tmp_path)
    orch = po.Orchestrator(sup, run_id=sup.run_id)
    esq_json = _esqueleto_json(sup.run_id)

    with patch("ollama_client.ollama.chat", return_value=_resp(esq_json)):
        esqueleto = orch.etapa_l2(72, "DRAMA")

    assert isinstance(esqueleto, EsqueletoGuion)
    assert esqueleto.duracion_objetivo_s == 72


def test_etapa_l2_json_invalido_lanza(tmp_path):
    sup = _make_sup(tmp_path)
    orch = po.Orchestrator(sup, run_id=sup.run_id)

    with patch("ollama_client.ollama.chat", return_value=_resp("no es json")):
        with pytest.raises(SupervisorError) as exc:
            # Pasamos max_retries al cliente directamente via patch
            with patch.object(oc, "llamar", side_effect=SupervisorError("ERR_JSON_SCHEMA", "test")):
                orch.etapa_l2(72, "DRAMA")
    assert exc.value.code == "ERR_JSON_SCHEMA"


def test_etapa_l3a_ok(tmp_path):
    sup = _make_sup(tmp_path)
    orch = po.Orchestrator(sup, run_id=sup.run_id)
    esq = EsqueletoGuion.model_validate_json(_esqueleto_json(sup.run_id))

    l3a_json = json.dumps({
        "personajes": [
            {"id_personaje": "P1", "nombre_es": "Chef", "nombre_en": "Chef",
             "descripcion_es": "Chef profesional con delantal blanco.",
             "descripcion_en": "Professional chef with white apron.",
             "rasgos_vestuario_es": None, "rasgos_vestuario_en": None,
             "prompt_negativo_en": None}
        ],
        "utensilios": [
            {"id_utensilio": "U1", "nombre_en": "knife",
             "descripcion_en": "A sharp kitchen knife."}
        ],
    })
    with patch("ollama_client.ollama.chat", return_value=_resp(l3a_json)):
        personajes, utensilios = orch.etapa_l3a(esq)

    assert len(personajes) == 1
    assert personajes[0].id_personaje == "P1"
    assert len(utensilios) == 1


def test_etapa_l7a_ok(tmp_path):
    sup = _make_sup(tmp_path)
    orch = po.Orchestrator(sup, run_id=sup.run_id)

    titulos_json = json.dumps({
        "titulo_1": "Cocina en 72 segundos",
        "titulo_2": "El truco de los chefs",
        "titulo_3": "¿Puedes cocinar más rápido?",
        "descripcion_portada": "Chef cocinando velozmente.",
        "hashtags": ["cocina", "trucos", "tiktok"],
    })
    with patch("ollama_client.ollama.chat", return_value=_resp(titulos_json)):
        titulos = orch.etapa_l7a("guion completo...", "tesis central")

    assert isinstance(titulos, ResultadoTitulos)
    assert titulos.titulo_1 == "Cocina en 72 segundos"


def test_etapa_l2_guarda_checkpoint(tmp_path):
    import json as _json
    sup = _make_sup(tmp_path)
    orch = po.Orchestrator(sup, run_id=sup.run_id)
    esq_json = _esqueleto_json(sup.run_id)

    with patch("ollama_client.ollama.chat", return_value=_resp(esq_json)):
        orch.etapa_l2(72, "DRAMA")

    cp_path = tmp_path / f"{sup.run_id}.json"
    assert cp_path.exists()
    data = _json.loads(cp_path.read_text())
    assert "l2_esqueleto" in data["datos"]
    assert data["etapa"] == "L2"


def test_orchestrator_respeta_supervisor_timeout(tmp_path):
    """Si el supervisor ya excedió el tope, etapa_l2 lanza antes de llamar a Ollama."""
    sup = _make_sup(tmp_path)
    sup.timeout_s = 0  # tope en 0 s

    orch = po.Orchestrator(sup, run_id=sup.run_id)
    with pytest.raises(SupervisorError) as exc:
        orch.etapa_l2(72, "DRAMA")
    assert exc.value.code == "ERR_TIMEOUT_GLOBAL"
