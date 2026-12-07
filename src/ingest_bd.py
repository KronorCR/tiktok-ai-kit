"""
ingest_bd.py -- CLI para cargar guiones virales etiquetados en SQLite.

Uso (desde C:\\ProyectoTikTok, con el venv activo):
    python src/ingest_bd.py ingest [CSV] [--dry-run] [--backup] [--rebuild-chroma]

El CSV por defecto es data/guiones_virales/plantilla_etiquetado.csv.

Cómo se mapea el CSV a la tabla `guiones_virales`
  - Las cabeceras del CSV se emparejan por nombre (sin distinguir mayúsculas) con las
    columnas reales de la tabla (PRAGMA table_info). Las cabeceras que no existen en la
    tabla se ignoran con un aviso. La clave primaria y `embedding_bge_json` nunca se
    importan desde el CSV.
  - `guion_completo` es obligatoria. Si el CSV trae `estilo`, `hook_categoria` o
    `cta_tipo`, sus valores se validan contra los Literal de schemas.py.
  - Las celdas vacías se omiten del INSERT (se aplican los DEFAULT del esquema).
  - Los guiones ya presentes (mismo `guion_completo`) o repetidos dentro del CSV se omiten.
  - Todo o nada: si alguna fila es inválida no se inserta ninguna.

Códigos de salida (ajustar EXIT_POR_CODIGO si §7.5 dice otra cosa)
  0  éxito
  2  entrada inválida (CSV inexistente/ilegible/inválido)         ERR_INPUT_INVALID
  3  entorno o dependencia no disponible                           ERR_ENV_INVALID, ERR_DISK_LOW,
                                                                   ERR_MODEL_NOT_FOUND,
                                                                   ERR_OLLAMA_UNREACHABLE, ERR_DB_LOCKED
  4  cualquier otro fallo de ejecución
"""

from __future__ import annotations

import csv
import io
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, get_args

import typer

import config as cfg
from db import backup_db, get_conn
from schemas import CtaTipo, Estilo, HookCategoria
from supervisor import SupervisorError

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------
TABLA = "guiones_virales"
COL_GUION = "guion_completo"
COL_EMB = "embedding_bge_json"
CSV_DEFAULT_NAME = "plantilla_etiquetado.csv"

EXIT_OK = 0
EXIT_INPUT = 2
EXIT_ENTORNO = 3
EXIT_EJECUCION = 4

EXIT_POR_CODIGO: dict[str, int] = {
    "ERR_INPUT_INVALID": EXIT_INPUT,
    "ERR_ENV_INVALID": EXIT_ENTORNO,
    "ERR_DISK_LOW": EXIT_ENTORNO,
    "ERR_MODEL_NOT_FOUND": EXIT_ENTORNO,
    "ERR_OLLAMA_UNREACHABLE": EXIT_ENTORNO,
    "ERR_DB_LOCKED": EXIT_ENTORNO,
}

# columna del CSV -> (valores permitidos, normalización)
_VALIDACIONES: dict[str, tuple[tuple[str, ...], str]] = {
    "estilo": (get_args(Estilo), "upper"),
    "hook_categoria": (get_args(HookCategoria), "lower"),
    "cta_tipo": (get_args(CtaTipo), "lower"),
}

MAX_ERRORES_MOSTRADOS = 20

app = typer.Typer(add_completion=False, help="Ingesta de guiones virales etiquetados.")


@app.callback()
def _main() -> None:
    """Herramientas de base de datos del proyecto."""


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def _codigo_err(exc: BaseException) -> str:
    """Extrae el código ERR_* de un SupervisorError sin asumir su implementación."""
    candidatos: list[str] = []
    for attr in ("codigo", "code", "error_code"):
        valor = getattr(exc, attr, None)
        if valor:
            candidatos.append(str(valor))
    if getattr(exc, "args", None):
        candidatos.append(str(exc.args[0]))
    candidatos.append(str(exc))
    for texto in candidatos:
        m = re.search(r"ERR_[A-Z0-9_]+", texto)
        if m:
            return m.group(0)
    return "ERR_DESCONOCIDO"


