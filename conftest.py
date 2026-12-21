"""conftest.py -- Configuración de pytest para tests del proyecto."""
import sys
from pathlib import Path

# Añadir src/ al path para que tests puedan importar módulos
_src = Path(__file__).parent / "src"
if str(_src) not in sys.path:
    sys.path.insert(0, str(_src))

# Configurar imports compartidos
from shared_imports import setup_imports
setup_imports()
