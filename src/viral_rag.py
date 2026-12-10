"""
viral_rag.py -- RAG sin Chroma para guiones virales.

Flujo
  - embed(texto)           : embedding bge-m3 vía ollama.embeddings.
  - indexar(conn, run_id)  : calcula y guarda (JSON) el embedding de las filas de
                             `guiones_virales` que aún no lo tienen.
  - buscar(conn, query)    : embebe la query y calcula el coseno con numpy contra
                             TODOS los guiones con embedding; filtra por
                             RAG_SIM_THRESHOLD y devuelve los RAG_TOP_K mejores.

Frescura
  Los guiones con <= RAG_FRESHNESS_DAYS días reciben un bonus ADITIVO
  (FRESHNESS_BONUS) en el score de ranking. El umbral se aplica siempre a la
  similitud coseno pura, nunca al score con bonus.

Errores
  - SupervisorError("ERR_OLLAMA_UNREACHABLE"): Ollama no responde / falla la llamada.
  - SupervisorError("ERR_MODEL_NOT_FOUND")    : Ollama responde 404 (modelo no descargado).
"""

from __future__ import annotations

import json
import logging
import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional

import numpy as np
try:
    import ollama
except ImportError:
    ollama = None  # type: ignore[assignment]

import config as cfg
from supervisor import SupervisorError

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Nombres de tabla/columnas (ajustar aquí si db_schema.sql usa otros)
# ---------------------------------------------------------------------------
TABLA = "guiones_virales"
COL_ID = "id"
COL_RUN = "titulo_original"   # guiones_virales no tiene run_id; se agrupa por titulo
COL_ESTILO = "estilo"
COL_TEXTO = "guion_completo"  # texto del guion que se embebe (db_schema.sql)
COL_FECHA = "created_at"      # ISO 8601 o 'YYYY-MM-DD HH:MM:SS' (UTC si no trae zona)
COL_EMB = "embedding_bge_json"

# Bonus aditivo de ranking para guiones frescos (config.py aún no lo define)
FRESHNESS_BONUS: float = getattr(cfg, "RAG_FRESHNESS_BONUS", 0.05)


# ---------------------------------------------------------------------------
# Matemática
# ---------------------------------------------------------------------------

def coseno(a: Any, b: Any) -> float:
    """Similitud coseno entre dos vectores. Devuelve 0.0 si alguno tiene norma 0."""
    va = np.asarray(a, dtype=np.float64)
    vb = np.asarray(b, dtype=np.float64)
    na = float(np.linalg.norm(va))
    nb = float(np.linalg.norm(vb))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(np.dot(va, vb) / (na * nb))


# ---------------------------------------------------------------------------
# Embeddings (Ollama)
# ---------------------------------------------------------------------------

def _extraer_embedding(resp: Any) -> Any:
    """Soporta respuesta tipo dict y objeto con atributo `embedding`."""
    try:
        return resp["embedding"]
    except (KeyError, TypeError, AttributeError):
        return getattr(resp, "embedding", None)


def embed(texto: str) -> list[float]:
    """Embedding bge-m3 del texto. Lanza SupervisorError si Ollama no responde."""
    if not isinstance(texto, str) or not texto.strip():
        raise ValueError("embed() requiere un texto no vacío")

    # Si Ollama no está disponible (p.ej. en Streamlit Cloud), falla rápido
    from ollama_client import is_available as _ollama_ok
    if not _ollama_ok():
        raise SupervisorError(
            "ERR_OLLAMA_UNREACHABLE",
            "Ollama no disponible en este entorno; RAG desactivado.",
        )

    try:
        resp = ollama.embeddings(model=cfg.MODEL_EMBED, prompt=texto)
    except Exception as exc:  # ConnectionError, httpx.*, ResponseError, ...
        if getattr(exc, "status_code", None) == 404:
            raise SupervisorError(
                "ERR_MODEL_NOT_FOUND",
                f"Modelo {cfg.MODEL_EMBED} no está descargado en Ollama",
            ) from exc
        raise SupervisorError(
            "ERR_OLLAMA_UNREACHABLE", f"Ollama no responde: {exc}"
        ) from exc

    vec = _extraer_embedding(resp)
    if not vec:
        raise SupervisorError(
            "ERR_OLLAMA_UNREACHABLE", "Ollama devolvió una respuesta sin embedding"
        )
    return [float(x) for x in vec]


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------

def _parse_embedding(raw: Any, dim: int, ident: Any) -> Optional[np.ndarray]:
    """JSON -> vector 1-D de longitud `dim`; None (con aviso) si está corrupto."""
    try:
        vec = np.asarray(json.loads(raw), dtype=np.float64)
    except (TypeError, ValueError):
        log.warning("Embedding ilegible en %s id=%s; se ignora", TABLA, ident)
        return None
    if vec.ndim != 1 or vec.shape[0] != dim or not np.all(np.isfinite(vec)):
        log.warning("Embedding con forma inválida en %s id=%s; se ignora", TABLA, ident)
        return None
    return vec


