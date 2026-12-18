"""
Endpoints administrativos - monitoreo y diagnóstico.
Solo accesibles con API keys admin.
"""
from flask import Blueprint, request, jsonify
from src.api.middleware.auth import require_api_key
from src.api.middleware.rate_limit import rate_limit_by_api_key
from src.api.cache import get_stats as cache_stats, cleanup_expired
from src.api.middleware.rate_limit import _rate_limits
from datetime import datetime, timezone
import psutil
import os

admin_bp = Blueprint("admin", __name__)

@admin_bp.route("/admin/health/detailed", methods=["GET"])
@require_api_key
@rate_limit_by_api_key(limit=100)
def health_detailed():
    """
    GET /api/admin/health/detailed
    
    Diagnóstico completo del sistema.
    Incluye cache, rate limits, conexiones, procesos.
    """
    try:
        # Sistema
        cpu = psutil.cpu_percent(interval=0.5)
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Cache
        cache_info = cache_stats()
        
        # Rate limits activos
        rate_limit_info = {
            "active_limiters": len(_rate_limits),
            "total_entries": sum(len(entries) for entries in _rate_limits.values())
        }
        
        # Procesos Python activos
        python_processes = []
        for proc in psutil.process_iter(['pid', 'name', 'memory_percent']):
            try:
                if 'python' in proc.info['name'].lower():
                    python_processes.append({
                        'pid': proc.info['pid'],
                        'name': proc.info['name'],
                        'memory_percent': round(proc.info['memory_percent'], 2)
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        return jsonify({
            "status": "ok",
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
            "system": {
                "cpu_percent": cpu,
                "memory": {
                    "total_gb": round(mem.total / (1024**3), 2),
                    "available_gb": round(mem.available / (1024**3), 2),
                    "percent": mem.percent
                },
                "disk": {
                    "total_gb": round(disk.total / (1024**3), 2),
                    "free_gb": round(disk.free / (1024**3), 2),
                    "percent": disk.percent
                }
            },
            "cache": cache_info,
            "rate_limits": rate_limit_info,
            "python_processes": python_processes[:5]  # Top 5
        })
    except Exception as e:
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e),
            "status": 500
        }), 500

@admin_bp.route("/admin/cache/clear", methods=["POST"])
@require_api_key
@rate_limit_by_api_key(limit=10)
def clear_cache():
    """
    POST /api/admin/cache/clear
    
    Limpia todo el cache.
    Útil para liberar memoria o forzar regeneración.
    """
    try:
        from src.api.cache import clear
        count = clear()
        
        return jsonify({
            "status": "ok",
            "entries_cleared": count,
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z"
        })
    except Exception as e:
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e),
            "status": 500
        }), 500

@admin_bp.route("/admin/cache/cleanup", methods=["POST"])
@require_api_key
@rate_limit_by_api_key(limit=50)
def cleanup_cache():
    """
    POST /api/admin/cache/cleanup
    
    Elimina solo entradas expiradas.
    """
    try:
        count = cleanup_expired()
        
        return jsonify({
            "status": "ok",
            "expired_entries_removed": count,
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z"
        })
    except Exception as e:
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e),
            "status": 500
        }), 500

@admin_bp.route("/admin/logs/errors", methods=["GET"])
@require_api_key
@rate_limit_by_api_key(limit=50)
def get_error_logs():
    """
    GET /api/admin/logs/errors?limit=50
    
    Últimos errores registrados.
    TODO: Integrar con sistema de logging estructurado.
    """
    limit = int(request.args.get('limit', 50))
    
    return jsonify({
        "status": "ok",
        "errors": [],
        "message": "Sistema de logging aún no implementado",
        "timestamp": datetime.now(timezone.utc).isoformat() + "Z"
    })
