"""
Endpoints de métricas (read-only sobre Fase 8).
"""
from flask import Blueprint, request, jsonify
from src.api.middleware.auth import require_api_key
from src.api.middleware.rate_limit import rate_limit_by_api_key
from src.llm.metrics import obtener_metricas_periodo
from datetime import datetime, timedelta, timezone

metrics_bp = Blueprint("metrics", __name__)

@metrics_bp.route("/metrics/overview", methods=["GET"])
@require_api_key
@rate_limit_by_api_key(limit=200)  # 200 consultas por hora
def metrics_overview():
    """
    GET /api/metrics/overview
    
    KPIs generales del orquestador LLM.
    
    Query params:
        ?days=7  # Últimos N días (default: 7)
    
    Response:
        {
            "period": {"start": "...", "end": "...", "days": 7},
            "summary": {
                "total_llamadas": 150,
                "tokens_totales": 25000,
                "latencia_promedio_ms": 2500,
                "tasa_exito": 95.3
            },
            "by_provider": {...}
        }
    """
    try:
        # Parámetros
        days = int(request.args.get("days", 7))
        
        # Período
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(days=days)
        
        # Obtener métricas
        metricas = obtener_metricas_periodo(
            start_date.isoformat() + "Z",
            end_date.isoformat() + "Z"
        )
        
        # Calcular KPIs
        total_llamadas = metricas["total_llamadas"]
        total_exitos = metricas["llamadas_exitosas"]
        total_errores = metricas["llamadas_error"]
        tasa_exito = (total_exitos / total_llamadas * 100) if total_llamadas > 0 else 0
        
        return jsonify({
            "period": {
                "start": start_date.isoformat() + "Z",
                "end": end_date.isoformat() + "Z",
                "days": days
            },
            "summary": {
                "total_llamadas": total_llamadas,
                "llamadas_exitosas": total_exitos,
                "llamadas_error": total_errores,
                "tokens_totales": metricas["tokens_totales"],
                "tokens_entrada": metricas["tokens_entrada"],
                "tokens_salida": metricas["tokens_salida"],
                "latencia_promedio_ms": metricas["latencia_promedio_ms"],
                "tasa_exito": round(tasa_exito, 2)
            },
            "by_provider": metricas["por_provider"],
            "by_step": metricas["por_paso"]
        })
        
    except Exception as e:
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e),
            "status": 500
        }), 500

@metrics_bp.route("/metrics/providers", methods=["GET"])
@require_api_key
def metrics_providers():
    """
    GET /api/metrics/providers
    
    Métricas agrupadas por proveedor LLM.
    
    Query params:
        ?days=7
    
    Response:
        {
            "period": {...},
            "providers": [
                {
                    "provider": "gemini",
                    "llamadas": 50,
                    "tokens": 10000,
                    "latencia_ms": 2100,
                    "tasa_exito": 100.0
                },
                ...
            ]
        }
    """
    try:
        days = int(request.args.get("days", 7))
        
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(days=days)
        
        metricas = obtener_metricas_periodo(
            start_date.isoformat() + "Z",
            end_date.isoformat() + "Z"
        )
        
        # Formatear por provider
        providers = []
        for provider, stats in metricas["por_provider"].items():
            exitos = stats["llamadas_exitosas"]
            total = stats["total_llamadas"]
            tasa_exito = (exitos / total * 100) if total > 0 else 0
            
            providers.append({
                "provider": provider,
                "llamadas": total,
                "llamadas_exitosas": exitos,
                "llamadas_error": stats["llamadas_error"],
                "tokens": stats["tokens_totales"],
                "tokens_entrada": stats["tokens_entrada"],
                "tokens_salida": stats["tokens_salida"],
                "latencia_promedio_ms": stats["latencia_promedio_ms"],
                "tasa_exito": round(tasa_exito, 2)
            })
        
        # Ordenar por llamadas (desc)
        providers.sort(key=lambda p: p["llamadas"], reverse=True)
        
        return jsonify({
            "period": {
                "start": start_date.isoformat() + "Z",
                "end": end_date.isoformat() + "Z",
                "days": days
            },
            "providers": providers
        })
        
    except Exception as e:
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e),
            "status": 500
        }), 500

@metrics_bp.route("/metrics/steps", methods=["GET"])
@require_api_key
def metrics_steps():
    """
    GET /api/metrics/steps
    
    Métricas agrupadas por paso LLM.
    
    Query params:
        ?days=7
    
    Response:
        {
            "period": {...},
            "steps": [
                {
                    "step": "historia",
                    "llamadas": 20,
                    "provider_principal": "gemini",
                    "latencia_ms": 2300,
                    "tasa_exito": 100.0
                },
                ...
            ]
        }
    """
    try:
        days = int(request.args.get("days", 7))
        
        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(days=days)
        
        metricas = obtener_metricas_periodo(
            start_date.isoformat() + "Z",
            end_date.isoformat() + "Z"
        )
        
        # Formatear por paso
        steps = []
        for step, stats in metricas["por_paso"].items():
            exitos = stats["llamadas_exitosas"]
            total = stats["total_llamadas"]
            tasa_exito = (exitos / total * 100) if total > 0 else 0
            
            # Provider principal (el más usado en este paso)
            provider_principal = max(
                stats["por_provider"].items(),
                key=lambda x: x[1]["total_llamadas"]
            )[0] if stats["por_provider"] else "N/A"
            
            steps.append({
                "step": step,
                "llamadas": total,
                "llamadas_exitosas": exitos,
                "llamadas_error": stats["llamadas_error"],
                "provider_principal": provider_principal,
                "latencia_promedio_ms": stats["latencia_promedio_ms"],
                "tasa_exito": round(tasa_exito, 2),
                "providers": stats["por_provider"]
            })
        
        # Ordenar por llamadas (desc)
        steps.sort(key=lambda s: s["llamadas"], reverse=True)
        
        return jsonify({
            "period": {
                "start": start_date.isoformat() + "Z",
                "end": end_date.isoformat() + "Z",
                "days": days
            },
            "steps": steps
        })
        
    except Exception as e:
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e),
            "status": 500
        }), 500
