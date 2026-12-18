"""
Punto de entrada para ejecutar la API Flask.

Desarrollo:
    python run_api.py

Producción con gunicorn:
    gunicorn -w 4 -b 0.0.0.0:5000 run_api:app
"""
import sys
from pathlib import Path

# Añadir src/ al path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from api.app import create_app

app = create_app()

if __name__ == "__main__":
    import os
    port = int(os.getenv("API_PORT", 5000))
    debug = os.getenv("FLASK_ENV") == "development"
    
    print(f"🚀 TikTok AI Kit API")
    print(f"   Puerto: {port}")
    print(f"   Debug: {debug}")
    print(f"   Endpoints: http://localhost:{port}/api/health")
    print()
    
    app.run(host="0.0.0.0", port=port, debug=debug)
