import sys
import json
sys.path.insert(0, 'src')

from session_store import listar_sesiones_guardadas, cargar_sesion_proyecto

print('=' * 70)
print('BUSCANDO SESIÓN CON PERSONAJE "MELÓN"')
print('=' * 70)
print()

sesiones = listar_sesiones_guardadas()
print(f'Analizando {len(sesiones)} sesiones...')
print()

encontradas = []

for i, s in enumerate(sesiones[:20], 1):
    sid = s.get('session_id', '')
    estilo = s.get('estilo_id', 'sin estilo')
    
    print(f'[{i}/20] {sid}: {estilo}...', end=' ')
    
    try:
        proyecto = cargar_sesion_proyecto(sid)
        if not proyecto:
            print('(no cargó)')
            continue
        
        # Buscar en personajes
        personajes = proyecto.get('personajes_completos') or proyecto.get('personajes_borrador') or []
        
        tiene_melon = False
        for p in personajes:
            nombre = str(p.get('nombre', '')).lower()
            resumen = str(p.get('resumen_narrativo', '')).lower()
            
            if 'melón' in nombre or 'melon' in nombre or 'melón' in resumen or 'melon' in resumen or 'amarilla' in resumen:
                tiene_melon = True
                break
        
        if tiene_melon:
            print('✓ ENCONTRADA!')
            encontradas.append({
                'session_id': sid,
                'estilo': estilo,
                'personajes': [p.get('nombre', '') for p in personajes],
                'paso_actual': proyecto.get('paso_actual', 'inicio'),
                'updated_at': s.get('updated_at', '')[:19]
            })
        else:
            print('(no)')
    
    except Exception as e:
        print(f'(error: {type(e).__name__})')

print()
print('=' * 70)
print(f'RESULTADOS: {len(encontradas)} sesiones encontradas')
print('=' * 70)
print()

if encontradas:
    for e in encontradas:
        print(f"Session ID: {e['session_id']}")
        print(f"  Estilo: {e['estilo']}")
        print(f"  Personajes: {', '.join(e['personajes'])}")
        print(f"  Paso actual: {e['paso_actual']}")
        print(f"  Última actualización: {e['updated_at']}")
        print()
    
    print('=' * 70)
    print(f"Para migrar la primera sesión encontrada:")
    print(f"  python migrate_imagenes_existentes.py {encontradas[0]['session_id']} --apply")
    print('=' * 70)
else:
    print('No se encontró ninguna sesión con personaje melón.')
    print()
    print('Mostrando últimas 5 sesiones:')
    for s in sesiones[:5]:
        print(f"  {s.get('session_id')}: {s.get('estilo_id', 'sin estilo')}")
