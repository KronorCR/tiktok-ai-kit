"""
app.py -- Interfaz Streamlit para TikTok AI Kit.

Permite subir un vídeo, configurar parámetros del guion, lanzar el pipeline
vía subprocess (src/main.py), visualizar resultados desde SQLite y checkpoints
JSON, revisar el historial de corridas e ingestar CSVs al RAG.

Ejecución:
    cd C:\\ProyectoTikTok && .\\.venv\\Scripts\\streamlit run src\\app.py
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

import streamlit as st

# ---------------------------------------------------------------------------
# Rutas y constantes (sin importar módulos internos de src/)
# ---------------------------------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
INPUT_VIDEOS_DIR = DATA_DIR / "input_videos"
DB_PATH = DATA_DIR / "db" / "viral.db"
CHECKPOINTS_DIR = DATA_DIR / "checkpoints"
GUIONES_VIRALES_DIR = DATA_DIR / "guiones_virales"
MAIN_SCRIPT = ROOT_DIR / "src" / "main.py"

VIDEO_EXTENSIONS = ["mp4", "mov", "webm"]
ESTILOS = (
    "TUTORIAL",
    "HISTORIA",
    "LISTA",
    "REACCION",
    "DRAMA",
    "EDUCATIVO",
    "COMEDIA",
)
PLAN_OPCIONES = {
    "B1": "B1 (rápido)",
    "A": "A (máxima calidad)",
}
DURACION_MIN_S = 45
DURACION_MAX_S = 120
DURACION_DEFAULT_S = 72

_STEP_PROGRESS = {
    1: 0.15,
    2: 0.30,
    3: 0.45,
    4: 0.60,
    5: 0.70,
    6: 0.96,
}

_SUBSTAGE_INFO = {
    "L2": (0.78, "Generando esqueleto… (L2 ✓)"),
    "L3a": (0.84, "Personajes y utilería listos… (L3a ✓)"),
    "L6": (0.89, "Validación anti-clonación ok… (L6 ✓)"),
    "L7a": (0.93, "Títulos y portada generados… (L7a ✓)"),
}

_RE_STEP = re.compile(r"\[(\d+)/(\d+)\]\s*(.+)")
_RE_RUN_ID = re.compile(r"run_id=([A-Za-z0-9_-]+)")
_RE_SUBSTAGE = re.compile(r"\b(L2|L3a|L6|L7a)\s*[✓✅]")


# ---------------------------------------------------------------------------
# Funciones puras (parseo, rutas, comandos, lectura de BD y checkpoints)
# ---------------------------------------------------------------------------

def parsear_linea_pipeline(linea: str) -> dict[str, Any]:
    """
    Parsea una línea de stdout/stderr de `main.py run`.

    Devuelve un dict con:
      - step (int | None): número de paso [1..6] si aparece `[N/6]`
      - total_steps (int | None): total de pasos si aparece `[N/6]`
      - substage (str | None): L2, L3a, L6 o L7a si aparece `<etapa> ✓`
      - run_id (str | None): identificador extraído de `run_id=...`
      - completed (bool): True cuando aparece `✓ Kit generado`
      - error (bool): True cuando la línea inicia con `✗` o `ERR_`
      - progress (float | None): progreso normalizado en [0.0, 1.0]
      - message (str): texto legible para mostrar en el spinner/log
    """
    texto = linea.strip()
    resultado: dict[str, Any] = {
        "step": None,
        "total_steps": None,
        "substage": None,
        "run_id": None,
        "completed": False,
        "error": False,
        "progress": None,
        "message": texto,
    }
    if not texto:
        return resultado

    m_run = _RE_RUN_ID.search(texto)
    if m_run:
        resultado["run_id"] = m_run.group(1)

    if "Kit generado" in texto:
        resultado["step"] = 6
        resultado["total_steps"] = 6
        resultado["completed"] = True
        resultado["progress"] = 1.0
        resultado["message"] = "✓ Kit generado"
        return resultado

    if texto.startswith("✗") or texto.startswith("ERR_"):
        resultado["error"] = True
        resultado["message"] = texto
        return resultado

    m_step = _RE_STEP.search(texto)
    if m_step:
        paso = int(m_step.group(1))
        total = int(m_step.group(2))
        detalle = m_step.group(3).strip()
        resultado["step"] = paso
        resultado["total_steps"] = total
        resultado["progress"] = _STEP_PROGRESS.get(
            paso, min(max(paso / max(total, 1), 0.0), 0.99)
        )
        resultado["message"] = detalle
        return resultado

    m_sub = _RE_SUBSTAGE.search(texto)
    if m_sub:
        sub = m_sub.group(1)
        prog, msg = _SUBSTAGE_INFO[sub]
        resultado["step"] = 5
        resultado["total_steps"] = 6
        resultado["substage"] = sub
        resultado["progress"] = prog
        resultado["message"] = msg
        return resultado

    return resultado


def guardar_archivo_subido(
    nombre_archivo: str,
    contenido: bytes,
    destino_dir: Path,
) -> Path:
    """Guarda los bytes en `destino_dir` conservando el nombre base del archivo."""
    destino_dir.mkdir(parents=True, exist_ok=True)
    nombre_limpio = Path(nombre_archivo).name
    ruta_destino = destino_dir / nombre_limpio
    ruta_destino.write_bytes(contenido)
    return ruta_destino


def construir_comando_run(
    video_path: Path,
    duracion: int,
    estilo: str,
    plan: str,
    tesis: str = "",
    idioma: str = "es-419",
    python_exe: str = sys.executable,
    main_script: Path = MAIN_SCRIPT,
) -> list[str]:
    """Construye la lista de argumentos para invocar `src/main.py run`."""
    cmd = [
        python_exe,
        str(main_script),
        "run",
        str(video_path),
        "--duracion",
        str(duracion),
        "--estilo",
        estilo,
        "--plan",
        plan,
        "--idioma",
        idioma,
    ]
    tesis_limpia = tesis.strip()
    if tesis_limpia:
        cmd += ["--tesis", tesis_limpia]
    return cmd


def construir_comando_ingest(
    csv_path: Path,
    rebuild_chroma: bool = False,
    python_exe: str = sys.executable,
    main_script: Path = MAIN_SCRIPT,
) -> list[str]:
    """Construye la lista de argumentos para invocar `src/main.py ingest`."""
    cmd = [
        python_exe,
        str(main_script),
        "ingest",
        str(csv_path),
    ]
    if rebuild_chroma:
        cmd.append("--rebuild-chroma")
    return cmd


def _normalizar_personaje(raw: dict[str, Any]) -> dict[str, str]:
    """Normaliza los campos de un personaje (prioriza español y cae a inglés)."""
    return {
        "id_personaje": str(raw.get("id_personaje") or ""),
        "nombre": str(
            raw.get("nombre_es")
            or raw.get("nombre_en")
            or raw.get("nombre")
            or raw.get("id_personaje")
            or "Personaje"
        ),
        "descripcion": str(
            raw.get("descripcion_es")
            or raw.get("descripcion_en")
            or raw.get("descripcion")
            or "—"
        ),
        "vestuario": str(
            raw.get("rasgos_vestuario_es")
            or raw.get("rasgos_vestuario_en")
            or raw.get("vestuario")
            or "No especificado"
        ),
    }


def leer_checkpoint(
    run_id: str,
    checkpoints_dir: Path = CHECKPOINTS_DIR,
) -> dict[str, Any]:
    """
    Lee `<checkpoints_dir>/<run_id>.json` y extrae personajes (`l3a_personajes`)
    y títulos (`l7a_titulos`). Soporta tanto la estructura anidada bajo `datos`
    como claves en el nivel raíz.
    """
    ruta = checkpoints_dir / f"{run_id}.json"
    if not run_id or not ruta.is_file():
        return {"personajes": [], "titulos": {}, "raw": {}}

    try:
        raw = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"personajes": [], "titulos": {}, "raw": {}}

    datos = raw.get("datos") if isinstance(raw.get("datos"), dict) else raw
    personajes_raw = (
        datos.get("l3a_personajes")
        if "l3a_personajes" in datos
        else raw.get("l3a_personajes", [])
    )
    titulos_raw = (
        datos.get("l7a_titulos")
        if "l7a_titulos" in datos
        else raw.get("l7a_titulos", {})
    )

    personajes = [
        _normalizar_personaje(p)
        for p in (personajes_raw or [])
        if isinstance(p, dict)
    ]
    titulos = titulos_raw if isinstance(titulos_raw, dict) else {}

    return {
        "personajes": personajes,
        "titulos": titulos,
        "raw": raw,
    }


def obtener_resultado_bd(
    run_id: str,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Consulta guion y estado de un `run_id` desde SQLite (`viral.db`)."""
    if not run_id or not db_path.is_file():
        return {}

    conn = sqlite3.connect(str(db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        hist = conn.execute(
            "SELECT tesis_central, hook_texto, cta_texto, guion_completo_es "
            "FROM proyectos_historial WHERE run_id = ?",
            (run_id,),
        ).fetchone()
        proy = conn.execute(
            "SELECT estado, machine_time_s FROM proyectos WHERE run_id = ?",
            (run_id,),
        ).fetchone()
    except sqlite3.Error:
        return {}
    finally:
        conn.close()

    datos: dict[str, Any] = {"run_id": run_id}
    if hist is not None:
        datos.update(dict(hist))
    if proy is not None:
        datos.update(dict(proy))
    return datos


def obtener_historial_runs(
    db_path: Path = DB_PATH,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Devuelve los últimos `limit` runs de la tabla `proyectos`."""
    if not db_path.is_file():
        return []

    conn = sqlite3.connect(str(db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        cols = {
            row[1]
            for row in conn.execute("PRAGMA table_info(proyectos)").fetchall()
        }
        col_duracion = "duracion_objetivo_s" if "duracion_objetivo_s" in cols else "duracion_s"
        filas = conn.execute(
            f"SELECT run_id, estilo, {col_duracion} AS duracion_s, estado, "
            "machine_time_s, created_at "
            "FROM proyectos ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(f) for f in filas]
    except sqlite3.Error:
        return []
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Subprocesos y renderizado Streamlit
# ---------------------------------------------------------------------------

def _entorno_subproceso() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _mostrar_resultado_run(run_id: str) -> None:
    """Renderiza el kit generado (Guion a la izquierda, Personajes a la derecha)."""
    datos_bd = obtener_resultado_bd(run_id)
    cp = leer_checkpoint(run_id)
    titulos = cp.get("titulos", {})
    personajes = cp.get("personajes", [])

    if not datos_bd and not titulos and not personajes:
        st.info(f"No hay datos disponibles todavía para `run_id={run_id}`.")
        return

    estado = datos_bd.get("estado", "—")
    machine_time = datos_bd.get("machine_time_s")
    tiempo_txt = f"{machine_time:.1f} s" if isinstance(machine_time, (int, float)) else "—"
    st.caption(f"Run ID: `{run_id}` · Estado: **{estado}** · Tiempo de máquina: **{tiempo_txt}**")

    col_guion, col_personajes = st.columns(2)

    with col_guion:
        st.subheader("Guion")
        tesis_central = datos_bd.get("tesis_central")
        if tesis_central:
            st.markdown("**Tesis central**")
            st.write(tesis_central)

        if titulos:
            st.markdown("**Títulos sugeridos**")
            for clave in ("titulo_1", "titulo_2", "titulo_3"):
                valor = titulos.get(clave)
                if valor:
                    st.markdown(f"- {valor}")

            portada = titulos.get("descripcion_portada")
            if portada:
                st.markdown("**Descripción de portada**")
                st.write(portada)

            hashtags = titulos.get("hashtags") or []
            if hashtags:
                st.markdown("**Hashtags**")
                st.write(" ".join(str(tag) for tag in hashtags))

        hook_texto = datos_bd.get("hook_texto")
        cta_texto = datos_bd.get("cta_texto")
        guion_completo = datos_bd.get("guion_completo_es")

        if hook_texto:
            st.markdown("**Hook**")
            st.write(hook_texto)
        if cta_texto:
            st.markdown("**CTA**")
            st.write(cta_texto)
        if guion_completo:
            with st.expander("Ver guion completo", expanded=not titulos):
                st.write(guion_completo)

        if not tesis_central and not guion_completo and not titulos:
            st.warning("Esta corrida no generó guion completo en el historial.")

    with col_personajes:
        st.subheader("Personajes")
        if not personajes:
            st.info("No se encontraron personajes en el checkpoint para este run.")
        else:
            for p in personajes:
                etiqueta_id = f" ({p['id_personaje']})" if p.get("id_personaje") else ""
                with st.container(border=True):
                    st.markdown(f"**{p['nombre']}{etiqueta_id}**")
                    st.markdown(f"**Descripción:** {p['descripcion']}")
                    st.markdown(f"**Vestuario:** {p['vestuario']}")


def _ejecutar_pipeline_en_ui(cmd: list[str]) -> tuple[bool, Optional[str], list[str]]:
    """Ejecuta `main.py run` vía Popen, actualizando spinner y progreso en vivo."""
    lineas_log: list[str] = []
    run_id_detectado: Optional[str] = None
    completado = False
    progreso_actual = 0.0

    with st.status("Iniciando pipeline…", expanded=True) as status:
        barra = st.progress(0.0)
        log_placeholder = st.empty()

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            cwd=str(ROOT_DIR),
            env=_entorno_subproceso(),
        )

        assert proc.stdout is not None
        for linea_raw in proc.stdout:
            linea = linea_raw.rstrip("\r\n")
            if linea:
                lineas_log.append(linea)
                log_placeholder.code("\n".join(lineas_log[-25:]), language="text")

            info = parsear_linea_pipeline(linea)
            if info["run_id"]:
                run_id_detectado = info["run_id"]
            if info["completed"]:
                completado = True

            if info["progress"] is not None:
                progreso_actual = max(progreso_actual, float(info["progress"]))
                barra.progress(min(progreso_actual, 1.0))

            if info["step"] is not None and not info["completed"]:
                etiqueta = f"Paso {info['step']}/{info['total_steps']}: {info['message']}"
                status.update(label=etiqueta, state="running")

        returncode = proc.wait()

        if returncode == 0:
            barra.progress(1.0)
            status.update(label="✓ Kit generado", state="complete", expanded=False)
            return True, run_id_detectado, lineas_log

        status.update(
            label=f"✗ Error en el pipeline (código {returncode})",
            state="error",
            expanded=True,
        )
        return False, run_id_detectado, lineas_log


def _render_tab_generar() -> None:
    """Pantalla principal con los 3 pasos visibles para generar un guion."""
    st.subheader("1. Subir video")
    video_subido = st.file_uploader(
        "Sube un video (.mp4, .mov, .webm)",
        type=VIDEO_EXTENSIONS,
        key="uploader_video",
    )

    ruta_video: Optional[Path] = None
    if video_subido is not None:
        firma = (video_subido.name, video_subido.size)
        ruta_previa = st.session_state.get("video_guardado_path")
        if (
            st.session_state.get("video_guardado_firma") != firma
            or not ruta_previa
            or not Path(ruta_previa).is_file()
        ):
            ruta_video = guardar_archivo_subido(
                video_subido.name,
                bytes(video_subido.getbuffer()),
                INPUT_VIDEOS_DIR,
            )
            st.session_state["video_guardado_firma"] = firma
            st.session_state["video_guardado_path"] = str(ruta_video)
        else:
            ruta_video = Path(ruta_previa)
        st.success(f"Video guardado en `{ruta_video}`")

    st.subheader("2. Configurar el guion")

    # --- Idioma ---
    st.markdown("**¿En qué idioma quieres tu TikTok?**")
    IDIOMAS = {
        "es-419": ("🇵🇪", "Español", "« ¿Neta, en serio? ¡Ese es MI pastel! »"),
        "en-US":  ("🇬🇧", "Inglés",  "« Bro, for real? That's MY cake! »"),
        "fr-FR":  ("🇫🇷", "Francés", "« T'es sérieux, là ? C'est mon gâteau ! »"),
        "de-DE":  ("🇩🇪", "Alemán",  "« Alter, echt jetzt? Das ist MEIN Kuchen! »"),
    }
    idioma_actual = st.session_state.get("idioma_seleccionado", "es-419")
    cols_idioma = st.columns(len(IDIOMAS))
    for col, (codigo, (bandera, nombre, frase)) in zip(cols_idioma, IDIOMAS.items()):
        elegido = idioma_actual == codigo
        with col:
            borde = "#2563EB" if elegido else "rgba(156,163,175,0.4)"
            fondo = "rgba(37,99,235,0.1)" if elegido else "transparent"
            st.markdown(
                f"""<div style="border:2px solid {borde};background:{fondo};border-radius:10px;
                padding:10px 6px;text-align:center;margin-bottom:4px;">
                <div style="font-size:28px">{bandera}</div>
                <div style="font-weight:700;font-size:14px">{nombre}</div>
                <div style="font-size:11px;opacity:0.75;font-style:italic">{frase}</div>
                {"<div style='color:#2563EB;font-weight:700;font-size:12px;margin-top:4px'>✓ ELEGIDO</div>" if elegido else ""}
                </div>""",
                unsafe_allow_html=True,
            )
            if st.button("Elegir" if not elegido else "✓", key=f"idioma_{codigo}", use_container_width=True):
                st.session_state["idioma_seleccionado"] = codigo
                st.rerun()
    idioma = st.session_state.get("idioma_seleccionado", "es-419")
    st.caption("Es el idioma del TikTok que vas a crear: diálogos, voces y publicación. El video original puede estar en cualquier idioma.")

    st.markdown("---")

    # --- Duración ---
    st.markdown("**¿Qué duración quieres para tus videos?**")
    duracion_modo = st.session_state.get("duracion_modo", "largo")
    col_d1, col_d2 = st.columns(2)
    with col_d1:
        borde = "#2563EB" if duracion_modo == "largo" else "rgba(156,163,175,0.4)"
        fondo = "rgba(37,99,235,0.1)" if duracion_modo == "largo" else "transparent"
        st.markdown(
            f"""<div style="border:2px solid {borde};background:{fondo};border-radius:10px;padding:14px;">
            <span style="background:#374151;color:#FFF;border-radius:6px;padding:2px 8px;font-size:11px;font-weight:700">MÁS DE 1 MIN</span>
            <div style="font-size:18px;font-weight:700;margin-top:8px">Videos de más de 1 min</div>
            <div style="font-size:13px;margin-top:4px;opacity:0.8">66 a 90 segundos por parte, 8 a 12 escenas. El formato clásico.</div>
            </div>""",
            unsafe_allow_html=True,
        )
        if st.button("Elegir más de 1 min", key="dur_largo", use_container_width=True,
                     type="primary" if duracion_modo == "largo" else "secondary"):
            st.session_state["duracion_modo"] = "largo"
            st.rerun()
    with col_d2:
        borde = "#2563EB" if duracion_modo == "corto" else "rgba(156,163,175,0.4)"
        fondo = "rgba(37,99,235,0.1)" if duracion_modo == "corto" else "transparent"
        st.markdown(
            f"""<div style="border:2px solid {borde};background:{fondo};border-radius:10px;padding:14px;">
            <span style="background:#92400E;color:#FFF;border-radius:6px;padding:2px 8px;font-size:11px;font-weight:700">MENOS DE 10K</span>
            <div style="font-size:18px;font-weight:700;margin-top:8px">Menos de 10K: video de ~40 seg</div>
            <div style="font-size:13px;margin-top:4px;opacity:0.8">Para cuentas de menos de 10 000 seguidores. 4 a 6 escenas, el mismo método.</div>
            </div>""",
            unsafe_allow_html=True,
        )
        if st.button("Elegir menos de 10K", key="dur_corto", use_container_width=True,
                     type="primary" if duracion_modo == "corto" else "secondary"):
            st.session_state["duracion_modo"] = "corto"
            st.rerun()

    duracion_modo_actual = st.session_state.get("duracion_modo", "largo")
    duracion_default = 72 if duracion_modo_actual == "largo" else 40
    duracion_min = 60 if duracion_modo_actual == "largo" else 30
    duracion_max = 90 if duracion_modo_actual == "largo" else 50

    st.markdown("---")

    col1, col2 = st.columns(2)
    with col1:
        duracion = st.slider(
            "Ajuste fino de duración (s)",
            min_value=duracion_min,
            max_value=duracion_max,
            value=min(duracion_default, duracion_max),
        )
        estilo = st.selectbox("Estilo", ESTILOS, index=0)
    with col2:
        tesis = st.text_input(
            "Tesis (opcional)",
            placeholder="Deja vacío para que la IA lo infiera",
        )
        plan = st.radio(
            "Plan",
            options=list(PLAN_OPCIONES.keys()),
            format_func=lambda k: PLAN_OPCIONES[k],
            index=0,
            horizontal=True,
        )

    st.subheader("3. Generar guion")
    pipeline_corriendo = st.session_state.get("pipeline_corriendo", False)
    generar = st.button(
        "▶ Generar",
        type="primary",
        disabled=(ruta_video is None or pipeline_corriendo),
    )

    if generar and ruta_video is not None:
        st.session_state["pipeline_corriendo"] = True
        cmd = construir_comando_run(
            video_path=ruta_video,
            duracion=duracion,
            estilo=estilo,
            plan=plan,
            tesis=tesis,
            idioma=idioma,
        )
        ok, run_id, logs = _ejecutar_pipeline_en_ui(cmd)
        st.session_state["pipeline_corriendo"] = False
        st.session_state["ultimo_log"] = logs
        if ok and run_id:
            st.session_state["ultimo_run_id"] = run_id
        elif not ok:
            st.error("El pipeline finalizó con errores. Revisa el registro de ejecución.")

    ultimo_run_id = st.session_state.get("ultimo_run_id")
    if ultimo_run_id:
        st.divider()
        _mostrar_resultado_run(ultimo_run_id)


def _render_tab_historial() -> None:
    """Pestaña secundaria: tabla de los últimos 10 runs y detalle al seleccionar."""
    st.subheader("Últimos 10 runs")
    runs = obtener_historial_runs(limit=10)
    if not runs:
        st.info("No hay corridas registradas en la base de datos todavía.")
        return

    # Tabla nativa con st.columns + botones (evita st.dataframe/pyarrow incompatible con numpy 1.26)
    anchos = [1.8, 1.4, 1.0, 1.4, 1.2, 2.2, 1.1]
    headers = st.columns(anchos)
    for col, titulo in zip(
        headers,
        ("Run ID", "Estilo", "Duración", "Estado", "Tiempo (s)", "Creado", "Acción"),
    ):
        col.markdown(f"**{titulo}**")
    st.divider()

    for idx, r in enumerate(runs):
        cols = st.columns(anchos)
        rid = str(r.get("run_id") or "")
        mt = r.get("machine_time_s")
        mt_txt = f"{mt:.1f}" if isinstance(mt, (int, float)) else "—"
        cols[0].code(rid, language="text")
        cols[1].write(str(r.get("estilo") or "—"))
        cols[2].write(f"{r.get('duracion_s') or '—'} s")
        cols[3].write(str(r.get("estado") or "—"))
        cols[4].write(mt_txt)
        cols[5].write(str(r.get("created_at") or "—"))
        if cols[6].button("Ver", key=f"hist_ver_{idx}_{rid}"):
            st.session_state["historial_run_id"] = rid

    selected_run_id = st.session_state.get("historial_run_id")
    if selected_run_id:
        st.divider()
        _mostrar_resultado_run(selected_run_id)


def _render_tab_ingestar() -> None:
    """Pestaña terciaria: carga de CSV de guiones virales hacia `main.py ingest`."""
    st.subheader("Ingestar RAG")
    csv_subido = st.file_uploader(
        "Selecciona un archivo .csv con guiones virales",
        type=["csv"],
        key="uploader_csv",
    )
    rebuild_chroma = st.checkbox(
        "Generar embeddings con Ollama (--rebuild-chroma)",
        value=False,
    )

    if st.button("Ingestar", type="primary", disabled=(csv_subido is None)):
        if csv_subido is not None:
            ruta_csv = guardar_archivo_subido(
                csv_subido.name,
                bytes(csv_subido.getbuffer()),
                GUIONES_VIRALES_DIR,
            )
            cmd = construir_comando_ingest(ruta_csv, rebuild_chroma=rebuild_chroma)
            with st.spinner("Ingestando CSV en la base de datos…"):
                res = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    cwd=str(ROOT_DIR),
                    env=_entorno_subproceso(),
                )
            salida = "\n".join(
                parte for parte in (res.stdout.strip(), res.stderr.strip()) if parte
            )
            if res.returncode == 0:
                st.success(f"Ingesta completada desde `{ruta_csv.name}`")
            else:
                st.error(f"La ingesta falló (código {res.returncode})")
            st.code(salida or "(sin salida)", language="text")


def main() -> None:
    """Punto de entrada de la interfaz Streamlit."""
    st.set_page_config(page_title="TikTok AI Kit", layout="wide")
    st.title("TikTok AI Kit")

    tab_generar, tab_historial, tab_ingestar = st.tabs(
        ["Generar guion", "Historial", "Ingestar RAG"]
    )
    with tab_generar:
        _render_tab_generar()
    with tab_historial:
        _render_tab_historial()
    with tab_ingestar:
        _render_tab_ingestar()


if __name__ == "__main__":
    main()
