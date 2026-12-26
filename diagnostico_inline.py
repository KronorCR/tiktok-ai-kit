#!/usr/bin/env python3
"""Diagnóstico inline - consulta Turso y genera reporte."""
import os
import sys

# Verificar credenciales
db_url = os.getenv("TURSO_DATABASE_URL")
auth_token = os.getenv("TURSO_AUTH_TOKEN")

if not db_url or not auth_token:
    print("ERROR: Faltan variables TURSO_DATABASE_URL o TURSO_AUTH_TOKEN")
    sys.exit(1)

print(f"Conectando a: {db_url[:30]}...")

try:
    import libsql_experimental as libsql
    print("✓ libsql_experimental importado")
except ImportError:
    print("ERROR: libsql_experimental no está instalado")
    print("Ejecuta: pip install libsql-experimental")
    sys.exit(1)

try:
    # Conectar
    conn = libsql.connect("turso.db", sync_url=db_url, auth_token=auth_token)
    conn.sync()
    cursor = conn.cursor()
    print("✓ Conectado a Turso")
    
    # Buscar sesiones con melón/fruta
    cursor.execute("""
        SELECT session_name, created_at, updated_at 
        FROM sessions 
        WHERE session_name LIKE '%melón%' 
           OR session_name LIKE '%fruta%'
           OR session_name LIKE '%amarilla%'
        ORDER BY updated_at DESC 
        LIMIT 5
    """)
    
    sessions = cursor.fetchall()
    print(f"\n✓ Encontradas {len(sessions)} sesiones:")
    for s in sessions:
        print(f"  - {s[0][:60]}... (updated: {s[2]})")
    
    if not sessions:
        print("\nNo se encontraron sesiones con melón/fruta/amarilla")
        sys.exit(0)
    
    # Analizar la más reciente
    target_name = sessions[0][0]
    print(f"\n--- Analizando sesión: {target_name[:80]}... ---\n")
    
    # 1. version_elegida
    cursor.execute("""
        SELECT personajes FROM version_elegida 
        WHERE session_name = ?
    """, (target_name,))
    ve = cursor.fetchone()
    
    if ve and ve[0]:
        import json
        personajes_ve = json.loads(ve[0])
        print(f"✓ version_elegida.personajes:")
        for p in personajes_ve:
            print(f"  - {p.get('nombre')}: especie={p.get('especie', 'N/A')}")
    
    # 2. breakdown
    cursor.execute("""
        SELECT characters FROM breakdown 
        WHERE session_name = ?
    """, (target_name,))
    bd = cursor.fetchone()
    
    if bd and bd[0]:
        chars_bd = json.loads(bd[0])
        print(f"\n✓ breakdown.characters:")
        for c in chars_bd:
            print(f"  - {c.get('nombre')}: especie={c.get('especie', 'N/A')}")
    
    # 3. personajes_completos
    cursor.execute("""
        SELECT nombre, prompt_visual_final FROM personajes_completos 
        WHERE session_name = ?
    """, (target_name,))
    pcs = cursor.fetchall()
    
    print(f"\n✓ personajes_completos ({len(pcs)} registros):")
    for pc in pcs:
        tiene_fondo = "fondo blanco" in pc[1].lower() if pc[1] else False
        print(f"  - {pc[0]}: {'✓' if tiene_fondo else '✗'} fondo blanco")
    
    # 4. escenarios_completos
    cursor.execute("""
        SELECT nombre, prompt_visual_final FROM escenarios_completos 
        WHERE session_name = ?
    """, (target_name,))
    ecs = cursor.fetchall()
    
    print(f"\n✓ escenarios_completos ({len(ecs)} registros):")
    for ec in ecs:
        tiene_fondo = "fondo blanco" in ec[1].lower() if ec[1] else False
        tiene_char = any(pc[0].lower() in ec[1].lower() for pc in pcs) if ec[1] else False
        status = "✗ PROBLEMA" if tiene_fondo or tiene_char else "✓ OK"
        print(f"  - {ec[0]}: {status} (fondo={tiene_fondo}, char={tiene_char})")
    
    print("\n--- Diagnóstico completado ---")
    
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
finally:
    if 'conn' in locals():
        conn.close()
