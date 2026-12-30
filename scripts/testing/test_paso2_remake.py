"""
Test manual de endpoints de Paso 2 Remake
"""
import requests
import json

BASE_URL = "http://localhost:8000"

print("🧪 Testing Paso 2 Remake endpoints...\n")

# 1. Health check
print("1. Health check...")
try:
    r = requests.get(f"{BASE_URL}/health", timeout=5)
    print(f"   ✅ Status: {r.status_code}")
    print(f"   Response: {r.json()}\n")
except Exception as e:
    print(f"   ❌ Error: {e}\n")
    exit(1)

# 2. Prompt de extracción
print("2. GET /api/historia/prompt-extraccion-gemini")
try:
    r = requests.get(f"{BASE_URL}/api/historia/prompt-extraccion-gemini", timeout=5)
    print(f"   ✅ Status: {r.status_code}")
    data = r.json()
    prompt = data.get("prompt", "")
    print(f"   Prompt length: {len(prompt)} caracteres")
    print(f"   First 100 chars: {prompt[:100]}...\n")
except Exception as e:
    print(f"   ❌ Error: {e}\n")

# 3. Extraer frames (necesita video real)
print("3. GET /api/historia/extraer-frames")
print("   ⏭️  Skipped (requiere video seleccionado en Paso 0)\n")

# 4. Generar versiones remake (necesita ficha JSON)
print("4. POST /api/historia/generar-versiones-remake")
print("   ⏭️  Skipped (requiere ficha JSON de Gemini)\n")

print("✅ Tests básicos completados. Verifica en el navegador:")
print("   http://localhost:8000")
