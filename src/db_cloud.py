"""
db_cloud.py -- Capa de conexión dual: Turso (HTTP) o SQLite local.

Usa la API HTTP de Turso (/v2/pipeline) con urllib de la biblioteca estándar.
No requiere ningún paquete externo adicional.

Si TURSO_DATABASE_URL y TURSO_AUTH_TOKEN están en el entorno, todas las
operaciones van a Turso. Si no, se usa el SQLite local de siempre.

Uso:
    from db_cloud import get_conn
    conn = get_conn()           # mismo contrato que db.get_conn()
    conn.execute("SELECT ...")
    conn.commit()               # no-op en Turso (cada execute es atómico)
    conn.close()                # no-op en Turso (sin conexión persistente)
"""

from __future__ import annotations

import json
import os
import sqlite3
import urllib.request
from pathlib import Path
from typing import Any, Iterator, Optional, Union

PathLike = Union[str, Path]

_TURSO_URL = os.getenv("TURSO_DATABASE_URL", "").rstrip("/").replace("libsql://", "https://", 1)
_TURSO_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "")
_USE_TURSO = bool(_TURSO_URL and _TURSO_TOKEN)

_SCHEMA_PATH = Path(__file__).resolve().parent / "db_schema.sql"


# ---------------------------------------------------------------------------
# Fila compatible con sqlite3.Row
# ---------------------------------------------------------------------------
class _Row:
    def __init__(self, columns: list[str], values: list[Any]) -> None:
        self._cols = columns
        self._vals = values

    def __getitem__(self, key: Union[int, str]) -> Any:
        if isinstance(key, int):
            return self._vals[key]
        return self._vals[self._cols.index(key)]

    def keys(self) -> list[str]:
        return self._cols

    def __iter__(self) -> Iterator[Any]:
        return iter(self._vals)

    def __len__(self) -> int:
        return len(self._vals)

    def __repr__(self) -> str:
        return str(dict(zip(self._cols, self._vals)))


# ---------------------------------------------------------------------------
# Cursor compatible con sqlite3.Cursor
# ---------------------------------------------------------------------------
class _TursoCursor:
    def __init__(self, columns: list[str], rows: list[Any],
                 lastrowid: Optional[int] = None,
                 rowcount: int = 0) -> None:
        self._columns = columns
        self._rows = [_Row(columns, r) for r in rows]
        self._pos = 0
        self.lastrowid: Optional[int] = lastrowid
        self.rowcount: int = rowcount

    def fetchone(self) -> Optional[_Row]:
        if self._pos >= len(self._rows):
            return None
        row = self._rows[self._pos]
        self._pos += 1
        return row

    def fetchall(self) -> list[_Row]:
        rest = self._rows[self._pos:]
        self._pos = len(self._rows)
        return rest

    def __iter__(self) -> Iterator[_Row]:
        return iter(self._rows)


