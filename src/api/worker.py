"""
Worker para procesar jobs de generación de videos en background.
Lee jobs pending de BD y ejecuta la pipeline completa.

Uso:
    python -m src.api.worker
"""
import time
import json
import sys
import os
import traceback
from pathlib import Path
from datetime import datetime, timezone

# Setup imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from shared_imports import setup_imports
setup_imports()

# Configurar logging
from logging_config import setup_logging
logger = setup_logging("worker", level=os.getenv("LOG_LEVEL", "INFO"))

from src.db_cloud import get_conn
from src.historia import generar_3_versiones_ollama, generar_ficha_desde_idea
from src.pasos_llm import escoger_mejor_angulo
from src.produccion import procesar_historia_a_escenas

# Intervalo de polling (segundos)
POLL_INTERVAL = int(os.getenv("WORKER_POLL_INTERVAL", "10"))

# Timeout por job (minutos)
JOB_TIMEOUT_MIN = int(os.getenv("WORKER_JOB_TIMEOUT_MIN", "15"))


def mark_job_processing(conn, job_id: str):
    """Marca un job como 'processing' y registra inicio."""
    now = datetime.now(timezone.utc).isoformat() + "Z"
    conn.execute(
        """
        UPDATE video_jobs 
        SET status = 'processing',
            updated_at = ?,
            started_at = ?
        WHERE id = ?
        """,
        (now, now, job_id)
    )
    conn.commit()


def mark_job_completed(conn, job_id: str, result_data: dict, result_path: str = None):
    """Marca un job como 'completed' con resultado."""
    now = datetime.now(timezone.utc).isoformat() + "Z"
    conn.execute(
        """
        UPDATE video_jobs 
        SET status = 'completed',
            request_data = ?,
            result_path = ?,
            updated_at = ?,
            completed_at = ?
        WHERE id = ?
        """,
        (json.dumps(result_data), result_path, now, now, job_id)
    )
    conn.commit()


def mark_job_failed(conn, job_id: str, error_msg: str):
    """Marca un job como 'failed' con mensaje de error."""
    now = datetime.now(timezone.utc).isoformat() + "Z"
    conn.execute(
        """
        UPDATE video_jobs 
        SET status = 'failed',
            error = ?,
            updated_at = ?,
            completed_at = ?
        WHERE id = ?
        """,
        (error_msg, now, now, job_id)
    )
    conn.commit()


def process_nueva_historia(request_data: dict) -> dict:
    """
    Procesa un job de tipo 'nueva_historia'.
    
    Pipeline:
    1. Sintetizar ficha maestra desde prompt
    2. Generar 3 versiones con Ollama
    3. Escoger mejor ángulo
    4. Generar escenas con prompts de imagen
    
    Returns:
        dict con 'historia' y 'titulo_sugerido'
    """
    prompt = request_data.get("prompt", "")
    language = request_data.get("language", "es")
    estilo_data = request_data.get("estilo_data")
    
    logger.info("process_nueva_historia", extra={
        "prompt": prompt[:100],
        "language": language,
        "has_estilo": estilo_data is not None
    })
    
    # Paso 1: Generar ficha maestra desde idea
    logger.info("Generando ficha maestra desde idea...")
    ficha_maestra = generar_ficha_desde_idea(
        idea=prompt,
        idioma=language,
        chat_fn=None  # Usa orchestrator por defecto
    )
    
    if not ficha_maestra:
        raise ValueError("No se pudo generar ficha maestra desde idea")
    
    # Paso 2: Generar 3 versiones
    logger.info("Generando 3 versiones con Ollama...")
    versiones = generar_3_versiones_ollama(
        ficha_maestra=ficha_maestra,
        estilo_data=estilo_data,
        excluded_angles=[],
        idioma=language,
        modo="nueva"
    )
    
    if not versiones or len(versiones) == 0:
        raise ValueError("No se generaron versiones")
    
    # Paso 3: Escoger mejor ángulo
    logger.info("Escogiendo mejor ángulo...")
    mejor_idx = escoger_mejor_angulo(
        ficha_maestra=ficha_maestra,
        versiones=versiones,
        chat_fn=None
    )
    
    version_elegida = versiones[mejor_idx]
    
    # Paso 4: Procesar a escenas con prompts
    logger.info("Generando escenas con prompts de imagen...")
    historia_completa = procesar_historia_a_escenas(
        version=version_elegida,
        ficha_maestra=ficha_maestra,
        idioma=language,
        chat_fn=None
    )
    
    # Preparar resultado
    result = {
        "historia": historia_completa,
        "titulo_sugerido": version_elegida.get("titulo", "Video generado"),
        "prompt_original": prompt,
        "language": language,
        "ficha_maestra": ficha_maestra  # Para referencia
    }
    
    logger.info("process_nueva_historia completado", extra={
        "num_escenas": len(historia_completa.get("escenas", []))
    })
    
    return result


