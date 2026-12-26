#!/usr/bin/env python3
"""Consulta datos de la sesión de frutas en la base de datos"""
import sqlite3
import json
from pathlib import Path

db_path = Path('C:/ProyectoTikTok/data/preprocessed.db')
if not db_path.exists():
    print('❌ Base de datos no encontrada')
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Buscar la sesión de frutas (melón amarillo)
cursor.execute('''
    SELECT session_id, nombre, created_at, updated_at 
    FROM sessions 
    WHERE nombre LIKE '%melón%' OR nombre LIKE '%fruta%' OR nombre LIKE '%amaril%'
    ORDER BY updated_at DESC 
    LIMIT 5
''')

sessions = cursor.fetchall()
print('=' * 70)
print('SESIONES ENCONTRADAS')
print('=' * 70)

if not sessions:
    print('❌ No se encontraron sesiones con melón/fruta/amarillo')
    # Buscar las 5 más recientes
    cursor.execute('''
        SELECT session_id, nombre, updated_at 
        FROM sessions 
        ORDER BY updated_at DESC 
        LIMIT 5
    ''')
    recent = cursor.fetchall()
    print('\nÚltimas 5 sesiones:')
    for r in recent:
        print(f'  - {r[0][:8]}... | {r[1][:50]} | {r[2]}')
    exit(0)

for s in sessions:
    print(f'\nID: {s[0]}')
    print(f'Nombre: {s[1]}')
    print(f'Creado: {s[2]}')
    print(f'Actualizado: {s[3]}')

# Analizar la primera sesión (más reciente)
session_id = sessions[0][0]
print('\n' + '=' * 70)
print(f'ANÁLISIS DETALLADO: {session_id}')
print('=' * 70)

cursor.execute('SELECT data FROM sessions WHERE session_id = ?', (session_id,))
data_json = cursor.fetchone()[0]
data = json.loads(data_json)

# 1. VERSION ELEGIDA
print('\n[1] VERSION_ELEGIDA')
print('-' * 70)
if 'version_elegida' in data:
    ve = data['version_elegida']
    print(f'Tesis: {ve.get("tesis", "N/A")[:100]}...')
    print(f'Modo: {ve.get("modo", "N/A")}')
    print(f'Estilo ID: {ve.get("estilo_id", "N/A")}')
    print(f'\nPersonajes ({len(ve.get("personajes", []))}):')
    for i, p in enumerate(ve.get('personajes', []), 1):
        print(f'  {i}. {p.get("nombre", "?")} - especie: "{p.get("especie", "?")}"')
else:
    print('❌ No existe version_elegida')

# 2. BREAKDOWN
print('\n[2] BREAKDOWN')
print('-' * 70)
if 'breakdown' in data:
    bd = data['breakdown']
    print(f'Escenas: {len(bd.get("scenes", []))}')
    print(f'Total segundos: {bd.get("total_seconds", "?")}')
    
    print(f'\nPersonajes en characters ({len(bd.get("characters", []))}):')
    for c in bd.get('characters', []):
        print(f'  - {c.get("name", "?")} - especie: "{c.get("especie", "?")}"')
    
    print(f'\nPrimeras 3 escenas:')
    for i, scene in enumerate(bd.get('scenes', [])[:3], 1):
        print(f'  Escena {scene.get("id", "?")}: {scene.get("action", "?")[:60]}...')
        chars_present = scene.get('characters_present', [])
        print(f'    Personajes: {chars_present}')
        print(f'    Duración: {scene.get("duration_sec", "?")}s')
else:
    print('❌ No existe breakdown')

# 3. PERSONAJES COMPLETOS
print('\n[3] PERSONAJES_COMPLETOS')
print('-' * 70)
if 'personajes_completos' in data:
    pc = data['personajes_completos']
    print(f'Total: {len(pc)}')
    for i, p in enumerate(pc, 1):
        print(f'\n  [{i}] {p.get("nombre", "?")} - especie: "{p.get("especie", "?")}"')
        ancla = p.get('ancla_consistencia', 'N/A')
        print(f'      Ancla: {ancla[:80]}...')
        pvf = p.get('prompt_visual_final', '')
        print(f'      Prompt visual: {len(pvf)} caracteres')
        if pvf:
            print(f'      Inicio prompt: {pvf[:100]}...')
else:
    print('❌ No existen personajes_completos')

# 4. ESCENARIOS COMPLETOS
print('\n[4] ESCENARIOS_COMPLETOS')
print('-' * 70)
if 'escenarios_completos' in data:
    ec = data['escenarios_completos']
    print(f'Total: {len(ec)}')
    for i, e in enumerate(ec, 1):
        print(f'\n  [{i}] {e.get("nombre", "?")}')
        desc = e.get('descripcion_visual', 'N/A')
        print(f'      Descripción: {desc[:80]}...')
        pvf = e.get('prompt_visual_final', '')
        print(f'      Prompt visual: {len(pvf)} caracteres')
        if pvf:
            print(f'      Inicio prompt: {pvf[:100]}...')
else:
    print('❌ No existen escenarios_completos')

# 5. DIVERGENCIAS (si existen)
print('\n[5] DIVERGENCIAS')
print('-' * 70)
if 'breakdown' in data and '_divergencias' in data['breakdown']:
    divs = data['breakdown']['_divergencias']
    print(f'Total: {len(divs)}')
    for i, d in enumerate(divs, 1):
        print(f'  {i}. {d.get("tipo", "?")}')
        print(f'     {d.get("descripcion", "?")}')
        print(f'     Severidad: {d.get("severidad", "?")}')
else:
    print('✅ No hay divergencias guardadas')

conn.close()

print('\n' + '=' * 70)
print('CONSULTA COMPLETADA')
print('=' * 70)