def _corto(texto: str, n: int = 60) -> str:
    plano = " ".join(str(texto).split())
    return plano if len(plano) <= n else plano[: n - 3] + "..."


def _detectar_delimitador(texto: str) -> str:
    """Elige entre ',', ';' y tabulador según la cabecera (Excel regional suele usar ';')."""
    primera = next((ln for ln in texto.splitlines() if ln.strip()), "")
    cuentas = {d: primera.count(d) for d in (",", ";", "\t")}
    mejor = max(cuentas, key=lambda d: cuentas[d])
    return mejor if cuentas[mejor] > 0 else ","


# ---------------------------------------------------------------------------
# Lectura y validación
# ---------------------------------------------------------------------------

def _leer_csv(
    ruta: Path, encoding: str, delimiter: Optional[str]
) -> tuple[list[str], list[tuple[int, dict[str, str]]]]:
    """Devuelve (cabecera normalizada, [(nº de línea, fila)]). Lanza ERR_INPUT_INVALID."""
    if not ruta.is_file():
        raise SupervisorError("ERR_INPUT_INVALID", f"No existe el CSV: {ruta}")
    try:
        texto = ruta.read_text(encoding=encoding)
    except UnicodeDecodeError as exc:
        raise SupervisorError(
            "ERR_INPUT_INVALID",
            f"No se pudo leer {ruta.name} como {encoding} ({exc.reason}). "
            f"Prueba --encoding cp1252 o guarda el CSV como UTF-8.",
        ) from exc
    except OSError as exc:
        raise SupervisorError("ERR_INPUT_INVALID", f"No se pudo abrir {ruta}: {exc}") from exc

    if not texto.strip():
        raise SupervisorError("ERR_INPUT_INVALID", f"El CSV está vacío: {ruta}")

    sep = delimiter or _detectar_delimitador(texto)
    lector = csv.DictReader(io.StringIO(texto, newline=""), delimiter=sep)
    if not lector.fieldnames:
        raise SupervisorError("ERR_INPUT_INVALID", "El CSV no tiene cabecera")

    cabecera = [(c or "").strip().lower() for c in lector.fieldnames]
    vistas = [c for c in cabecera if c]
    if len(set(vistas)) != len(vistas):
        raise SupervisorError("ERR_INPUT_INVALID", "La cabecera del CSV tiene columnas repetidas")
    lector.fieldnames = cabecera

    filas: list[tuple[int, dict[str, str]]] = []
    for fila in lector:
        linea = lector.line_num
        extras = fila.pop(None, None)  # campos de más sin cabecera
        limpia = {k: (v or "").strip() for k, v in fila.items() if k}
        if extras and any((x or "").strip() for x in extras):
            limpia["__extras__"] = "1"
        if not any(v for k, v in limpia.items() if k != "__extras__"):
            continue  # fila totalmente vacía
        filas.append((linea, limpia))
    return [c for c in cabecera if c], filas


def _columnas_tabla(conn: sqlite3.Connection) -> tuple[dict[str, str], set[str]]:
    """({nombre_en_minúsculas: nombre_real}, {nombres de clave primaria})."""
    info = conn.execute(f'PRAGMA table_info("{TABLA}")').fetchall()
    if not info:
        raise SupervisorError(
            "ERR_ENV_INVALID", f"La tabla {TABLA} no existe en la base de datos"
        )
    columnas = {fila[1].lower(): fila[1] for fila in info}
    pks = {fila[1] for fila in info if fila[5]}
    return columnas, pks