def process_remake(request_data: dict) -> dict:
    """
    Procesa un job de tipo 'remake'.
    TODO: Implementar pipeline de remake.
    """
    raise NotImplementedError("Modo 'remake' no implementado aún")


def process_segunda_parte(request_data: dict) -> dict:
    """
    Procesa un job de tipo 'segunda_parte'.
    TODO: Implementar pipeline de segunda parte.
    """
    raise NotImplementedError("Modo 'segunda_parte' no implementado aún")


def process_job(job_id: str, mode: str, request_data: dict):
    """
    Procesa un job según su modo.
    
    Args:
        job_id: ID del job
        mode: 'nueva_historia', 'remake', o 'segunda_parte'
        request_data: Datos del request original
    """
    conn = get_conn()
    
    try:
        # Marcar como processing
        mark_job_processing(conn, job_id)
        logger.info("Job iniciado", extra={"job_id": job_id, "mode": mode})
        
        # Ejecutar pipeline según modo
        if mode == "nueva_historia":
            result = process_nueva_historia(request_data)
        elif mode == "remake":
            result = process_remake(request_data)
        elif mode == "segunda_parte":
            result = process_segunda_parte(request_data)
        else:
            raise ValueError(f"Modo desconocido: {mode}")
        
        # Marcar como completed
        mark_job_completed(conn, job_id, result)
        logger.info("Job completado exitosamente", extra={"job_id": job_id})
        
    except Exception as e:
        # Capturar error completo
        error_msg = f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
        logger.error("Job falló", extra={
            "job_id": job_id,
            "error": error_msg
        }, exc_info=True)
        
        mark_job_failed(conn, job_id, error_msg)
        
    finally:
        conn.close()


def poll_pending_jobs():
    """
    Busca jobs pending y los procesa uno por uno.
    """
    conn = get_conn()
    
    try:
        # Buscar jobs pending (ordenados por creación)
        rows = conn.execute(
            """
            SELECT id, mode, request_data 
            FROM video_jobs 
            WHERE status = 'pending'
            ORDER BY created_at ASC
            LIMIT 1
            """
        ).fetchall()
        
        if not rows:
            return  # No hay jobs pendientes
        
        # Procesar el primer job encontrado
        job_id, mode, request_data_json = rows[0]
        request_data = json.loads(request_data_json) if request_data_json else {}
        
        logger.info("Job encontrado", extra={
            "job_id": job_id,
            "mode": mode
        })
        
        # Cerrar conexión antes de procesar (el job abrirá su propia conexión)
        conn.close()
        
        # Procesar job (maneja sus propias excepciones)
        process_job(job_id, mode, request_data)
        
    except Exception as e:
        logger.error("Error en poll_pending_jobs", exc_info=True)
    finally:
        # Asegurar cierre de conexión
        try:
            conn.close()
        except:
            pass


def main():
    """
    Loop principal del worker.
    """
    logger.info("Worker iniciado", extra={
        "poll_interval": POLL_INTERVAL,
        "job_timeout_min": JOB_TIMEOUT_MIN
    })
    
    while True:
        try:
            poll_pending_jobs()
        except KeyboardInterrupt:
            logger.info("Worker detenido por usuario")
            break
        except Exception as e:
            logger.error("Error inesperado en loop principal", exc_info=True)
        
        # Esperar antes del siguiente poll
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
