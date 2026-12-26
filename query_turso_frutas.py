#!/usr/bin/env python3
"""
Consulta base de datos Turso para diagnóstico de sesión frutas/melón
Requiere: pip install libsql-experimental
"""
import os
import json
from datetime import datetime

try:
    import libsql_experimental as libsql
except ImportError:
    print("❌ ERROR: libsql-experimental no está instalado")
    print("Instalar con: pip install libsql-experimental")
    exit(1)

# Credenciales Turso desde variables de entorno (configurar en Railway)
TURSO_DATABASE_URL = os.getenv("TURSO_DATABASE_URL")
TURSO_AUTH_TOKEN = os.getenv("TURSO_AUTH_TOKEN")

if not TURSO_DATABASE_URL or not TURSO_AUTH_TOKEN:
    print("❌ ERROR: Variables de entorno no configuradas")
    print("Requeridas:")
    print("  - TURSO_DATABASE_URL")
    print("  - TURSO_AUTH_TOKEN")
    print("\nEn Railway, agregar estas variables de entorno en Settings > Environment")
    exit(1)

print("=" * 80)
print("DIAGNÓSTICO COMPLETO — SESIÓN FRUTAS/MELÓN")
print("=" * 80)
print(f"\nConectando a Turso...")
print(f"URL: {TURSO_DATABASE_URL[:50]}...")

try:
    # Conectar a Turso
    conn = libsql.connect(
        database=TURSO_DATABASE_URL,
        auth_token=TURSO_AUTH_TOKEN
    )
    cursor = conn.cursor()
    print("✅ Conexión exitosa\n")
    
except Exception as e:
    print(f"❌ ERROR al conectar: {e}")
    exit(1)

# 1. Buscar sesión de frutas/melón
print("=" * 80)
print("[1] BUSCANDO SESIÓN DE FRUTAS/MELÓN")
print("=" * 80)

cursor.execute("""
    SELECT session_id, nombre, created_at, updated_at 
    FROM sessions 
    WHERE nombre LIKE '%melón%' OR nombre LIKE '%fruta%' OR nombre LIKE '%amaril%'
       OR nombre LIKE '%Melón%' OR nombre LIKE '%Fruta%' OR nombre LIKE '%Amaril%'
    ORDER BY updated_at DESC 
    LIMIT 5
""")

sessions = cursor.fetchall()

if not sessions:
    print("⚠️  No se encontraron sesiones con melón/fruta/amarillo")
    print("\nBuscando últimas 5 sesiones...")
    
    cursor.execute("""
        SELECT session_id, nombre, updated_at 
        FROM sessions 
        ORDER BY updated_at DESC 
        LIMIT 5
    """)
    
    recent = cursor.fetchall()
    print("\nÚltimas 5 sesiones en Turso:")
    for i, r in enumerate(recent, 1):
        print(f"  {i}. {r[0][:12]}... | {r[1][:60]} | {r[2]}")
    
    # Usar la más reciente
    if recent:
        session_id = recent[0][0]
        print(f"\n⚠️  Usando sesión más reciente: {session_id}")
        sessions = [recent[0] + (None,)]  # Agregar columna faltante
    else:
        print("❌ No hay sesiones en la base de datos")
        exit(0)
else:
    print(f"✅ Encontradas {len(sessions)} sesión(es) con melón/fruta\n")
    for i, s in enumerate(sessions, 1):
        print(f"{i}. ID: {s[0]}")
        print(f"   Nombre: {s[1]}")
        print(f"   Creado: {s[2]}")
        print(f"   Actualizado: {s[3]}")
        print()
    
    session_id = sessions[0][0]

# 2. Obtener datos completos de la sesión
print("=" * 80)
print(f"[2] DATOS COMPLETOS — {session_id}")
print("=" * 80)

cursor.execute("SELECT data FROM sessions WHERE session_id = ?", (session_id,))
result = cursor.fetchone()

if not result:
    print(f"❌ No se encontraron datos para {session_id}")
    exit(1)

data_json = result[0]
data = json.loads(data_json)

# 3. ANÁLISIS: VERSION ELEGIDA
print("\n" + "─" * 80)
print("VERSION_ELEGIDA")
print("─" * 80)

if 'version_elegida' in data:
    ve = data['version_elegida']
    print(f"✅ Existe version_elegida")
    print(f"\nTesis: {ve.get('tesis', 'N/A')[:100]}...")
    print(f"Modo: {ve.get('modo', 'N/A')}")
    print(f"Estilo ID: {ve.get('estilo_id', 'N/A')}")
    print(f"Duración objetivo: {ve.get('duracion_objetivo_s', 'N/A')}s")
    print(f"Duración sugerida: {ve.get('duracion_sugerida_s', 'N/A')}s")
    
    personajes_ve = ve.get('personajes', [])
    print(f"\n📊 Personajes ({len(personajes_ve)}):")
    for i, p in enumerate(personajes_ve, 1):
        print(f"  {i}. ID={p.get('id', '?')} | Nombre={p.get('nombre', '?')} | Especie=\"{p.get('especie', '?')}\"")
