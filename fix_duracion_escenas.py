#!/usr/bin/env python3
"""
fix_duracion_escenas.py - Mejora el prompt del LLM para forzar número correcto de escenas.

Cambios:
1. Mejora prompt de sistema (línea ~770)
2. Mejora prompt de usuario (línea ~825)
3. Agrega enfoque de validación más estricta

Uso:
    python fix_duracion_escenas.py
"""

import re
from pathlib import Path

# Rutas
SRC_LLM_STEPS = Path("src/llm/steps.py")

def apply_fix():
    """Aplica los cambios al archivo steps.py"""

    if not SRC_LLM_STEPS.exists():
        print(f"❌ Error: No se encontró {SRC_LLM_STEPS}")
        return False

    content = SRC_LLM_STEPS.read_text(encoding="utf-8")
    original_content = content

    # ━━━ CAMBIO 1: Mejorar prompt de sistema (línea ~770) ━━━
    old_pattern_1 = r'(\+ negativas_desglose\s*\n\s*\+ f"Duración total objetivo: {duracion_s}s\. Número de escenas: {num_escenas}\\.\\n")'

    new_text_1 = (
        r'+ negativas_desglose\n'
        r'        + f"⚠️ NÚMERO DE ESCENAS OBLIGATORIO: Debes generar EXACTAMENTE {num_escenas} escenas (tolerancia ±1).\\n"\n'
        r'        f"Duración total objetivo: {duracion_s}s. Cada escena debe durar entre 6-8s (ideal 6-7s).\\n"\n'
        r'        f"CRÍTICO: NO generes menos de {max(4, num_escenas - 1)} ni más de {min(36, num_escenas + 1)} escenas.\\n"'
    )

    content = re.sub(old_pattern_1, new_text_1, content)

    # ━━━ CAMBIO 2: Mejorar prompt de usuario (línea ~825) ━━━
    old_pattern_2 = r'(\+ f"Genera el desglose con {num_escenas} escenas cubriendo toda la historia, ")'

    new_text_2 = (
        r'+ f"⚠️ IMPORTANTE: Genera el desglose con EXACTAMENTE {num_escenas} escenas (ni más ni menos, tolerancia ±1). "\n'
        r'        f"Cada escena cubre una parte de la historia. Total: {num_escenas} escenas cubriendo toda la historia, "'
    )

    content = re.sub(old_pattern_2, new_text_2, content)

    # Verificar si hubo cambios
    if content == original_content:
        print("⚠️ Advertencia: No se detectaron cambios. Posiblemente el archivo ya fue modificado o el patrón no coincide.")
        print("\n📝 Patrones buscados:")
        print(f"  1. {old_pattern_1[:80]}...")
        print(f"  2. {old_pattern_2[:80]}...")
        return False

    # Guardar cambios
    SRC_LLM_STEPS.write_text(content, encoding="utf-8")

    print("✅ Cambios aplicados exitosamente a src/llm/steps.py")
    print("\n📋 Resumen de cambios:")
    print("  ✓ Prompt de sistema: agregado énfasis en número de escenas")
    print("  ✓ Prompt de usuario: agregada advertencia CRÍTICA")
    print("\n⏭️ Próximo paso: Reiniciar servidor FastAPI para aplicar cambios")

    return True

if __name__ == "__main__":
    print("🔧 Aplicando Fix A: Forzar número correcto de escenas\n")
    success = apply_fix()

    if success:
        print("\n✅ ¡Fix aplicado! Ahora reinicia el servidor:")
        print("   Ctrl+C para detener")
        print("   python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000")
    else:
        print("\n❌ Fix no aplicado. Revisa los mensajes de error arriba.")
        print("\n🔍 Si el patrón no coincide, puedes aplicar manualmente:")
        print("\n   ARCHIVO: src/llm/steps.py")
        print("   LÍNEA ~770: Busca 'Duración total objetivo' y reemplaza con:")
        print('   + f"⚠️ NÚMERO DE ESCENAS OBLIGATORIO: Debes generar EXACTAMENTE {num_escenas} escenas (tolerancia ±1).\\n"')
        print('   f"Duración total objetivo: {duracion_s}s. Cada escena debe durar entre 6-8s (ideal 6-7s).\\n"')
        print('   f"CRÍTICO: NO generes menos de {max(4, num_escenas - 1)} ni más de {min(36, num_escenas + 1)} escenas.\\n"')