def _validar_filas(
    filas: list[tuple[int, dict[str, str]]],
    mapeo: dict[str, str],
    existentes: set[str],
) -> tuple[list[tuple[int, dict[str, Any]]], list[tuple[int, str]], list[int]]:
    """
    Devuelve (válidas, errores, duplicadas).
      válidas   : [(línea, {columna_real: valor})] solo con celdas no vacías
      errores   : [(línea, mensaje)]
      duplicadas: [línea]
    """
    validas: list[tuple[int, dict[str, Any]]] = []
    errores: list[tuple[int, str]] = []
    duplicadas: list[int] = []
    vistos = set(existentes)

    for linea, fila in filas:
        if fila.get("__extras__"):
            errores.append((linea, "tiene más campos que columnas en la cabecera"))
            continue

        valores = {mapeo[c]: v for c, v in fila.items() if c in mapeo and v != ""}

        guion = valores.get(COL_GUION, "")
        if not guion:
            errores.append((linea, f"'{COL_GUION}' vacío"))
            continue

        fallo = False
        for col_csv, (permitidos, modo) in _VALIDACIONES.items():
            col_real = mapeo.get(col_csv)
            if col_real is None or col_real not in valores:
                continue
            valor = valores[col_real].upper() if modo == "upper" else valores[col_real].lower()
            if valor not in permitidos:
                errores.append(
                    (linea, f"{col_csv}={valores[col_real]!r} no válido (permitidos: {', '.join(permitidos)})")
                )
                fallo = True
                break
            valores[col_real] = valor
        if fallo:
            continue

        if guion in vistos:
            duplicadas.append(linea)
            continue
        vistos.add(guion)
        validas.append((linea, valores))

    return validas, errores, duplicadas


# ---------------------------------------------------------------------------
# Ejecución
# ---------------------------------------------------------------------------

def _comillas(nombre: str) -> str:
    return '"' + nombre.replace('"', '""') + '"'


def _ejecutar(
    csv_path: Path,
    db_path: Optional[Path],
    dry_run: bool,
    backup: bool,
    rebuild: bool,
    encoding: str,
    delimiter: Optional[str],
) -> None:
    cabecera, filas = _leer_csv(csv_path, encoding, delimiter)
    typer.echo(f"CSV: {csv_path} ({len(filas)} filas con datos)")

    conn = get_conn(db_path)
    try:
        columnas, pks = _columnas_tabla(conn)

        excluidas = {c.lower() for c in pks} | {COL_EMB}
        mapeo = {c: columnas[c] for c in cabecera if c in columnas and c not in excluidas}
        ignoradas = [c for c in cabecera if c not in mapeo]
        if ignoradas:
            typer.echo(f"Aviso: columnas del CSV ignoradas: {', '.join(ignoradas)}", err=True)
        if COL_GUION not in mapeo:
            raise SupervisorError(
                "ERR_INPUT_INVALID",
                f"El CSV debe tener la columna '{COL_GUION}' y la tabla {TABLA} también",
            )

        col_guion_real = mapeo[COL_GUION]
        existentes = {
            str(r[0]).strip()
            for r in conn.execute(
                f"SELECT {_comillas(col_guion_real)} FROM {TABLA} "
                f"WHERE {_comillas(col_guion_real)} IS NOT NULL"
            )
        }

        validas, errores, duplicadas = _validar_filas(filas, mapeo, existentes)

        if errores:
            for linea, msg in errores[:MAX_ERRORES_MOSTRADOS]:
                typer.echo(f"  línea {linea}: {msg}", err=True)
            if len(errores) > MAX_ERRORES_MOSTRADOS:
                typer.echo(f"  ... y {len(errores) - MAX_ERRORES_MOSTRADOS} errores más", err=True)
            raise SupervisorError(
                "ERR_INPUT_INVALID",
                f"{len(errores)} filas inválidas; no se insertó nada",
            )

        if dry_run:
            for linea, valores in validas:
                estilo = valores.get(mapeo.get("estilo", ""), "-")
                typer.echo(
                    f"  línea {linea}: INSERT estilo={estilo} "
                    f'{COL_GUION}="{_corto(valores[col_guion_real])}"'
                )
            for linea in duplicadas:
                typer.echo(f"  línea {linea}: OMITIDA (duplicado)")
            typer.echo(
                f"[dry-run] {len(validas)} a insertar, {len(duplicadas)} duplicadas, "
                f"0 inválidas. No se escribió nada."
            )
            if backup:
                typer.echo("[dry-run] --backup omitido")
            if rebuild:
                typer.echo("[dry-run] --rebuild-chroma omitido")
            return

        if backup and validas:
            destino = cfg.DB_BACKUP_DIR / f"viral_{datetime.now():%Y%m%d_%H%M%S}.db"
            backup_db(conn, destino)
            typer.echo(f"Backup: {destino}")

        insertadas = 0
        linea_actual = 0
        try:
            with conn:  # una sola transacción: todo o nada
                for linea, valores in validas:
                    linea_actual = linea
                    # Inyectar fecha_ingesta si la tabla la requiere y el CSV no la trae
                    if "fecha_ingesta" in columnas and "fecha_ingesta" not in valores:
                        valores["fecha_ingesta"] = datetime.now().strftime("%Y-%m-%d")
                    cols = list(valores)
                    sql = (
                        f"INSERT INTO {TABLA} ({', '.join(_comillas(c) for c in cols)}) "
                        f"VALUES ({', '.join('?' for _ in cols)})"
                    )
                    conn.execute(sql, [valores[c] for c in cols])
                    insertadas += 1
        except sqlite3.IntegrityError as exc:
            raise SupervisorError(
                "ERR_INPUT_INVALID",
                f"línea {linea_actual}: la BD rechazó la fila ({exc}); no se insertó nada",
            ) from exc

        typer.echo(f"Insertadas: {insertadas} | duplicadas omitidas: {len(duplicadas)}")

        if rebuild:
            from viral_rag import indexar  # import diferido: exige numpy/ollama solo aquí

            n = indexar(conn, None)
            typer.echo(f"Embeddings generados: {n}")
    finally:
        conn.close()