else:
    print("❌ NO existe version_elegida")

# 4. ANÁLISIS: BREAKDOWN
print("\n" + "─" * 80)
print("BREAKDOWN")
print("─" * 80)

if 'breakdown' in data:
    bd = data['breakdown']
    print(f"✅ Existe breakdown")
    print(f"\n📊 Resumen:")
    print(f"  Escenas: {len(bd.get('scenes', []))}") 
    print(f"  Total segundos: {bd.get('total_seconds', 'N/A')}")
    print(f"  Objetivo duracion: {bd.get('target_duration_seconds', 'N/A')}")
    
    characters_bd = bd.get('characters', [])
    print(f"\n📊 Personajes en characters ({len(characters_bd)}):")
    for i, c in enumerate(characters_bd, 1):
        print(f"  {i}. ID={c.get('id', '?')} | Name={c.get('name', '?')} | Especie=\"{c.get('especie', '?')}\"")
    
    # Verificar divergencias entre version_elegida y breakdown
    if 'version_elegida' in data:
        print(f"\n🔍 VERIFICACIÓN: Especies version_elegida vs breakdown")
        ve_especies = {p.get('id'): p.get('especie') for p in data['version_elegida'].get('personajes', [])}
        bd_especies = {c.get('id'): c.get('especie') for c in characters_bd}
        
        for pid in ve_especies:
            ve_esp = ve_especies.get(pid)
            bd_esp = bd_especies.get(pid)
            if ve_esp != bd_esp:
                print(f"  ⚠️  DIVERGENCIA {pid}: version=\"{ve_esp}\" vs breakdown=\"{bd_esp}\"")
            else:
                print(f"  ✅ {pid}: \"{ve_esp}\" (coinciden)")
    
    # Primeras 3 escenas
    scenes = bd.get('scenes', [])
    print(f"\n📋 Primeras 3 escenas:")
    for i, scene in enumerate(scenes[:3], 1):
        scene_id = scene.get('id', '?')
        action = scene.get('action', 'N/A')[:60]
        duration = scene.get('duration_sec', '?')
        chars = scene.get('characters_present', [])
        print(f"\n  Escena {scene_id}:")
        print(f"    Action: {action}...")
        print(f"    Duración: {duration}s")
        print(f"    Personajes: {chars}")
        
        # Diálogos
        dialogues = scene.get('dialogues', [])
        if dialogues:
            print(f"    Diálogos ({len(dialogues)}):")
            for d in dialogues[:2]:
                char_id = d.get('character_id', '?')
                text = d.get('text', '')[:50]
                print(f"      - {char_id}: \"{text}...\"")
    
    # Divergencias guardadas
    if '_divergencias' in bd:
        divs = bd['_divergencias']
        print(f"\n⚠️  DIVERGENCIAS GUARDADAS: {len(divs)}")
        for i, d in enumerate(divs, 1):
            print(f"  {i}. Tipo: {d.get('tipo', '?')}")
            print(f"     {d.get('descripcion', 'N/A')}")
            print(f"     Severidad: {d.get('severidad', '?')}")
    else:
        print(f"\n✅ Sin divergencias guardadas")
        
else:
    print("❌ NO existe breakdown")

# 5. ANÁLISIS: PERSONAJES COMPLETOS
print("\n" + "─" * 80)
print("PERSONAJES_COMPLETOS")
print("─" * 80)

if 'personajes_completos' in data:
    pc = data['personajes_completos']
    print(f"✅ Existen {len(pc)} personaje(s) completo(s)")
    
    for i, p in enumerate(pc, 1):
        pid = p.get('id', '?')
        nombre = p.get('nombre', '?')
        especie = p.get('especie', '?')
        ancla = p.get('ancla_consistencia', 'N/A')
        pvf = p.get('prompt_visual_final', '')
        
        print(f"\n  [{i}] {nombre} (ID={pid}, especie=\"{especie}\")")
        print(f"      Ancla ({len(ancla)} chars): {ancla[:80]}...")
        print(f"      Prompt visual ({len(pvf)} chars):")
        
        # Verificar si contiene "fondo blanco" o "white background"
        tiene_fondo_blanco = 'blanco' in pvf.lower() or 'white background' in pvf.lower()
        if tiene_fondo_blanco:
            print(f"      ✅ Contiene 'fondo blanco' / 'white background'")
        else:
            print(f"      ⚠️  NO contiene 'fondo blanco'")
        
        print(f"      Inicio: {pvf[:120]}...")
        
        # Verificar coherencia especie en ancla
        if especie.lower() in ancla.lower():
            print(f"      ✅ Ancla menciona especie \"{especie}\"")
        else:
            print(f"      ⚠️  Ancla NO menciona especie \"{especie}\"")
else:
    print("❌ NO existen personajes_completos")

# 6. ANÁLISIS: ESCENARIOS COMPLETOS
print("\n" + "─" * 80)
print("ESCENARIOS_COMPLETOS")
print("─" * 80)

