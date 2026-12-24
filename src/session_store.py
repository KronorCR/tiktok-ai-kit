"""
src/session_store.py
Sesiones de proyecto del frontend: crear, guardar, cargar, listar.
Extraído de db.py (que vuelve a ser solo infraestructura SQLite).

Nota: `_guardar_upload_si_cambia` vive en app_v2.py porque usa
st.session_state (frontend).

Almacenamiento:
- Si TURSO_DATABASE_URL y TURSO_AUTH_TOKEN están configurados: usa Turso (primario) + R2 (backup)
- Si solo R2_* están configurados: usa R2 (legacy)
- Si ninguno: usa filesystem local
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import storage as _store

from constants import (
    ESTILOS_CATALOGO_PATH,
    PASOS_IDS,
    VIDEO_EXTENSIONS,
    get_db_path,
    get_input_videos_dir,
    get_sessions_dir,
)
from pipeline_utils import paso_desbloqueado, validar_paso_completo

# Detectar si Turso está configurado
_USE_TURSO = bool(os.getenv("TURSO_DATABASE_URL") and os.getenv("TURSO_AUTH_TOKEN"))


def _invalidar_cache_listado() -> None:
    """Invalida el caché de _listar_sesiones_cacheado si está cargado."""
    try:
        import sys
        if "app_v2" in sys.modules:
            app = sys.modules["app_v2"]
            if hasattr(app, "_listar_sesiones_cacheado"):
                app._listar_sesiones_cacheado.clear()
    except Exception:
        pass  # en tests o si cache no existe, seguir normalmente


def crear_proyecto_nuevo(session_id: Optional[str] = None) -> dict[str, Any]:
    """Inicializa el diccionario global `proyecto` conforme al SPEC UI V2."""
    ahora = datetime.now().isoformat(timespec="seconds")
    return {
        "session_id": session_id or uuid.uuid4().hex[:12],
        "modo": None,
        "idea_inicial": "",
        "video_referencia": None,
        "idioma": "es-419",
        "duracion_modo": "largo",
        "duracion_s": 72,
        "estilo_id": None,
        "estilo_custom_imagen": None,
        "estilo_custom_notas": "",
        "estilo_data": None,
        "run_id": None,
        "motor": "ollama",
        "paso_actual": "inicio",
        "pasos_completos": [],
        "ficha_maestra": None,
        "versiones_generadas": [],
        "excluded_angles": [],
        "version_elegida": None,
        "tesis_editada": "",
        "l7a_titulos": {},
        "breakdown": None,
        "breakdown_editado": False,
        "personajes_borrador": [],
        "personajes_completos": [],
        "personajes_editados": False,
        "nota_coherencia_grupal": "",
        "escenarios_borrador": [],
        "escenarios": [],
        "planos_con_prompts": [],
        "titulo_elegido": "",
        "descripcion_portada": "",
        "hashtags": [],
        "created_at": ahora,
        "updated_at": ahora,
    }


def _guardar_sesion_sqlite(proyecto: dict[str, Any], db_path: Path) -> None:
    """Sincroniza la sesión con la tabla `sesiones_proyecto` en SQLite."""
    if not db_path.parent.exists():
        return
    try:
        conn = sqlite3.connect(str(db_path), timeout=5.0)
        try:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS sesiones_proyecto (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL UNIQUE,
                        modo TEXT,
                        estilo_id TEXT,
                        run_id TEXT,
                        motor TEXT DEFAULT 'ollama',
                        paso_actual TEXT DEFAULT 'inicio',
                        estado_json TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                estado_json = json.dumps(proyecto, ensure_ascii=False)
                conn.execute(
                    """
                    INSERT INTO sesiones_proyecto
                        (session_id, modo, estilo_id, run_id, motor, paso_actual, estado_json, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
                    ON CONFLICT(session_id) DO UPDATE SET
                        modo = excluded.modo,
                        estilo_id = excluded.estilo_id,
                        run_id = excluded.run_id,
                        motor = excluded.motor,
                        paso_actual = excluded.paso_actual,
                        estado_json = excluded.estado_json,
                        updated_at = datetime('now')
                    """,
                    (
                        proyecto["session_id"],
                        proyecto.get("modo"),
                        proyecto.get("estilo_id"),
                        proyecto.get("run_id"),
                        proyecto.get("motor") or "ollama",
                        proyecto.get("paso_actual") or "inicio",
                        estado_json,
                    ),
                )
        finally:
            conn.close()
    except sqlite3.Error:
        pass


_UNSET: object = object()


def rellenar_nombre_desde_breakdown(proyecto: dict[str, Any]) -> None:
    """Copia tesis_central al nombre_proyecto si aún no tiene nombre.

    Llamar justo antes de marcar el paso 'desglose' como completo.
    No sobreescribe un nombre que el usuario ya haya puesto.
    """
    if proyecto.get("nombre_proyecto"):
        return  # el usuario ya puso un nombre, no tocar
    bd = proyecto.get("breakdown") or {}
    tesis = str(bd.get("tesis_central") or "").strip()
    if not tesis:
        tesis = str(proyecto.get("tesis_editada") or "").strip()
    if tesis:
        proyecto["nombre_proyecto"] = tesis[:80]  # máx 80 chars para el label


def guardar_sesion_proyecto(
    proyecto: dict[str, Any],
    sessions_dir: Optional[Path] = None,
    db_path: Any = _UNSET,
) -> Path:
    """Serializa `proyecto` a storage.

    Estrategia:
    - Si Turso configurado: usa session_store_turso (Turso primario + R2 backup)
    - Si solo R2 configurado: usa R2 (legacy)
    - Si ninguno: usa filesystem local

    db_path:
      - omitido   → resuelve get_db_path() y guarda en SQLite
      - None      → omite SQLite (útil en tests)
      - Path      → usa esa ruta explícita
    
    Invalida el caché de _listar_sesiones_cacheado si está cargado.
    """
    # Si Turso está configurado, delegar a session_store_turso
    if _USE_TURSO:
        from session_store_turso import guardar_sesion_proyecto as _guardar_turso
        _guardar_turso(proyecto)
        _invalidar_cache_listado()
        # Devolver path virtual
        sid = re.sub(r"[^A-Za-z0-9_-]", "_", str(proyecto.get("session_id") or "default"))
        return Path(f"turso://sessions/{sid}")
    
    # Legacy: R2 o local
    _invalidar_cache_listado()
    
    sessions_dir = sessions_dir or get_sessions_dir()
    if db_path is _UNSET:
        db_path = get_db_path()
    proyecto["updated_at"] = datetime.now().isoformat(timespec="seconds")
    sid = re.sub(r"[^A-Za-z0-9_-]", "_", str(proyecto.get("session_id") or "default"))
    key = f"sessions/{sid}.json"
    try:
        texto = json.dumps(proyecto, indent=2, ensure_ascii=False)
    except ValueError:
        # Romper ciclos accidentales (ej. breakdown['partes'] apuntando al propio breakdown)
        def _romper_ciclos(obj: Any, activos: set[int]) -> Any:
            oid = id(obj)
            if isinstance(obj, dict):
                if oid in activos:
                    return None
                activos.add(oid)
                res: dict[str, Any] = {}
                for k, v in obj.items():
                    if k == "partes" and isinstance(v, list):
                        limpia = []
                        for el in v:
                            if el is obj:
                                el = {ek: ev for ek, ev in el.items() if ek not in ("partes", "num_partes", "parte_activa")}
                            limpia.append(_romper_ciclos(el, activos))
                        res[k] = limpia
                    else:
                        res[k] = _romper_ciclos(v, activos)
                activos.remove(oid)
                return res
            if isinstance(obj, list):
                if oid in activos:
                    return []
                activos.add(oid)
                res = [_romper_ciclos(x, activos) for x in obj]
                activos.remove(oid)
                return res
            return obj

        texto = json.dumps(_romper_ciclos(proyecto, set()), indent=2, ensure_ascii=False)

    if _store.is_cloud_mode():
        # Guardar en R2 con fallback a local si falla la red
        try:
            _store.write_text(key, texto)
        except Exception as _exc:
            import warnings
            warnings.warn(
                f"R2 no disponible ({_exc}). Guardando sesión localmente como respaldo.",
                RuntimeWarning,
                stacklevel=2,
            )
            sessions_dir.mkdir(parents=True, exist_ok=True)
            destino = sessions_dir / f"{sid}.json"
            temporal = sessions_dir / f"{sid}.json.tmp"
            temporal.write_text(texto, encoding="utf-8")
            os.replace(temporal, destino)
    else:
        # Guardar local (escritura atómica)
        sessions_dir.mkdir(parents=True, exist_ok=True)
        destino = sessions_dir / f"{sid}.json"
        temporal = sessions_dir / f"{sid}.json.tmp"
        temporal.write_text(texto, encoding="utf-8")
        os.replace(temporal, destino)

    if db_path is not None:
        _guardar_sesion_sqlite(proyecto, db_path)
    # Devuelve el path local si existe, o un path virtual con la key
    if not _store.is_cloud_mode():
        return sessions_dir / f"{sid}.json"
    return Path(key)


def cargar_sesion_proyecto(
    session_id: str,
    sessions_dir: Optional[Path] = None,
) -> Optional[dict[str, Any]]:
    """Carga la sesión.
    
    Estrategia:
    - Si Turso configurado: usa session_store_turso (Turso con fallback a R2)
    - Si solo R2 configurado: usa R2 (legacy)
    - Si ninguno: usa filesystem local
    """
    # Si Turso está configurado, delegar a session_store_turso
    if _USE_TURSO:
        from session_store_turso import cargar_sesion_proyecto as _cargar_turso
        return _cargar_turso(session_id)
    sid = re.sub(r"[^A-Za-z0-9_-]", "_", str(session_id))
    key = f"sessions/{sid}.json"

    if _store.is_cloud_mode():
        texto = _store.read_text(key)
        if texto is None:
            return None
        try:
            datos = json.loads(texto)
        except (OSError, json.JSONDecodeError):
            return None
    else:
        sessions_dir = sessions_dir or get_sessions_dir()
        ruta = sessions_dir / f"{sid}.json"
        if not ruta.is_file():
            return None
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    if not isinstance(datos, dict):
        return None
    base = crear_proyecto_nuevo(session_id=str(datos.get("session_id") or session_id))
    base.update(datos)
    return base


def listar_sesiones_guardadas(sessions_dir: Optional[Path] = None) -> list[dict[str, Any]]:
    """Lista sesiones.
    
    Estrategia:
    - Si Turso configurado: usa session_store_turso (Turso con fallback a R2)
    - Si solo R2 configurado: usa R2 (legacy)
    - Si ninguno: usa filesystem local
    """
    # Si Turso está configurado, delegar a session_store_turso
    if _USE_TURSO:
        from session_store_turso import listar_sesiones_guardadas as _listar_turso
        return _listar_turso()
    sesiones: list[dict[str, Any]] = []
    sesiones: list[dict[str, Any]] = []

    if _store.is_cloud_mode():
        keys = [k for k in _store.list_files("sessions/") if k.endswith(".json") and not k.endswith(".json.tmp")]
        if len(keys) > 1:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=8) as pool:
                textos = list(pool.map(_store.read_text, keys))
        else:
            textos = [_store.read_text(k) for k in keys]
        for texto in textos:
            if not texto:
                continue
            try:
                datos = json.loads(texto)
                if isinstance(datos, dict) and datos.get("session_id"):
                    sesiones.append({
                        "session_id": str(datos["session_id"]),
                        "nombre_proyecto": str(datos.get("nombre_proyecto") or ""),
                        "modo": datos.get("modo") or "sin modo",
                        "estilo_id": datos.get("estilo_id") or "sin estilo",
                        "paso_actual": datos.get("paso_actual") or "inicio",
                        "updated_at": str(datos.get("updated_at") or ""),
                    })
            except (OSError, json.JSONDecodeError):
                continue
    else:
        sessions_dir = sessions_dir or get_sessions_dir()
        if not sessions_dir.is_dir():
            return []
        for archivo in sessions_dir.glob("*.json"):
            try:
                datos = json.loads(archivo.read_text(encoding="utf-8"))
                if isinstance(datos, dict) and datos.get("session_id"):
                    sesiones.append({
                        "session_id": str(datos["session_id"]),
                        "nombre_proyecto": str(datos.get("nombre_proyecto") or ""),
                        "modo": datos.get("modo") or "sin modo",
                        "estilo_id": datos.get("estilo_id") or "sin estilo",
                        "paso_actual": datos.get("paso_actual") or "inicio",
                        "updated_at": str(datos.get("updated_at") or ""),
                    })
            except (OSError, json.JSONDecodeError):
                continue

    sesiones.sort(key=lambda item: item["updated_at"], reverse=True)
    return sesiones


def _sincronizar_pasos_completos(proyecto: dict[str, Any]) -> None:
    """Recalcula la consistencia de `pasos_completos` según los datos vigentes."""
    completos = set(proyecto.get("pasos_completos") or [])
    validados = [
        pid
        for pid in PASOS_IDS
        if pid in completos and validar_paso_completo(proyecto, pid)
    ]
    proyecto["pasos_completos"] = validados
    actual = proyecto.get("paso_actual") or "inicio"
    if actual not in PASOS_IDS or not paso_desbloqueado(proyecto, actual):
        proyecto["paso_actual"] = "inicio"
        for pid in PASOS_IDS:
            if paso_desbloqueado(proyecto, pid):
                proyecto["paso_actual"] = pid


def cargar_catalogo_estilos(catalogo_path: Path = ESTILOS_CATALOGO_PATH) -> list[dict[str, Any]]:
    """Lee `data/estilos_catalogo.json` en UTF-8."""
    if not catalogo_path.is_file():
        return []
    raw = json.loads(catalogo_path.read_text(encoding="utf-8"))
    return raw if isinstance(raw, list) else []


def guardar_archivo_subido(
    nombre_archivo: str,
    contenido: bytes,
    destino_dir: Path,
) -> Path:
    """Guarda los bytes en disco Y en R2 si está en modo nube.
    Devuelve siempre el path local (para compatibilidad con FFmpeg y preprocessor).
    """
    destino_dir.mkdir(parents=True, exist_ok=True)
    nombre_limpio = Path(nombre_archivo).name
    ruta_destino = destino_dir / nombre_limpio
    ruta_destino.write_bytes(contenido)

    # Subir también a R2 si está en modo nube
    if _store.is_cloud_mode():
        try:
            # Calcula el prefijo relativo a data/ para construir la key
            root = ruta_destino.resolve()
            try:
                data_root = get_input_videos_dir().parent  # data/
                key = "input_videos/" + nombre_limpio
            except Exception:
                key = "input_videos/" + nombre_limpio
            import mimetypes as _mt
            ct, _ = _mt.guess_type(nombre_limpio)
            _store.write_file(key, contenido, ct or "application/octet-stream")
        except Exception:
            pass  # El archivo local ya está guardado; R2 es best-effort aquí

    return ruta_destino


def listar_videos_disponibles(videos_dir: Optional[Path] = None) -> list[Path]:
    """Devuelve los videos disponibles: combina disco local y R2."""
    videos_dir = videos_dir or get_input_videos_dir()

    # Siempre recoger los locales
    locales: list[Path] = []
    if videos_dir.is_dir():
        locales = [
            p for p in videos_dir.iterdir()
            if p.is_file() and p.suffix.lower().lstrip(".") in VIDEO_EXTENSIONS
        ]

    if not _store.is_cloud_mode():
        locales.sort(key=lambda p: p.name.lower())
        return locales

    # En modo nube: listar R2 y añadir los que no existen localmente
    try:
        keys = _store.list_files("input_videos/")
        nombres_locales = {p.name for p in locales}
        for key in keys:
            nombre = Path(key).name
            if nombre.lower().split(".")[-1] in VIDEO_EXTENSIONS and nombre not in nombres_locales:
                # Path virtual -- local_path() lo descargará cuando sea necesario
                locales.append(videos_dir / nombre)
    except Exception:
        pass

    locales.sort(key=lambda p: p.name.lower())
    return locales
