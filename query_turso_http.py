#!/usr/bin/env python3
"""Query Turso via HTTP API - no libsql needed."""
import os
import json
import urllib.request
import urllib.error

db_url = os.getenv("TURSO_DATABASE_URL", "")
auth_token = os.getenv("TURSO_AUTH_TOKEN", "")

if not db_url or not auth_token:
    print("ERROR: Missing TURSO_DATABASE_URL or TURSO_AUTH_TOKEN")
    exit(1)

# Convert libsql:// to https://
http_url = db_url.replace("libsql://", "https://")
api_endpoint = f"{http_url}/v2/pipeline"

def query(sql, params=None):
    """Execute SQL query via Turso HTTP API."""
    payload = {
        "requests": [
            {
                "type": "execute",
                "stmt": {"sql": sql, "args": params or []}
            },
            {"type": "close"}
        ]
    }
    
    headers = {
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    }
    
    req = urllib.request.Request(
        api_endpoint,
        data=json.dumps(payload).encode('utf-8'),
        headers=headers,
        method='POST'
    )
    
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode('utf-8'))
            return result
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code}: {e.read().decode('utf-8')}")
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None

print(f"Conectando a: {http_url[:50]}...")

# 1. Buscar sesiones con melón/fruta
print("\n=== Buscando sesiones ===")
result = query("""
    SELECT session_name, created_at, updated_at 
    FROM sessions 
    WHERE session_name LIKE '%melón%' 
       OR session_name LIKE '%fruta%'
       OR session_name LIKE '%amarilla%'
    ORDER BY updated_at DESC 
    LIMIT 5
""")

if not result or 'results' not in result or not result['results']:
    print("No se pudieron obtener resultados")
    exit(1)

rows = result['results'][0].get('response', {}).get('result', {}).get('rows', [])
print(f"Encontradas {len(rows)} sesiones:")
for row in rows:
    print(f"  - {row[0][:70]}...")

if not rows:
    print("No hay sesiones de melón/fruta")
    exit(0)

target_name = rows[0][0]
print(f"\n=== Analizando: {target_name[:80]}... ===\n")

# 2. version_elegida.personajes
print("--- version_elegida.personajes ---")
result = query("SELECT personajes FROM version_elegida WHERE session_name = ?", [target_name])
if result and result['results']:
    ve_data = result['results'][0].get('response', {}).get('result', {}).get('rows', [])
    if ve_data and ve_data[0][0]:
        personajes_ve = json.loads(ve_data[0][0])
        for p in personajes_ve:
            print(f"  {p.get('nombre')}: especie={p.get('especie', 'N/A')}")

# 3. breakdown.characters
print("\n--- breakdown.characters ---")
result = query("SELECT characters FROM breakdown WHERE session_name = ?", [target_name])
if result and result['results']:
    bd_data = result['results'][0].get('response', {}).get('result', {}).get('rows', [])
    if bd_data and bd_data[0][0]:
        chars_bd = json.loads(bd_data[0][0])
        for c in chars_bd:
            print(f"  {c.get('nombre')}: especie={c.get('especie', 'N/A')}")

# 4. personajes_completos
print("\n--- personajes_completos ---")
result = query("SELECT nombre, prompt_visual_final FROM personajes_completos WHERE session_name = ?", [target_name])
if result and result['results']:
    pc_rows = result['results'][0].get('response', {}).get('result', {}).get('rows', [])
    print(f"{len(pc_rows)} personajes:")
    for pc in pc_rows:
        nombre, prompt = pc[0], pc[1] or ""
        tiene_fondo = "fondo blanco" in prompt.lower() or "white background" in prompt.lower()
        print(f"  {nombre}: {'✓' if tiene_fondo else '✗'} fondo blanco")
        if not tiene_fondo and len(prompt) > 50:
            print(f"    (prompt: {prompt[:100]}...)")

# 5. escenarios_completos
print("\n--- escenarios_completos ---")
result = query("SELECT nombre, prompt_visual_final FROM escenarios_completos WHERE session_name = ?", [target_name])
if result and result['results']:
    ec_rows = result['results'][0].get('response', {}).get('result', {}).get('rows', [])
    print(f"{len(ec_rows)} escenarios:")
    
    # Nombres de personajes para detectar contaminación
    if 'pc_rows' in locals():
        char_names = [pc[0].lower() for pc in pc_rows]
    else:
        char_names = []
    
    for ec in ec_rows:
        nombre, prompt = ec[0], ec[1] or ""
        tiene_fondo = "fondo blanco" in prompt.lower() or "white background" in prompt.lower()
        tiene_char = any(cn in prompt.lower() for cn in char_names) if char_names else False
        
        status = "✗ PROBLEMA" if tiene_fondo or tiene_char else "✓ OK"
        print(f"  {nombre}: {status}")
        if tiene_fondo:
            print(f"    ⚠️  Contiene 'fondo blanco'")
        if tiene_char:
            print(f"    ⚠️  Contiene nombre de personaje")
        if tiene_fondo or tiene_char:
            print(f"    (prompt: {prompt[:150]}...)")

print("\n=== Diagnóstico completado ===")
