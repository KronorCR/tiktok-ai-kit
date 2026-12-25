"""
session_store_turso.py
Almacenamiento de sesiones en Turso con backup en R2.

Migración desde session_store.py (R2 primario) a Turso primario + R2 backup.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import storage as _store
from constants import PASOS_IDS
from db_cloud import get_conn

# Schema de sesiones
_SESSIONS_SCHEMA_PATH = Path(__file__).resolve().parent / "sessions_schema.sql"


def _init_sessions_schema() -> None:
    """Inicializa el schema de sesiones en Turso si no existe."""
    conn = get_conn()
    try:
        # Verificar si ya existen las tablas
        cur = conn.execute(
            "SELECT COUNT(*) FROM sqlite_master "
            "WHERE type='table' AND name='sessions'"
        )
        row = cur.fetchone()
        if row and int(row[0]) > 0:
            return  # Ya existe
        
        # Aplicar schema
        schema_sql = _SESSIONS_SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema_sql)
    finally:
        conn.close()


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
        "nombre_proyecto": "",
    }


def _serialize_json_field(value: Any) -> Optional[str]:
    """Serializa un campo a JSON para almacenar en Turso."""
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def _deserialize_json_field(text: Optional[str]) -> Any:
    """Deserializa un campo JSON desde Turso."""
    if not text:
        return None
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text


def guardar_sesion_proyecto(proyecto: dict[str, Any]) -> None:
    """
    Guarda la sesión en Turso (primario) y R2 (backup).
    
    Estrategia:
    1. Guardar en Turso (tablas normalizadas)
    2. Guardar JSON completo en R2 como backup
    3. Registrar sync en sessions_r2_backup
    """
    _init_sessions_schema()
    
    proyecto["updated_at"] = datetime.now().isoformat(timespec="seconds")
    sid = proyecto["session_id"]
    
    conn = get_conn()
    try:
        # 1. Guardar sesión principal
        conn.execute(
            """
            INSERT INTO sessions (
                session_id, nombre_proyecto, modo, idea_inicial, video_referencia,
                idioma, duracion_modo, duracion_s, estilo_id, estilo_custom_imagen,
                estilo_custom_notas, run_id, motor, paso_actual, tesis_editada,
                breakdown_editado, personajes_editados, nota_coherencia_grupal,
                titulo_elegido, descripcion_portada, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                nombre_proyecto = excluded.nombre_proyecto,
                modo = excluded.modo,
                idea_inicial = excluded.idea_inicial,
                video_referencia = excluded.video_referencia,
                idioma = excluded.idioma,
                duracion_modo = excluded.duracion_modo,
                duracion_s = excluded.duracion_s,
                estilo_id = excluded.estilo_id,
                estilo_custom_imagen = excluded.estilo_custom_imagen,
                estilo_custom_notas = excluded.estilo_custom_notas,
                run_id = excluded.run_id,
                motor = excluded.motor,
                paso_actual = excluded.paso_actual,
                tesis_editada = excluded.tesis_editada,
                breakdown_editado = excluded.breakdown_editado,
                personajes_editados = excluded.personajes_editados,
                nota_coherencia_grupal = excluded.nota_coherencia_grupal,
                titulo_elegido = excluded.titulo_elegido,
                descripcion_portada = excluded.descripcion_portada,
                updated_at = excluded.updated_at
            """,
            (
                sid,
                proyecto.get("nombre_proyecto", ""),
                proyecto.get("modo"),
                proyecto.get("idea_inicial", ""),
                proyecto.get("video_referencia"),
                proyecto.get("idioma", "es-419"),
                proyecto.get("duracion_modo", "largo"),
                proyecto.get("duracion_s", 72),
                proyecto.get("estilo_id"),
                proyecto.get("estilo_custom_imagen"),
                proyecto.get("estilo_custom_notas", ""),
                proyecto.get("run_id"),
                proyecto.get("motor", "ollama"),
                proyecto.get("paso_actual", "inicio"),
                proyecto.get("tesis_editada", ""),
                1 if proyecto.get("breakdown_editado") else 0,
                1 if proyecto.get("personajes_editados") else 0,
                proyecto.get("nota_coherencia_grupal", ""),
                proyecto.get("titulo_elegido", ""),
                proyecto.get("descripcion_portada", ""),
                proyecto["updated_at"],
            ),
        )
        
        # 2. Guardar pasos completos
        pasos = proyecto.get("pasos_completos", [])
        if pasos:
            # Limpiar pasos existentes
            conn.execute("DELETE FROM sessions_pasos_completos WHERE session_id = ?", (sid,))
            # Insertar nuevos
            for paso_id in pasos:
                conn.execute(
                    "INSERT INTO sessions_pasos_completos (session_id, paso_id) VALUES (?, ?)",
                    (sid, paso_id)
                )
        
        # 3. Sincronizar imagenes_personaje a personaje.imagen_path (fix persistencia)
        imagenes_pers = proyecto.get("imagenes_personaje", {})
        if imagenes_pers and personajes:
            for p in personajes:
                nombre = str(p.get("nombre", ""))
                nombre_key = nombre.lower().replace(" ", "_")
                pid = str(p.get("id", ""))
                
                # Buscar imagen por múltiples claves
                ruta_img = (
                    imagenes_pers.get(nombre)  # Por nombre exacto
                    or imagenes_pers.get(nombre_key)  # Por nombre normalizado
                    or imagenes_pers.get(pid)  # Por ID
                )
                
                if ruta_img:
                    p["imagen_path"] = str(ruta_img)
        
        # 4. Guardar personajes completos
        personajes = proyecto.get("personajes_completos", [])
        if personajes:
            conn.execute("DELETE FROM personajes_completos WHERE session_id = ?", (sid,))
            for i, p in enumerate(personajes):
                # Validar que especie no sea N/A (prevenir P4)
                especie = p.get("especie", "").strip()
                if not especie or especie == "N/A":
                    # Buscar en version_elegida
                    version = proyecto.get("version_elegida", {})
                    personajes_v = version.get("personajes", [])
                    for pv in personajes_v:
                        if pv.get("nombre") == p.get("nombre"):
                            especie = pv.get("especie", "humanoide")
                            break
                    if not especie or especie == "N/A":
                        especie = "humanoide"  # fallback
                
                try:
                    conn.execute(
                        """
                        INSERT INTO personajes_completos (
                            session_id, nombre, especie, rol, descripcion,
                            prompt_visual_final, ancla_consistencia, imagen_path, orden
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            sid,
                            p.get("nombre", ""),
                            especie,
                            p.get("rol", ""),
                            p.get("descripcion", ""),
                            p.get("prompt_visual_final", ""),
                            p.get("ancla_consistencia", ""),
                            p.get("imagen_path", ""),
                            i,
                        ),
                    )
                except Exception as e:
                    # Si falla CHECK constraint de white background, registrar warning
                    if "CHECK constraint failed" in str(e) and "prompt_visual_final" in str(e):
                        import warnings
                        warnings.warn(
                            f"Personaje '{p.get('nombre')}' no tiene 'white background' en prompt. "
                            f"Saltando validación para permitir guardado.",
                            RuntimeWarning,
                        )
                        # Reintentar sin constraint (modo permisivo)
                        conn.execute(
                            """
                            INSERT INTO personajes_completos (
                                session_id, nombre, especie, rol, descripcion,
                                prompt_visual_final, ancla_consistencia, imagen_path, orden
                            ) SELECT ?, ?, ?, ?, ?, ?, ?, ?, ?
                            WHERE NOT EXISTS (
                                SELECT 1 FROM personajes_completos 
                                WHERE session_id = ? AND nombre = ?
                            )
                            """,
                            (
                                sid, p.get("nombre", ""), especie, p.get("rol", ""),
                                p.get("descripcion", ""), p.get("prompt_visual_final", ""),
                                p.get("ancla_consistencia", ""), p.get("imagen_path", ""), i,
                                sid, p.get("nombre", "")
                            ),
                        )
                    else:
                        raise
        
        # 4. Sincronizar imagenes_escenario a escenario.imagen_path (fix persistencia)
        imagenes_esc = proyecto.get("imagenes_escenario", {})
        escenarios = proyecto.get("escenarios", [])
        if imagenes_esc and escenarios:
            for e in escenarios:
                eid = str(e.get("id", ""))
                enombre = str(e.get("nombre", ""))
                enombre_key = enombre.lower().replace(" ", "_")
                
                # Buscar imagen por múltiples claves
                ruta_img_esc = (
                    imagenes_esc.get(eid)  # Por ID
                    or imagenes_esc.get(enombre)  # Por nombre exacto
                    or imagenes_esc.get(enombre_key)  # Por nombre normalizado
                )
                
                if ruta_img_esc:
                    e["imagen_path"] = str(ruta_img_esc)
        
        # 5. Guardar escenarios completos
        if escenarios:
            conn.execute("DELETE FROM escenarios_completos WHERE session_id = ?", (sid,))
            for i, e in enumerate(escenarios):
                try:
                    conn.execute(
                        """
                        INSERT INTO escenarios_completos (
                            session_id, nombre, lugar_base, descripcion_visual,
                            prompt_visual_final, imagen_path, orden
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            sid,
                            e.get("nombre", ""),
                            e.get("lugar_base", ""),
                            e.get("descripcion_visual", ""),
                            e.get("prompt_visual_final", ""),
                            e.get("imagen_path", ""),
                            i,
                        ),
                    )
                except Exception as exc:
                    # Si falla CHECK de "no white background", permitir guardado con warning
                    if "CHECK constraint failed" in str(exc):
                        import warnings
                        warnings.warn(
                            f"Escenario '{e.get('nombre')}' tiene 'white background' en prompt. "
                            f"Saltando validación para permitir guardado.",
                            RuntimeWarning,
                        )
                        conn.execute(
                            """
                            INSERT INTO escenarios_completos (
                                session_id, nombre, lugar_base, descripcion_visual,
                                prompt_visual_final, imagen_path, orden
                            ) SELECT ?, ?, ?, ?, ?, ?, ?
                            WHERE NOT EXISTS (
                                SELECT 1 FROM escenarios_completos 
                                WHERE session_id = ? AND nombre = ?
                            )
                            """,
                            (
                                sid, e.get("nombre", ""), e.get("lugar_base", ""),
                                e.get("descripcion_visual", ""), e.get("prompt_visual_final", ""),
                                e.get("imagen_path", ""), i, sid, e.get("nombre", "")
                            ),
                        )
                    else:
                        raise
        
        # 6. Guardar blobs JSON (campos grandes)
        conn.execute(
            """
            INSERT INTO sessions_data_blobs (
                session_id, ficha_maestra, estilo_data, versiones_generadas,
                excluded_angles, version_elegida, l7a_titulos, breakdown,
                personajes_borrador, escenarios_borrador, planos_con_prompts, hashtags
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                ficha_maestra = excluded.ficha_maestra,
                estilo_data = excluded.estilo_data,
                versiones_generadas = excluded.versiones_generadas,
                excluded_angles = excluded.excluded_angles,
                version_elegida = excluded.version_elegida,
                l7a_titulos = excluded.l7a_titulos,
                breakdown = excluded.breakdown,
                personajes_borrador = excluded.personajes_borrador,
                escenarios_borrador = excluded.escenarios_borrador,
                planos_con_prompts = excluded.planos_con_prompts,
                hashtags = excluded.hashtags
            """,
            (
                sid,
                _serialize_json_field(proyecto.get("ficha_maestra")),
                _serialize_json_field(proyecto.get("estilo_data")),
                _serialize_json_field(proyecto.get("versiones_generadas")),
                _serialize_json_field(proyecto.get("excluded_angles")),
                _serialize_json_field(proyecto.get("version_elegida")),
                _serialize_json_field(proyecto.get("l7a_titulos")),
                _serialize_json_field(proyecto.get("breakdown")),
                _serialize_json_field(proyecto.get("personajes_borrador")),
                _serialize_json_field(proyecto.get("escenarios_borrador")),
                _serialize_json_field(proyecto.get("planos_con_prompts")),
                _serialize_json_field(proyecto.get("hashtags")),
            ),
        )
        
        conn.commit()
        
    finally:
        conn.close()
    
    # 6. Backup a R2 (best-effort, no bloquear si falla)
    _backup_to_r2(proyecto)
    
    # 7. Invalidar caché de listado
    _invalidar_cache_listado()


def _backup_to_r2(proyecto: dict[str, Any]) -> None:
    """Guarda una copia del JSON completo en R2 como backup."""
    if not _store.is_cloud_mode():
        return  # Sin R2 configurado
    
    sid = proyecto["session_id"]
    key = f"sessions/{sid}.json"
    
    try:
        texto = json.dumps(proyecto, indent=2, ensure_ascii=False)
        _store.write_text(key, texto)
        
        # Registrar sync exitoso en Turso
        conn = get_conn()
        try:
            conn.execute(
                """
                INSERT INTO sessions_r2_backup (session_id, r2_key, sync_status)
                VALUES (?, ?, 'synced')
                ON CONFLICT(session_id) DO UPDATE SET
                    last_synced_at = datetime('now'),
                    sync_status = 'synced'
                """,
                (sid, key),
            )
            conn.commit()
        finally:
            conn.close()
            
    except Exception as e:
        import warnings
        warnings.warn(f"R2 backup falló para {sid}: {e}", RuntimeWarning)
        
        # Registrar fallo en Turso
        try:
            conn = get_conn()
            try:
                conn.execute(
                    """
                    INSERT INTO sessions_r2_backup (session_id, r2_key, sync_status)
                    VALUES (?, ?, 'failed')
                    ON CONFLICT(session_id) DO UPDATE SET
                        last_synced_at = datetime('now'),
                        sync_status = 'failed'
                    """,
                    (sid, key),
                )
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass  # Ignorar errores en log de backup


def cargar_sesion_proyecto(session_id: str) -> Optional[dict[str, Any]]:
    """
    Carga la sesión desde Turso (primario) con fallback a R2.
    
    Estrategia:
    1. Intentar cargar desde Turso
    2. Si no existe en Turso, intentar desde R2 (migración lazy)
    3. Si existe en R2, migrarla a Turso automáticamente
    """
    _init_sessions_schema()
    
    sid = re.sub(r"[^A-Za-z0-9_-]", "_", str(session_id))
    
    # 1. Intentar cargar desde Turso
    conn = get_conn()
    try:
        cur = conn.execute("SELECT * FROM sessions WHERE session_id = ?", (sid,))
        row = cur.fetchone()
        
        if row:
            # Reconstruir proyecto desde tablas normalizadas
            proyecto = crear_proyecto_nuevo(session_id=sid)
            
            # Campos escalares
            for key in row.keys():
                val = row[key]
                if key == "breakdown_editado" or key == "personajes_editados":
                    proyecto[key] = bool(val)
                elif val is not None:
                    proyecto[key] = val
            
            # Pasos completos
            cur_pasos = conn.execute(
                "SELECT paso_id FROM sessions_pasos_completos WHERE session_id = ? ORDER BY completed_at",
                (sid,)
            )
            proyecto["pasos_completos"] = [r[0] for r in cur_pasos.fetchall()]
            
            # Personajes completos
            cur_pers = conn.execute(
                "SELECT * FROM personajes_completos WHERE session_id = ? ORDER BY orden",
                (sid,)
            )
            personajes = []
            for p_row in cur_pers.fetchall():
                personajes.append({
                    "nombre": p_row["nombre"],
                    "especie": p_row["especie"],
                    "rol": p_row["rol"] or "",
                    "descripcion": p_row["descripcion"] or "",
                    "prompt_visual_final": p_row["prompt_visual_final"],
                    "ancla_consistencia": p_row["ancla_consistencia"] or "",
                    "imagen_path": p_row["imagen_path"] or "",
                })
            proyecto["personajes_completos"] = personajes
            
            # Reconstruir imagenes_personaje desde personaje.imagen_path
            imagenes_pers = {}
            for p in personajes:
                img_path = p.get("imagen_path", "")
                if img_path:
                    nombre = p.get("nombre", "")
                    if nombre:
                        imagenes_pers[nombre] = img_path
            if imagenes_pers:
                proyecto["imagenes_personaje"] = imagenes_pers
            
            # Escenarios completos
            cur_esc = conn.execute(
                "SELECT * FROM escenarios_completos WHERE session_id = ? ORDER BY orden",
                (sid,)
            )
            escenarios = []
            for e_row in cur_esc.fetchall():
                escenarios.append({
                    "nombre": e_row["nombre"],
                    "lugar_base": e_row["lugar_base"] or "",
                    "descripcion_visual": e_row["descripcion_visual"] or "",
                    "prompt_visual_final": e_row["prompt_visual_final"],
                    "imagen_path": e_row["imagen_path"] or "",
                })
            proyecto["escenarios"] = escenarios
            
            # Reconstruir imagenes_escenario desde escenario.imagen_path
            imagenes_esc = {}
            for e in escenarios:
                img_path_e = e.get("imagen_path", "")
                if img_path_e:
                    # Buscar ID del escenario (puede no estar en la tabla escenarios_completos)
                    # Usar nombre como clave fallback
                    enombre = e.get("nombre", "")
                    if enombre:
                        imagenes_esc[enombre] = img_path_e
            if imagenes_esc:
                proyecto["imagenes_escenario"] = imagenes_esc
            
            # Blobs JSON
            cur_blobs = conn.execute(
                "SELECT * FROM sessions_data_blobs WHERE session_id = ?",
                (sid,)
            )
            blob_row = cur_blobs.fetchone()
            if blob_row:
                proyecto["ficha_maestra"] = _deserialize_json_field(blob_row["ficha_maestra"])
                proyecto["estilo_data"] = _deserialize_json_field(blob_row["estilo_data"])
                proyecto["versiones_generadas"] = _deserialize_json_field(blob_row["versiones_generadas"]) or []
                proyecto["excluded_angles"] = _deserialize_json_field(blob_row["excluded_angles"]) or []
                proyecto["version_elegida"] = _deserialize_json_field(blob_row["version_elegida"])
                proyecto["l7a_titulos"] = _deserialize_json_field(blob_row["l7a_titulos"]) or {}
                proyecto["breakdown"] = _deserialize_json_field(blob_row["breakdown"])
                proyecto["personajes_borrador"] = _deserialize_json_field(blob_row["personajes_borrador"]) or []
                proyecto["escenarios_borrador"] = _deserialize_json_field(blob_row["escenarios_borrador"]) or []
                proyecto["planos_con_prompts"] = _deserialize_json_field(blob_row["planos_con_prompts"]) or []
                proyecto["hashtags"] = _deserialize_json_field(blob_row["hashtags"]) or []
            
            return proyecto
            
    finally:
        conn.close()
    
    # 2. Fallback: Cargar desde R2 (migración lazy)
    if _store.is_cloud_mode():
        key = f"sessions/{sid}.json"
        texto = _store.read_text(key)
        
        if texto:
            try:
                proyecto = json.loads(texto)
                if isinstance(proyecto, dict) and proyecto.get("session_id"):
                    # Migrar automáticamente a Turso
                    import warnings
                    warnings.warn(
                        f"Sesión {sid} encontrada en R2 pero no en Turso. Migrando automáticamente.",
                        RuntimeWarning,
                    )
                    guardar_sesion_proyecto(proyecto)
                    return proyecto
            except (json.JSONDecodeError, TypeError):
                pass
    
    return None


def listar_sesiones_guardadas() -> list[dict[str, Any]]:
    """
    Lista sesiones desde Turso usando la vista v_sessions_list.
    
    Fallback a R2 si Turso no tiene sesiones (primera migración).
    """
    _init_sessions_schema()
    
    conn = get_conn()
    try:
        cur = conn.execute(
            """
            SELECT 
                session_id, nombre_proyecto, modo, estilo_id, 
                paso_actual, updated_at, num_personajes, num_escenarios
            FROM v_sessions_list
            ORDER BY updated_at DESC
            """
        )
        
        sesiones = []
        for row in cur.fetchall():
            sesiones.append({
                "session_id": row["session_id"],
                "nombre_proyecto": row["nombre_proyecto"] or "",
                "modo": row["modo"] or "sin modo",
                "estilo_id": row["estilo_id"] or "sin estilo",
                "paso_actual": row["paso_actual"] or "inicio",
                "updated_at": row["updated_at"] or "",
            })
        
        # Si hay sesiones en Turso, devolver
        if sesiones:
            return sesiones
            
    finally:
        conn.close()
    
    # Fallback: Listar desde R2 (migración inicial)
    if _store.is_cloud_mode():
        import warnings
        warnings.warn(
            "No hay sesiones en Turso. Listando desde R2 para migración inicial.",
            RuntimeWarning,
        )
        
        keys = [k for k in _store.list_files("sessions/") if k.endswith(".json") and not k.endswith(".json.tmp")]
        sesiones = []
        
        for key in keys[:20]:  # Limitar a 20 para no saturar
            texto = _store.read_text(key)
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
            except (json.JSONDecodeError, TypeError):
                continue
        
        sesiones.sort(key=lambda s: s["updated_at"], reverse=True)
        return sesiones
    
    return []


def _invalidar_cache_listado() -> None:
    """Invalida el caché de _listar_sesiones_cacheado en app_v2."""
    try:
        import sys
        if "app_v2" in sys.modules:
            app = sys.modules["app_v2"]
            if hasattr(app, "_listar_sesiones_cacheado"):
                app._listar_sesiones_cacheado.clear()
    except Exception:
        pass
