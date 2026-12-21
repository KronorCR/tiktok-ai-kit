"""
Configuración centralizada de imports para servicios compartidos.
Llamar ANTES de importar módulos de src/llm, src/db_cloud, etc.

Reemplaza hacks dispersos de sys.path en:
- src/api/app.py
- src/app_v2.py
- conftest.py

Uso:
    from shared_imports import setup_imports
    setup_imports()
    
    # Ahora imports funcionan:
    from llm.orchestrator import call
    from db_cloud import get_conn
"""
import sys
from pathlib import Path

_SETUP_DONE = False

def setup_imports():
    """
    Añade src/ a sys.path si no está presente.
    
    Idempotente: se puede llamar múltiples veces sin duplicar paths.
    """
    global _SETUP_DONE
    
    if _SETUP_DONE:
        return
    
    # Detectar src/ relativo a este archivo
    src_dir = Path(__file__).parent
    src_str = str(src_dir)
    
    if src_str not in sys.path:
        sys.path.insert(0, src_str)
    
    _SETUP_DONE = True
    
def is_setup_done():
    """Verificar si setup_imports() ya fue llamado."""
    return _SETUP_DONE
