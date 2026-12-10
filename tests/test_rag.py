"""
tests/test_rag.py -- Tests de viral_rag sin Ollama real (ollama.embeddings mockeado).

La tabla `guiones_virales` se crea en memoria a partir de las constantes de
viral_rag (TABLA, COL_*), de modo que si ajustas esas constantes al esquema real
los tests siguen siendo válidos.

conftest.py (raíz) ya agrega src/ al sys.path.
"""

import json
import math
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

import ollama

import config as cfg
import viral_rag as rag
from supervisor import SupervisorError

QUERY = "consulta"
VEC_QUERY = [1.0, 0.0, 0.0]


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    c.execute(
        f"CREATE TABLE {rag.TABLA} ("
        f"{rag.COL_ID} INTEGER PRIMARY KEY AUTOINCREMENT, "
        f"{rag.COL_RUN} TEXT, {rag.COL_ESTILO} TEXT, {rag.COL_TEXTO} TEXT, "
        f"{rag.COL_FECHA} TEXT, {rag.COL_EMB} TEXT)"
    )
    c.commit()
    yield c
    c.close()


def _insertar(conn, run_id="r1", estilo="DRAMA", texto="guion", vec=None, fecha=None) -> int:
    emb = None if vec is None else json.dumps(vec)
    cur = conn.execute(
        f"INSERT INTO {rag.TABLA} "
        f"({rag.COL_RUN}, {rag.COL_ESTILO}, {rag.COL_TEXTO}, {rag.COL_FECHA}, {rag.COL_EMB}) "
        f"VALUES (?, ?, ?, ?, ?)",
        (run_id, estilo, texto, fecha, emb),
    )
    conn.commit()
    return cur.lastrowid


def _fake_embeddings(monkeypatch, vectores: dict[str, list[float]] | None = None) -> list[str]:
    """Reemplaza ollama.embeddings. Devuelve la lista (viva) de prompts recibidos."""
    llamadas: list[str] = []

    def falso(model=None, prompt=None, **kwargs):
        llamadas.append(prompt)
        if vectores is not None and prompt in vectores:
            return {"embedding": vectores[prompt]}
        return {"embedding": [float(len(prompt)), 1.0, 0.0]}

    monkeypatch.setattr(ollama, "embeddings", falso)
    return llamadas


def _codigo_de(exc: BaseException) -> str:
    """Obtiene el código ERR_* de un SupervisorError sin asumir su implementación."""
    for attr in ("codigo", "code", "error_code"):
        valor = getattr(exc, attr, None)
        if valor:
            return str(valor)
    if exc.args:
        return str(exc.args[0])
    return str(exc)


# ---------------------------------------------------------------------------
# Los 5 tests pedidos
# ---------------------------------------------------------------------------

def test_coseno_vectores_conocidos():
    assert rag.coseno([1, 0], [1, 0]) == pytest.approx(1.0)
    assert rag.coseno([1, 0], [0, 1]) == pytest.approx(0.0)
    assert rag.coseno([1, 0], [-1, 0]) == pytest.approx(-1.0)
    assert rag.coseno([1, 1], [1, 0]) == pytest.approx(math.sqrt(0.5))
    assert rag.coseno([2, 0, 0], [10, 0, 0]) == pytest.approx(1.0)  # invariante a la escala
    assert rag.coseno([0, 0], [1, 0]) == 0.0                        # norma cero


def test_buscar_devuelve_top_k_ordenado(monkeypatch, conn):
    _fake_embeddings(monkeypatch, {QUERY: VEC_QUERY})
    # similitudes con la query: 0.8944, 1.0, 0.9578, 0.8575 (todas sin fecha -> sin bonus)
    id_b = _insertar(conn, texto="b", vec=[1.0, 0.5, 0.0])
    id_a = _insertar(conn, texto="a", vec=[1.0, 0.0, 0.0])
    id_c = _insertar(conn, texto="c", vec=[1.0, 0.3, 0.0])
    _insertar(conn, texto="d", vec=[1.0, 0.6, 0.0])

    res = rag.buscar(conn, QUERY, top_k=3, umbral=0.0)

    assert [r["id"] for r in res] == [id_a, id_c, id_b]
    sims = [r["similitud"] for r in res]
    assert sims == sorted(sims, reverse=True)
    assert sims[0] == pytest.approx(1.0)
    assert len(rag.buscar(conn, QUERY, top_k=1, umbral=0.0)) == 1
    assert len(rag.buscar(conn, QUERY, umbral=0.0)) == min(cfg.RAG_TOP_K, 4)


def test_umbral_filtra_resultados_bajos(monkeypatch, conn):
    _fake_embeddings(monkeypatch, {QUERY: VEC_QUERY})
    id_alto = _insertar(conn, texto="alto", vec=[1.0, 0.0, 0.0])    # sim 1.0
    id_medio = _insertar(conn, texto="medio", vec=[1.0, 1.0, 0.0])  # sim 0.7071
    _insertar(conn, texto="bajo", vec=[0.0, 1.0, 0.0])              # sim 0.0

    monkeypatch.setattr(cfg, "RAG_SIM_THRESHOLD", 0.8)
    assert [r["id"] for r in rag.buscar(conn, QUERY, top_k=10)] == [id_alto]

    monkeypatch.setattr(cfg, "RAG_SIM_THRESHOLD", 0.5)
    assert [r["id"] for r in rag.buscar(conn, QUERY, top_k=10)] == [id_alto, id_medio]


