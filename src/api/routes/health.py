"""
Endpoints de health check y status del sistema.
"""
from flask import Blueprint, jsonify
from src.api.middleware.rate_limit import rate_limit_by_ip
from datetime import datetime, timezone
import psutil
import os

health_bp = Blueprint("health", __name__)

@health_bp.route("/health", methods=["GET"])
@rate_limit_by_ip(limit=300)  # 300 pings por hora por IP
def health_check():
    """
    Health check básico.
    Responde 200 si la API está viva.
    """
    return jsonify({
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
        "version": "1.0.0"
    })

@health_bp.route("/status", methods=["GET"])
@rate_limit_by_ip(limit=300)  # 300 checks por hora por IP
def system_status():
    """
    Estado detallado del sistema.
    Incluye métricas de CPU, RAM, disco.
    """
    # Métricas del sistema
    cpu_percent = psutil.cpu_percent(interval=0.1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    
    # Verificar si hay Turso configurado
    turso_configured = bool(
        os.getenv("TURSO_DATABASE_URL") and 
        os.getenv("TURSO_AUTH_TOKEN")
    )
    
    # Verificar LLM providers
    providers = {
        "gemini": bool(os.getenv("GEMINI_API_KEY")),
        "deepseek": bool(os.getenv("DEEPSEEK_API_KEY")),
        "cohere": bool(os.getenv("COHERE_API_KEY")),
    }
    
    return jsonify({
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
        "version": "1.0.0",
        "system": {
            "cpu_percent": cpu_percent,
            "memory": {
                "total_gb": round(memory.total / (1024**3), 2),
                "available_gb": round(memory.available / (1024**3), 2),
                "percent": memory.percent
            },
            "disk": {
                "total_gb": round(disk.total / (1024**3), 2),
                "free_gb": round(disk.free / (1024**3), 2),
                "percent": disk.percent
            }
        },
        "services": {
            "database": "turso" if turso_configured else "sqlite",
            "llm_providers": providers,
            "providers_count": sum(providers.values())
        }
    })