# ---------------------------------------------------------------------------
# Comunicación con la API HTTP de Turso
# ---------------------------------------------------------------------------
def _turso_request(statements: list[dict]) -> list[dict]:
    """
    Envía un batch de sentencias a la API /v2/pipeline de Turso.
    Cada elemento de `statements` es {"sql": "...", "args": [...]} o {"sql": "..."}.
    Devuelve la lista de resultados.
    
    Lanza RuntimeError si alguna sentencia falla.
    """
    pipeline_url = f"{_TURSO_URL}/v2/pipeline"
    requests_body = []
    for stmt in statements:
        requests_body.append({"type": "execute", "stmt": stmt})
    requests_body.append({"type": "close"})

    payload = json.dumps({"requests": requests_body}).encode("utf-8")
    req = urllib.request.Request(
        pipeline_url,
        data=payload,
        headers={
            "Authorization": f"Bearer {_TURSO_TOKEN}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())

    results = []
    for item in data.get("results", []):
        if item.get("type") == "error":
            error_msg = item.get("error", {}).get("message", "Turso error desconocido")
            raise RuntimeError(f"Turso SQL error: {error_msg}")
        if item.get("type") == "ok":
            response = item.get("response", {})
            if response.get("type") == "execute":
                results.append(response.get("result", {}))
    return results


def _decode_value(v: dict) -> Any:
    """Convierte un valor del protocolo Turso a Python."""
    t = v.get("type")
    val = v.get("value")
    if t == "null" or val is None:
        return None
    if t == "integer":
        return int(val)
    if t == "real":
        return float(val)
    return val  # text, blob -> str


def _parse_result(result: dict) -> tuple[list[str], list[list[Any]], Optional[int], int]:
    """Extrae columnas, filas, lastrowid y rowcount de un resultado Turso."""
    cols = [c.get("name", "") for c in result.get("cols", [])]
    rows = [[_decode_value(v) for v in row] for row in result.get("rows", [])]
    lastrowid_raw = result.get("last_insert_rowid")
    lastrowid = int(lastrowid_raw) if lastrowid_raw else None
    rowcount_raw = result.get("affected_row_count")
    rowcount = int(rowcount_raw) if rowcount_raw is not None else len(rows)
    return cols, rows, lastrowid, rowcount


def _sql_to_stmt(sql: str, parameters: Any = ()) -> dict:
    """Convierte sql + parámetros posicionales al formato de la API Turso."""
    args = [{"type": "text", "value": str(p)} if isinstance(p, str)
            else {"type": "integer", "value": str(int(p))} if isinstance(p, int)
            else {"type": "real", "value": str(float(p))} if isinstance(p, float)
            else {"type": "null"} if p is None
            else {"type": "text", "value": str(p)}
            for p in parameters]
    stmt: dict = {"sql": sql}
    if args:
        stmt["args"] = args
    return stmt


# ---------------------------------------------------------------------------
# Conexión Turso compatible con sqlite3.Connection
# ---------------------------------------------------------------------------
class TursoConn:
    """
    Conexión HTTP a Turso con la misma interfaz que sqlite3.Connection.
    Soporta: execute, executemany, executescript, commit, rollback, close
    y el context manager (with conn:).
    """

    def __init__(self) -> None:
        self.row_factory = None  # aceptado pero ignorado

    def execute(self, sql: str, parameters: Any = ()) -> _TursoCursor:
        stmt = _sql_to_stmt(sql, parameters)
        results = _turso_request([stmt])
        if not results:
            return _TursoCursor([], [])
        cols, rows, lastrowid, rowcount = _parse_result(results[0])
        return _TursoCursor(cols, rows, lastrowid, rowcount)

    def executemany(self, sql: str, seq_of_params: Any) -> _TursoCursor:
        stmts = [_sql_to_stmt(sql, p) for p in seq_of_params]
        if not stmts:
            return _TursoCursor([], [])
        results = _turso_request(stmts)
        last = results[-1] if results else {}
        cols, rows, lastrowid, _ = _parse_result(last)
        rowcount = sum(_parse_result(r)[3] for r in results)
        return _TursoCursor(cols, rows, lastrowid, rowcount)

    def executescript(self, sql_script: str) -> None:
        """Ejecuta un script SQL con múltiples sentencias."""
        stmts = []
        for raw in sql_script.split(";"):
            stmt = raw.strip()
            # ignora comentarios y líneas vacías
            lines = [l for l in stmt.splitlines() if not l.strip().startswith("--")]
            clean = "\n".join(lines).strip()
            if clean:
                stmts.append({"sql": clean})
        if stmts:
            _turso_request(stmts)

    def commit(self) -> None:
        pass  # Turso confirma cada Statement automáticamente

    def rollback(self) -> None:
        pass

    def close(self) -> None:
        pass  # sin conexión persistente

    def __enter__(self) -> "TursoConn":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        pass


# ---------------------------------------------------------------------------
# Inicialización del esquema en Turso
# ---------------------------------------------------------------------------
def _turso_sin_tablas(conn: TursoConn) -> bool:
    try:
        cur = conn.execute(
            "SELECT COUNT(*) FROM sqlite_master "
            "WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
        row = cur.fetchone()
        return row is None or int(row[0]) == 0
    except Exception:
        return True


# ---------------------------------------------------------------------------
# Fachada pública
# ---------------------------------------------------------------------------
def get_conn(db_path: Optional[PathLike] = None) -> Any:
    """
    Devuelve TursoConn si las env vars están presentes,
    o sqlite3.Connection local en caso contrario.
    """
    if _USE_TURSO:
        conn = TursoConn()
        if _turso_sin_tablas(conn):
            schema = _SCHEMA_PATH.read_text(encoding="utf-8")
            conn.executescript(schema)
        return conn

    # SQLite local - sin importar db.py para evitar recursión
    from src import config as cfg
    destino = cfg.DB_PATH if db_path is None else db_path
    
    if str(destino) != ":memory:":
        destino = Path(destino)
        destino.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(str(destino), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA cache_size = -32000")
    conn.execute("PRAGMA synchronous = NORMAL")
    
    # Aplicar schema si está vacío
    cursor = conn.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    )
    if cursor.fetchone()[0] == 0:
        schema = _SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema)
    
    return conn

