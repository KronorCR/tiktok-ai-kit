"""
Flask application para API REST.
Endpoints: health, videos, metrics.
"""
from flask import Flask, jsonify
from flask_cors import CORS
import os

def create_app():
    """Factory para crear la app Flask."""
    app = Flask(__name__)
    
    # CORS: permitir requests desde cualquier origen
    # En producción: configurar origins específicos
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # Configuración
    app.config["JSON_SORT_KEYS"] = False
    app.config["JSONIFY_PRETTYPRINT_REGULAR"] = True
    
    # Registrar blueprints
    from src.api.routes.health import health_bp
    from src.api.routes.videos import videos_bp
    from src.api.routes.metrics import metrics_bp
    from src.api.routes.admin import admin_bp
    
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(videos_bp, url_prefix="/api")
    app.register_blueprint(metrics_bp, url_prefix="/api")
    app.register_blueprint(admin_bp, url_prefix="/api")
    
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
        return jsonify({
            "error": "Internal Server Error",
            "message": "Error interno del servidor",
            "status": 500
        }), 500
    
    return app

# Instancia para gunicorn
app = create_app()

# Para desarrollo con `python -m api.app`
if __name__ == "__main__":
    port = int(os.getenv("API_PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