def _es_fresco(fecha: Any, ahora: datetime) -> bool:
    """True si la fecha tiene <= RAG_FRESHNESS_DAYS días. Fechas ausentes/ilegibles -> False."""
    if not fecha:
        return False
    try:
        dt = datetime.fromisoformat(str(fecha))
    except ValueError:
        return False
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    edad_dias = (ahora - dt).total_seconds() / 86400.0
    return edad_dias <= cfg.RAG_FRESHNESS_DAYS


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def buscar(
    conn: sqlite3.Connection,
    query: str,
    top_k: int = cfg.RAG_TOP_K,
    estilo: Optional[str] = None,
    *,
    umbral: Optional[float] = None,
) -> list[dict]:
    """
    Guiones más parecidos a `query`, ordenados por score descendente.

    Cada dict: id, run_id, estilo, texto, created_at, similitud (coseno puro),
    fresco (bool) y score (= similitud + FRESHNESS_BONUS si es fresco).
    Solo entran los de similitud >= umbral (por defecto cfg.RAG_SIM_THRESHOLD).
    Si no hay guiones con embedding devuelve [] sin llamar a Ollama.
    """
    if top_k <= 0:
        return []
    umbral = cfg.RAG_SIM_THRESHOLD if umbral is None else umbral

    sql = (
        f"SELECT {COL_ID}, {COL_RUN}, {COL_ESTILO}, {COL_TEXTO}, {COL_FECHA}, {COL_EMB} "
        f"FROM {TABLA} WHERE {COL_EMB} IS NOT NULL AND {COL_EMB} != ''"
    )
    params: list[Any] = []
    if estilo is not None:
        sql += f" AND {COL_ESTILO} = ?"
        params.append(estilo)
    filas = conn.execute(sql, params).fetchall()
    if not filas:
        return []

    try:
        q = np.asarray(embed(query), dtype=np.float64)
    except SupervisorError as _emb_err:
        if _emb_err.code == "ERR_OLLAMA_UNREACHABLE":
            log.info("buscar(): Ollama no disponible, RAG omitido.")
            return []
        raise
    nq = float(np.linalg.norm(q))
    if nq == 0.0:
        return []

    validas: list[Any] = []
    vectores: list[np.ndarray] = []
    for fila in filas:
        vec = _parse_embedding(fila[5], q.shape[0], fila[0])
        if vec is not None:
            validas.append(fila)
            vectores.append(vec)
    if not vectores:
        return []

    matriz = np.vstack(vectores)
    denom = np.linalg.norm(matriz, axis=1) * nq
    with np.errstate(divide="ignore", invalid="ignore"):
        sims = (matriz @ q) / denom
    sims = np.nan_to_num(sims, nan=0.0, posinf=0.0, neginf=0.0)

    ahora = datetime.now(timezone.utc)
    resultados: list[dict] = []
    for fila, sim in zip(validas, sims):
        sim = float(sim)
        if sim < umbral:
            continue
        fresco = _es_fresco(fila[4], ahora)
        resultados.append(
            {
                "id": fila[0],
                "run_id": fila[1],
                "estilo": fila[2],
                "texto": fila[3],
                "created_at": fila[4],
                "similitud": sim,
                "fresco": fresco,
                "score": sim + (FRESHNESS_BONUS if fresco else 0.0),
            }
        )

    resultados.sort(key=lambda r: (r["score"], r["similitud"]), reverse=True)
    return resultados[:top_k]


def indexar(conn: sqlite3.Connection, run_id: Optional[str]) -> int:
    """
    Calcula y guarda el embedding de las filas de `guiones_virales` de ese run_id
    que no tienen embedding (NULL o vacío). run_id=None indexa todas las pendientes.
    Las filas que ya tienen embedding no se tocan. Hace commit por fila, así un
    fallo de Ollama a mitad no pierde lo ya indexado. Devuelve cuántas actualizó.
    """
    sql = (
        f"SELECT {COL_ID}, {COL_TEXTO} FROM {TABLA} "
        f"WHERE ({COL_EMB} IS NULL OR {COL_EMB} = '')"
    )
    params: list[Any] = []
    if run_id is not None:
        sql += f" AND {COL_RUN} = ?"
        params.append(run_id)
    sql += f" ORDER BY {COL_ID}"

    pendientes = conn.execute(sql, params).fetchall()

    actualizadas = 0
    for fila in pendientes:
        ident, texto = fila[0], fila[1]
        if texto is None or not str(texto).strip():
            log.warning("Guion id=%s sin texto; no se indexa", ident)
            continue
        try:
            vec = embed(str(texto))
        except SupervisorError as _emb_err:
            if _emb_err.code == "ERR_OLLAMA_UNREACHABLE":
                log.info("indexar(): Ollama no disponible, indexado omitido.")
                return actualizadas
            raise
        with conn:
            conn.execute(
                f"UPDATE {TABLA} SET {COL_EMB} = ? WHERE {COL_ID} = ?",
                (json.dumps(vec, separators=(",", ":")), ident),
            )
        actualizadas += 1
    return actualizadas
