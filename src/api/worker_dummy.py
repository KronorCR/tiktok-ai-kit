"""
Worker dummy para testing.
Marca todos los jobs pending como completed con datos de prueba.
"""
import time
import json
from src.db_cloud import get_conn

def process_pending_jobs():
    """Procesa jobs pending y los marca como completed."""
    conn = get_conn()
    
    try:
        # Buscar jobs pending
        rows = conn.execute(
            "SELECT id, request_data FROM video_jobs WHERE status = 'pending'"
        ).fetchall()
        
        if not rows:
            print("No hay jobs pendientes")
            return
        
        for row in rows:
            job_id = row[0]
            request_data = json.loads(row[1]) if row[1] else {}
            
            print(f"Procesando job {job_id}...")
            
            # Datos de prueba
            historia_prueba = {
                "escenas": [
                    {
                        "id": 1,
                        "dialogo": "Escena de prueba 1",
                        "prompt_imagen": "Imagen de prueba",
                        "duracion_s": 3
                    },
                    {
                        "id": 2,
                        "dialogo": "Escena de prueba 2",
                        "prompt_imagen": "Imagen de prueba 2",
                        "duracion_s": 3
                    }
                ]
            }
            
            # Actualizar con resultado
            result_data = {
                **request_data,
                "historia": historia_prueba,
                "titulo_sugerido": f"Video de Prueba: {request_data.get('prompt', 'Sin título')}",
            }
            
            conn.execute(
                """
                UPDATE video_jobs 
                SET status = 'completed',
                    request_data = ?,
                    updated_at = CURRENT_TIMESTAMP,
                    completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (json.dumps(result_data), job_id)
            )
            conn.commit()
            
            print(f"✅ Job {job_id} completado")
    
    finally:
        conn.close()

if __name__ == "__main__":
    print("Worker dummy iniciado...")
    while True:
        try:
            process_pending_jobs()
        except Exception as e:
            print(f"Error: {e}")
        
        time.sleep(5)  # Revisar cada 5 segundos
