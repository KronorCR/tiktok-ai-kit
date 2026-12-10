"""
db.py -- Helper SQLite sin ORM (solo sqlite3 de la biblioteca estándar).

Tablas usadas (definidas en db_schema.sql):
  - proyectos       (run_id, duracion_s, estilo, plan, idioma_origen, estado,
                     machine_time_s, updated_at, ...)
  - errores_corrida (run_id, codigo, etapa, mensaje, ...)

Cada función de escritura hace commit por sí misma.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional, Union

import config as cfg

SCHEMA_PATH: Path = Path(__file__).resolve().parent / "db_schema.sql"
BUSY_TIMEOUT_S: float = 30.0

PathLike = Union[str, Path]


def _sin_tablas(conn: sqlite3.Connection) -> bool:
    fila = conn.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    ).fetchone()
    return fila[0] == 0


def get_conn(db_path: Optional[PathLike] = None) -> sqlite3.Connection:
    """
    Abre la conexión con WAL, foreign_keys=ON, cache_size=-32000 (≈32 MB) y
    synchronous=NORMAL. Si la BD no existe (o existe vacía, sin tablas) aplica
    src/db_schema.sql. Por defecto usa config.DB_PATH.

    Si TURSO_DATABASE_URL y TURSO_AUTH_TOKEN están en el entorno, delega a
    db_cloud.get_conn() y devuelve una conexión Turso en su lugar.
    """
    import os
    if db_path is None and os.getenv("TURSO_DATABASE_URL") and os.getenv("TURSO_AUTH_TOKEN"):
        from db_cloud import get_conn as _turso_get_conn
        return _turso_get_conn(db_path)

    destino: PathLike = cfg.DB_PATH if db_path is None else db_path
    if str(destino) != ":memory:":
        destino = Path(destino)
        destino.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(destino), timeout=BUSY_TIMEOUT_S)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA cache_size=-32000")
        conn.execute("PRAGMA synchronous=NORMAL")
        if _sin_tablas(conn):
            conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    except Exception:
        conn.close()
        raise
    return conn


def insert_proyecto(
    conn: sqlite3.Connection,
    run_id: str,
    duracion_s: int,
    estilo: str,
    plan: str,
    idioma_origen: str = "es-419",
) -> None:
    """Inserta una fila en `proyectos`. estado y marcas de tiempo usan los DEFAULT del esquema."""
    with conn:
        conn.execute(
            "INSERT INTO proyectos (run_id, duracion_objetivo_s, estilo, plan_l1, idioma_origen) "
            "VALUES (?, ?, ?, ?, ?)",
            (run_id, duracion_s, estilo, plan, idioma_origen),
        )


def update_proyecto_estado(
    conn: sqlite3.Connection,
    run_id: str,
    estado: str,
    machine_time_s: Optional[float] = None,
) -> int:
    """
    Actualiza `estado` (y `machine_time_s` si se indica) y refresca `updated_at` (UTC).
    Devuelve el nº de filas afectadas (0 si el run_id no existe).
    """
    sets = ["estado = ?", "updated_at = datetime('now')"]
    params: list = [estado]
    if machine_time_s is not None:
        sets.append("machine_time_s = ?")
        params.append(machine_time_s)
    params.append(run_id)

    with conn:
        cur = conn.execute(
            f"UPDATE proyectos SET {', '.join(sets)} WHERE run_id = ?",
            params,
        )
    return cur.rowcount


def log_error(
    conn: sqlite3.Connection,
    run_id: str,
    codigo: str,
    etapa: str = "",
    mensaje: str = "",
) -> int:
    """Inserta una fila en `errores_corrida`. Devuelve el rowid insertado."""
    with conn:
        cur = conn.execute(
            "INSERT INTO errores_corrida (run_id, codigo_error, etapa, mensaje) VALUES (?, ?, ?, ?)",
            (run_id, codigo, etapa, mensaje),
        )
    return cur.lastrowid


def backup_db(conn: sqlite3.Connection, backup_path: PathLike) -> Path:
    """Copia consistente de la BD con sqlite3.Connection.backup(). Devuelve la ruta del respaldo."""
    destino = Path(backup_path)
    destino.parent.mkdir(parents=True, exist_ok=True)
    respaldo = sqlite3.connect(str(destino))
    try:
        conn.backup(respaldo)
    finally:
        respaldo.close()
    return destino
