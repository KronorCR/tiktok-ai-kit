"""
Flask application para API REST.
Endpoints: health, videos, metrics.
"""
from flask import Flask, jsonify
from flask_cors import CORS
import os
import sys
from pathlib import Path

def create_app():
    """Factory para crear la app Flask."""
    # Añadir /app/src a sys.path para que db_cloud y llm.* funcionen
    # (mismo comportamiento que Streamlit)
    src_dir = Path(__file__).resolve().parent.parent
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))
    
    app = Flask(__name__)
    
    # Inicializar Sentry
    from src.api.monitoring.sentry_init import init_sentry
    init_sentry(app)
    
    # Request ID middleware
    from src.api.middleware.request_id import request_id_middleware
    request_id_middleware(app)
    
    # CORS: permitir requests desde cualquier origen
    # En producción: configurar origins específicos
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # Configuración
    app.config["JSON_SORT_KEYS"] = False
    app.config["JSONIFY_PRETTYPRINT_REGULAR"] = True
    
    # Swagger UI
    from flask_swagger_ui import get_swaggerui_blueprint
    SWAGGER_URL = "/api/docs"
    API_URL = "/api/openapi.yaml"
    swaggerui_blueprint = get_swaggerui_blueprint(
        SWAGGER_URL,
        API_URL,
        config={'app_name': "TikTok AI Kit API"}
    )
    app.register_blueprint(swaggerui_blueprint, url_prefix=SWAGGER_URL)
    
    # Servir openapi.yaml
    @app.route("/api/openapi.yaml")
    def openapi_spec():
        import yaml
        from flask import send_file
        spec_path = os.path.join(os.path.dirname(__file__), "openapi.yaml")
        return send_file(spec_path, mimetype="text/yaml")
    
    # Registrar blueprints
    from src.api.routes.health import health_bp
    from src.api.routes.videos import videos_bp
    from src.api.routes.metrics import metrics_bp
    from src.api.routes.admin import admin_bp
    from src.api.routes.keys import keys_bp
    from src.api.routes.setup import setup_bp
    
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(videos_bp, url_prefix="/api")
    app.register_blueprint(metrics_bp, url_prefix="/api")
    app.register_blueprint(admin_bp, url_prefix="/api")
    app.register_blueprint(keys_bp, url_prefix="/api")
    app.register_blueprint(setup_bp, url_prefix="/api")
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "error": "Not Found",
            "message": "El endpoint solicitado no existe",
            "status": 404
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        # Reportar a Sentry si está configurado
        from src.api.monitoring.sentry_init import capture_exception
        from src.api.monitoring.alerts import alert_error
        from src.api.middleware.request_id import get_request_id
        
        capture_exception(error, context={
            "handler": "500_error_handler",
            "request_id": get_request_id()
        })
        
        # Enviar alerta por email si está configurado
        alert_error(error, context={
            "request_id": get_request_id(),
            "path": request.path if request else "unknown",
            "method": request.method if request else "unknown"
        })
        
        return jsonify({
            "error": "Internal Server Error",
            "message": "Error interno del servidor",
            "status": 500,
            "request_id": get_request_id()
        }), 500
    
    return app

# Instancia para gunicorn
app = create_app()

# Para desarrollo con `python -m api.app`
if __name__ == "__main__":
    port = int(os.getenv("API_PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
