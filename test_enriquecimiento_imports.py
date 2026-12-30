#!/usr/bin/env python
"""
Test de imports para verificar que el router de enriquecimiento no tiene errores
"""
import sys
from pathlib import Path

# Agregar src y backend al path
sys.path.insert(0, str(Path(__file__).parent / "src"))
sys.path.insert(0, str(Path(__file__).parent))

try:
    print("1. Importando router de enriquecimiento...")
    from backend.routers import enriquecimiento
    print("   ✓ backend.routers.enriquecimiento OK")
    
    print("\n2. Verificando endpoints...")
    assert hasattr(enriquecimiento, 'router'), "Falta 'router' en enriquecimiento"
    print("   ✓ router existe")
    
    print("\n3. Importando módulo de enriquecimiento core...")
    from llm.enriquecimiento import enriquecer_ficha_con_frames
    print("   ✓ llm.enriquecimiento OK")
    
    print("\n4. Verificando función principal...")
    import inspect
    sig = inspect.signature(enriquecer_ficha_con_frames)
    params = list(sig.parameters.keys())
    assert 'ficha_maestra' in params, "Falta parámetro 'ficha_maestra'"
    assert 'video_id' in params, "Falta parámetro 'video_id'"
    print(f"   ✓ Función OK con parámetros: {params}")
    
    print("\n5. Verificando tipos LLM...")
    from llm.types import LLMRequest
    print("   ✓ LLMRequest OK")
    
    # Verificar que LLMRequest tiene image_paths
    req = LLMRequest(
        system_prompt="test",
        user_prompt="test",
        image_paths=["frame1.jpg"]
    )
    assert req.image_paths == ["frame1.jpg"], "image_paths no funciona"
    print("   ✓ image_paths soportado")
    
    print("\n✅ TODAS LAS VALIDACIONES PASARON")
    print("\n📦 Resumen:")
    print("   - backend/routers/enriquecimiento.py: OK")
    print("   - src/llm/enriquecimiento.py: OK")
    print("   - src/llm/types.py: OK (image_paths)")
    print("   - Todos los imports funcionan correctamente")
    
    sys.exit(0)
    
except ImportError as exc:
    print(f"\n❌ ERROR DE IMPORT: {exc}")
    print(f"   {exc.__class__.__name__}: {exc}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
    
except AssertionError as exc:
    print(f"\n❌ ERROR DE VALIDACIÓN: {exc}")
    sys.exit(1)
    
except Exception as exc:
    print(f"\n❌ ERROR INESPERADO: {exc}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
