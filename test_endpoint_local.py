"""Test local del endpoint generar-ideas para debug"""
import sys
from pathlib import Path

# Agregar src/ al path
sys.path.insert(0, str(Path(__file__).parent / "src"))

print("=== TEST LOCAL ENDPOINT GENERAR-IDEAS ===\n")

# Test 1: Import
print("1. Probando import...")
try:
    from historia import _generar_3_ideas
    print("   ✓ Import exitoso\n")
except Exception as e:
    print(f"   ✗ Error: {e}\n")
    sys.exit(1)

# Test 2: Verificar .env
print("2. Verificando .env...")
import os
from dotenv import load_dotenv
load_dotenv()

groq_key = os.getenv("GROQ_API_KEY")
gemini_key = os.getenv("GEMINI_API_KEY")

if groq_key:
    print(f"   ✓ GROQ_API_KEY: {groq_key[:10]}...")
else:
    print("   ✗ GROQ_API_KEY no encontrada")

if gemini_key:
    print(f"   ✓ GEMINI_API_KEY: {gemini_key[:10]}...")
else:
    print("   ✗ GEMINI_API_KEY no encontrada")

print()

# Test 3: Llamar función directamente
print("3. Llamando _generar_3_ideas(estilo='terror')...")
print("   (Esto puede tardar 5-10 segundos...)\n")

try:
    ideas = _generar_3_ideas("terror")
    print("   ✓ Éxito!\n")
    print("   Ideas generadas:")
    for i, idea in enumerate(ideas, 1):
        print(f"     {i}. {idea}")
    print()
except Exception as e:
    print(f"   ✗ Error: {e}\n")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("=== TEST COMPLETO EXITOSO ===")