if 'escenarios_completos' in data:
    ec = data['escenarios_completos']
    print(f"✅ Existen {len(ec)} escenario(s) completo(s)")
    
    for i, e in enumerate(ec, 1):
        nombre = e.get('nombre', '?')
        desc = e.get('descripcion_visual', 'N/A')
        pvf = e.get('prompt_visual_final', '')
        
        print(f"\n  [{i}] {nombre}")
        print(f"      Descripción ({len(desc)} chars): {desc[:80]}...")
        print(f"      Prompt visual ({len(pvf)} chars):")
        
        # VERIFICAR SI ESCENARIO INCLUYE "FONDO BLANCO" (NO DEBERÍA)
        tiene_fondo_blanco = 'blanco' in pvf.lower() or 'white background' in pvf.lower()
        if tiene_fondo_blanco:
            print(f"      ❌ ERROR: Escenario contiene 'fondo blanco' (NO DEBERÍA)")
        else:
            print(f"      ✅ NO contiene 'fondo blanco' (correcto)")
        
        # VERIFICAR SI ESCENARIO INCLUYE PERSONAJES
        personajes_incluidos = []
        if 'personajes_completos' in data:
            for p in data['personajes_completos']:
                nombre_p = p.get('nombre', '')
                if nombre_p.lower() in pvf.lower():
                    personajes_incluidos.append(nombre_p)
        
        if personajes_incluidos:
            print(f"      ⚠️  Escenario menciona personajes: {personajes_incluidos}")
        else:
            print(f"      ✅ Escenario NO menciona personajes (correcto)")
        
        print(f"      Inicio: {pvf[:120]}...")
else:
    print("❌ NO existen escenarios_completos")

# 7. RESUMEN DE PROBLEMAS DETECTADOS
print("\n" + "=" * 80)
print("RESUMEN DE PROBLEMAS DETECTADOS")
print("=" * 80)

problemas = []

# Verificar divergencias especies
if 'version_elegida' in data and 'breakdown' in data:
    ve_especies = {p.get('id'): p.get('especie') for p in data['version_elegida'].get('personajes', [])}
    bd_especies = {c.get('id'): c.get('especie') for c in data['breakdown'].get('characters', [])}
    
    for pid in ve_especies:
        if ve_especies.get(pid) != bd_especies.get(pid):
            problemas.append({
                'tipo': 'especie_divergente',
                'severidad': 'alta',
                'descripcion': f"Personaje {pid}: version=\"{ve_especies.get(pid)}\" vs breakdown=\"{bd_especies.get(pid)}\""
            })

# Verificar fondo blanco en escenarios
if 'escenarios_completos' in data:
    for e in data['escenarios_completos']:
        pvf = e.get('prompt_visual_final', '').lower()
        if 'blanco' in pvf or 'white background' in pvf:
            problemas.append({
                'tipo': 'escenario_con_fondo_blanco',
                'severidad': 'alta',
                'descripcion': f"Escenario \"{e.get('nombre')}\" incluye 'fondo blanco' (NO DEBERÍA)"
            })

# Verificar personajes sin fondo blanco
if 'personajes_completos' in data:
    for p in data['personajes_completos']:
        pvf = p.get('prompt_visual_final', '').lower()
        if 'blanco' not in pvf and 'white background' not in pvf:
            problemas.append({
                'tipo': 'personaje_sin_fondo_blanco',
                'severidad': 'media',
                'descripcion': f"Personaje \"{p.get('nombre')}\" NO incluye 'fondo blanco' (DEBERÍA)"
            })

# Mostrar problemas
if problemas:
    print(f"\n❌ {len(problemas)} problema(s) detectado(s):\n")
    for i, prob in enumerate(problemas, 1):
        emoji = "🔴" if prob['severidad'] == 'alta' else "🟡"
        print(f"{emoji} {i}. [{prob['tipo'].upper()}]")
        print(f"      {prob['descripcion']}")
        print()
else:
    print("\n✅ No se detectaron problemas críticos")

# 8. ESTADÍSTICAS
print("=" * 80)
print("ESTADÍSTICAS")
print("=" * 80)

stats = {
    'tiene_version_elegida': 'version_elegida' in data,
    'tiene_breakdown': 'breakdown' in data,
    'tiene_personajes_completos': 'personajes_completos' in data,
    'tiene_escenarios_completos': 'escenarios_completos' in data,
    'num_personajes_ve': len(data.get('version_elegida', {}).get('personajes', [])),
    'num_personajes_bd': len(data.get('breakdown', {}).get('characters', [])),
    'num_escenas': len(data.get('breakdown', {}).get('scenes', [])),
    'num_personajes_completos': len(data.get('personajes_completos', [])),
    'num_escenarios_completos': len(data.get('escenarios_completos', [])),
    'num_problemas': len(problemas)
}

for key, value in stats.items():
    print(f"  {key}: {value}")

conn.close()

print("\n" + "=" * 80)
print("✅ DIAGNÓSTICO COMPLETADO")
print("=" * 80)
print(f"\nSesión analizada: {session_id}")
print(f"Problemas detectados: {len(problemas)}")
print(f"\nGuardar este output en: DIAGNOSTICO_TURSO_{session_id[:8]}.txt")
