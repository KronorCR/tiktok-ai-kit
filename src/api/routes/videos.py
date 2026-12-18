"""
Endpoints para generación de videos.
"""
from flask import Blueprint, request, jsonify, send_file
from src.api.middleware.auth import require_api_key
from src.api.middleware.rate_limit import rate_limit_by_api_key, rate_limit_by_ip
from src.api.schemas.request import VideoGenerateRequest
from pydantic import ValidationError
import uuid
from datetime import datetime, timezone
from src.db_cloud import get_conn
import json

videos_bp = Blueprint("videos", __name__)

@videos_bp.route("/videos/generate", methods=["POST"])
# @require_api_key  # Comentado temporalmente
# @rate_limit_by_api_key(limit=50)
def generate_video():
    """
    POST /api/videos/generate
    
    Genera un video completo (historia + animación).
    
    [TEMPORAL] Auth deshabilitada para testing
    """
    # Scope check deshabilitado temporalmente
    # from flask import g
    # from src.api.middleware.scopes import has_scope
    # 
    # if not has_scope(getattr(g, "api_key_scopes", []), "videos:write"):
    #     return jsonify({
    #         "error": "Forbidden",
    #         "message": "Scope requerido: videos:write",
    #         "status": 403
    #     }), 403
    
    try:
        # Validar request con Pydantic
        try:
            req_data = VideoGenerateRequest(**request.json)
        except ValidationError as e:
            return jsonify({
                "error": "Bad Request",
                "message": "Datos de request inválidos",
                "details": e.errors(),
                "status": 400
            }), 400
        
        # Validar campos según modo
        if req_data.mode == "nueva_historia" and not req_data.prompt:
            return jsonify({
                "error": "Bad Request",
                "message": "El campo 'prompt' es requerido para modo 'nueva_historia'",
                "status": 400
            }), 400
        
        if req_data.mode in ["remake", "segunda_parte"] and not req_data.video_path:
            return jsonify({
                "error": "Bad Request",
                "message": f"El campo 'video_path' es requerido para modo '{req_data.mode}'",
                "status": 400
            }), 400
        
        # Crear job en BD
        job_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat() + "Z"
        
        conn = get_conn()
        try:
            conn.execute(
                """
                INSERT INTO video_jobs 
                (id, api_key_id, status, mode, request_data, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    None,  # Sin API key por ahora
                    "pending",
                    req_data.mode,
                    json.dumps(req_data.model_dump()),
                    now,
                    now
                )
            )
            conn.commit()
        finally:
            conn.close()
        
        # TODO: Encolar trabajo para procesamiento asíncrono
        # Por ahora solo devolvemos el job creado
        
        return jsonify({
            "job_id": job_id,
            "status": "pending",
            "message": "Video en cola para generación",
            "created_at": now
        }), 202  # 202 Accepted
        
    except Exception as e:
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e),
            "status": 500
        }), 500

@videos_bp.route("/videos/<job_id>", methods=["GET"])
# @require_api_key  # Deshabilitado temporalmente
def get_video_status(job_id):
    """
    GET /api/videos/{job_id}
    
    Obtener estado de un trabajo de video.
    
    [TEMPORAL] Auth deshabilitada
    """
    try:
        conn = get_conn()
        try:
            # Sin filtro de api_key mientras no hay auth
            row = conn.execute(
                """
                SELECT id, status, mode, request_data, result_path, error,
                       created_at, updated_at, completed_at
                FROM video_jobs
                WHERE id = ?
                """,
                (job_id,)
            ).fetchone()
            
            if not row:
                return jsonify({
                    "error": "Not Found",
                    "message": "Trabajo no encontrado",
                    "status": 404
                }), 404
            
            # Parsear datos
            job_data = json.loads(row[3]) if row[3] else {}
            
            response_data = {
                "job_id": row[0],
                "status": row[1],
                "mode": row[2],
                "language": job_data.get("language", "es"),
                "created_at": row[6],
                "updated_at": row[7],
                "completed_at": row[8]
            }
            
            # Solo incluir estos campos si el job está completed
            if row[1] == "completed" and job_data:
                response_data.update({
                    "historia": job_data.get("historia"),
                    "titulo_sugerido": job_data.get("titulo_sugerido"),
                    "prompt_original": job_data.get("prompt")
                })
            
            # Incluir error si failed
            if row[1] == "failed":
                response_data["error"] = row[5]
            
            # Incluir result_path si existe
            if row[4]:
                response_data["result_path"] = row[4]
            
            return jsonify(response_data)
            
        finally:
            conn.close()
            
    except Exception as e:
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e),
            "status": 500
        }), 500

@videos_bp.route("/videos/<job_id>/result", methods=["GET"])
@require_api_key
def download_video(job_id):
    """
    GET /api/videos/{job_id}/result
    
    Descargar el video generado.
    """
    try:
        conn = get_conn()
        try:
            row = conn.execute(
                "SELECT status, result_path FROM video_jobs WHERE id = ? AND api_key_id = ?",
                (job_id, request.api_key_id)
            ).fetchone()
            
            if not row:
                return jsonify({
                    "error": "Not Found",
                    "message": "Trabajo no encontrado",
                    "status": 404
                }), 404
            
            status, result_path = row
            
            if status != "completed":
                return jsonify({
                    "error": "Bad Request",
                    "message": f"Video aún no está listo. Estado actual: {status}",
                    "status": 400
                }), 400
            
            if not result_path:
                return jsonify({
                    "error": "Internal Server Error",
                    "message": "Video completado pero path no disponible",
                    "status": 500
                }), 500
            
            # Descargar video
            import os
            if not os.path.exists(result_path):
                return jsonify({
                    "error": "Not Found",
                    "message": "Archivo de video no encontrado en disco",
                    "status": 404
                }), 404
            
            return send_file(
                result_path,
                mimetype="video/mp4",
                as_attachment=True,
                download_name=f"video_{job_id}.mp4"
            )
            
        finally:
            conn.close()
            
    except Exception as e:
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e),
            "status": 500
        }), 500


@videos_bp.route("/videos", methods=["GET"])
@require_api_key
@rate_limit_by_api_key(limit=200)  # 200 listados por hora
def list_videos():
    '''
    GET /api/videos?page=1&per_page=20&status=completed
    
    Listar videos generados por tu API key con paginación.
    '''
    from flask import g
    from src.api.middleware.scopes import has_scope
    
    if not has_scope(getattr(g, "api_key_scopes", []), "videos:read"):
        return jsonify({
            "error": "Forbidden",
            "message": "Scope requerido: videos:read",
            "status": 403
        }), 403
    
    try:
        # Obtener parámetros de paginación
        page = max(1, int(request.args.get("page", 1)))
        per_page = max(1, min(100, int(request.args.get("per_page", 20))))
        status_filter = request.args.get("status", None)
        
        # Calcular offset
        offset = (page - 1) * per_page
        
        conn = get_conn()
        try:
            # Query base
            where_clause = "WHERE api_key_id = ?"
            params = [request.api_key_id]
            
            # Filtro por status
            if status_filter:
                where_clause += " AND status = ?"
                params.append(status_filter)
            
            # Contar total
            count_query = f"SELECT COUNT(*) FROM video_jobs {where_clause}"
            total = conn.execute(count_query, params).fetchone()[0]
            
            # Obtener página (con índice en created_at DESC)
            list_query = f'''
                SELECT id, status, mode, result_path, created_at, updated_at, completed_at
                FROM video_jobs
                {where_clause}
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            '''
            params.extend([per_page, offset])
            
            rows = conn.execute(list_query, params).fetchall()
            
            # Formatear resultados
            videos = []
            for row in rows:
                videos.append({
                    "job_id": row[0],
                    "status": row[1],
                    "mode": row[2],
                    "result_path": row[3],
                    "created_at": row[4],
                    "updated_at": row[5],
                    "completed_at": row[6]
                })
            
            # Calcular paginación
            total_pages = (total + per_page - 1) // per_page
            
            return jsonify({
                "videos": videos,
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "pages": total_pages,
                    "has_next": page < total_pages,
                    "has_prev": page > 1
                }
            })
        finally:
            conn.close()
            
    except ValueError:
        return jsonify({
            "error": "Bad Request",
            "message": "Parámetros de paginación inválidos",
            "status": 400
        }), 400
    except Exception as e:
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e),
            "status": 500
        }), 500
