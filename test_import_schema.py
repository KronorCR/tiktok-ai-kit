"""
Test: verificar qué schema está importando uvicorn
"""
import sys
from pathlib import Path

# Simular el import path de uvicorn
sys.path.insert(0, str(Path(__file__).parent))

print("=" * 70)
print("TEST: Importando backend.models.schemas como lo hace uvicorn")
print("=" * 70)

from backend.models.schemas import SessionCreateRequest

schema = SessionCreateRequest.model_json_schema()
fields = SessionCreateRequest.model_fields

print("\n1. Campo 'modo':")
print(f"   Type: {fields['modo'].annotation}")
print(f"   Default: {fields['modo'].default}")
print(f"   Required: {fields['modo'].is_required()}")

print("\n2. Campo 'idioma':")
idioma_schema = schema['properties']['idioma']
print(f"   Default: {idioma_schema.get('default')}")
print(f"   Min length: {idioma_schema.get('minLength')}")
print(f"   Max length: {idioma_schema.get('maxLength')}")

print("\n3. Test de creación:")
try:
    req = SessionCreateRequest(modo=None, idioma="es-419", duracion_s=72)
    print(f"   ✓ OK: {req.model_dump()}")
except Exception as e:
    print(f"   ✗ ERROR: {e}")

print("\n4. Archivo fuente:")
import inspect
print(f"   {inspect.getfile(SessionCreateRequest)}")

print("\n" + "=" * 70)