@app.command("ingest")
def ingest(
    csv_path: Optional[Path] = typer.Argument(
        None,
        help=f"CSV a ingestar (por defecto: <GUIONES_DIR>/{CSV_DEFAULT_NAME}).",
        show_default=False,
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Imprime lo que haría sin escribir en la BD."
    ),
    backup: bool = typer.Option(
        False, "--backup", help="Hace backup de la BD (backup_db) antes de insertar."
    ),
    rebuild_chroma: bool = typer.Option(
        False,
        "--rebuild-chroma",
        help="Tras insertar, genera los embeddings pendientes con viral_rag.indexar (sin Chroma).",
    ),
    db_path: Optional[Path] = typer.Option(
        None, "--db", help="Ruta de la BD (por defecto config.DB_PATH).", show_default=False
    ),
    encoding: str = typer.Option("utf-8-sig", "--encoding", help="Codificación del CSV."),
    delimiter: Optional[str] = typer.Option(
        None, "--delimiter", help="Separador del CSV (por defecto se detecta: , ; o tabulador).",
        show_default=False,
    ),
) -> None:
    """Lee el CSV etiquetado e inserta sus filas en guiones_virales."""
    ruta = csv_path if csv_path is not None else cfg.GUIONES_DIR / CSV_DEFAULT_NAME

    codigo_salida = EXIT_OK
    try:
        _ejecutar(ruta, db_path, dry_run, backup, rebuild_chroma, encoding, delimiter)
    except SupervisorError as exc:
        cod = _codigo_err(exc)
        typer.echo(f"{cod}: {exc}", err=True)
        codigo_salida = EXIT_POR_CODIGO.get(cod, EXIT_EJECUCION)
    except sqlite3.OperationalError as exc:
        if "locked" in str(exc).lower():
            typer.echo(f"ERR_DB_LOCKED: {exc}", err=True)
            codigo_salida = EXIT_ENTORNO
        else:
            typer.echo(f"Error de base de datos: {exc}", err=True)
            codigo_salida = EXIT_EJECUCION
    except Exception as exc:  # noqa: BLE001 -- última red de seguridad del CLI
        typer.echo(f"Error inesperado ({type(exc).__name__}): {exc}", err=True)
        codigo_salida = EXIT_EJECUCION

    if codigo_salida != EXIT_OK:
        raise typer.Exit(codigo_salida)


if __name__ == "__main__":
    app()