def test_indexar_solo_actualiza_filas_sin_embedding(monkeypatch, conn):
    llamadas = _fake_embeddings(monkeypatch)
    id_con = _insertar(conn, run_id="r1", texto="guion uno", vec=[9.0, 9.0, 9.0])
    id_null = _insertar(conn, run_id="r1", texto="guion dos", vec=None)
    id_vacio = _insertar(conn, run_id="r1", texto="guion tres", vec=None)
    conn.execute(f"UPDATE {rag.TABLA} SET {rag.COL_EMB} = '' WHERE {rag.COL_ID} = ?", (id_vacio,))
    id_otro_run = _insertar(conn, run_id="r2", texto="guion cuatro", vec=None)
    conn.commit()

    n = rag.indexar(conn, "r1")

    assert n == 2
    assert llamadas == ["guion dos", "guion tres"]

    def emb(ident):
        return conn.execute(
            f"SELECT {rag.COL_EMB} FROM {rag.TABLA} WHERE {rag.COL_ID} = ?", (ident,)
        ).fetchone()[0]

    assert json.loads(emb(id_con)) == [9.0, 9.0, 9.0]          # intacta
    assert len(json.loads(emb(id_null))) == 3                  # indexada
    assert len(json.loads(emb(id_vacio))) == 3                 # indexada
    assert emb(id_otro_run) is None                            # otro run: no se toca

    assert rag.indexar(conn, "r1") == 0                        # idempotente


def test_ollama_caido_lanza_err_ollama_unreachable(monkeypatch, conn):
    def caido(*args, **kwargs):
        raise ConnectionError("Failed to connect to Ollama")

    # Simulamos que Ollama responde al ping (is_available=True) pero falla en embeddings.
    # Así probamos la ruta de error interna de embed(), no el guard de disponibilidad.
    import ollama_client as _oc
    monkeypatch.setattr(_oc, "_ollama_disponible", None)   # reset cache
    monkeypatch.setattr(_oc, "is_available", lambda **kw: True)
    monkeypatch.setattr(ollama, "embeddings", caido)

    with pytest.raises(SupervisorError) as e_embed:
        rag.embed("hola")
    assert "ERR_OLLAMA_UNREACHABLE" in _codigo_de(e_embed.value)

    # buscar() e indexar() ahora degradan silenciosamente cuando Ollama no está
    # disponible (devuelven [] y 0 respectivamente) en lugar de propagar el error.
    _insertar(conn, run_id="r1", texto="con embedding", vec=[1.0, 0.0, 0.0])
    resultado = rag.buscar(conn, QUERY, umbral=0.0)
    assert resultado == [], "buscar() debe devolver [] si Ollama no está disponible"

    _insertar(conn, run_id="r2", texto="sin embedding", vec=None)
    n = rag.indexar(conn, "r2")
    assert n == 0, "indexar() debe devolver 0 si Ollama no está disponible"


# ---------------------------------------------------------------------------
# Extras
# ---------------------------------------------------------------------------

def test_frescura_sube_el_score_pero_no_la_similitud(monkeypatch, conn):
    _fake_embeddings(monkeypatch, {QUERY: VEC_QUERY})
    monkeypatch.setattr(rag, "FRESHNESS_BONUS", 0.05)
    ahora = datetime.now(timezone.utc)
    viejo = (ahora - timedelta(days=cfg.RAG_FRESHNESS_DAYS + 110)).isoformat()
    reciente = (ahora - timedelta(days=10)).isoformat()

    id_viejo = _insertar(conn, texto="viejo", vec=[1.0, 0.2, 0.0], fecha=viejo)        # sim 0.9806
    id_reciente = _insertar(conn, texto="reciente", vec=[1.0, 0.3, 0.0], fecha=reciente)  # sim 0.9578

    res = rag.buscar(conn, QUERY, top_k=2, umbral=0.0)

    assert [r["id"] for r in res] == [id_reciente, id_viejo]
    assert res[0]["fresco"] is True and res[1]["fresco"] is False
    assert res[0]["similitud"] == pytest.approx(1 / math.sqrt(1.09))
    assert res[0]["score"] == pytest.approx(res[0]["similitud"] + 0.05)


def test_buscar_filtra_por_estilo(monkeypatch, conn):
    _fake_embeddings(monkeypatch, {QUERY: VEC_QUERY})
    _insertar(conn, estilo="TUTORIAL", texto="t", vec=[1.0, 0.0, 0.0])
    id_drama = _insertar(conn, estilo="DRAMA", texto="d", vec=[1.0, 0.1, 0.0])

    res = rag.buscar(conn, QUERY, top_k=5, estilo="DRAMA", umbral=0.0)

    assert [r["id"] for r in res] == [id_drama]


def test_buscar_sin_guiones_no_llama_a_ollama(monkeypatch, conn):
    llamadas = _fake_embeddings(monkeypatch)
    assert rag.buscar(conn, QUERY) == []
    assert llamadas == []
