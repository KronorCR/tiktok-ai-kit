import sys
sys.path.insert(0, 'src')
from session_store import listar_sesiones_guardadas

sesiones = listar_sesiones_guardadas()
print('Buscando sesión con melón/amarilla...')
print('=' * 70)

encontrada = None
for s in sesiones[:20]:
    sid = s.get('session_id', '')
    estilo = s.get('estilo_id', 'sin estilo')
    nombre = s.get('nombre_proyecto', '')
    fecha = s.get('updated_at', '')[:19]
    
    # Buscar por descripción
    if 'melon' in estilo.lower() or 'melon' in nombre.lower() or 'amarilla' in nombre.lower():
        print(f'✓ ENCONTRADA:')
        print(f'  Session ID: {sid}')
        print(f'  Estilo: {estilo}')
        print(f'  Nombre: {nombre}')
        print(f'  Fecha: {fecha}')
        print()
        if not encontrada:
            encontrada = sid

if not encontrada:
    print('No encontrada con "melón" o "amarilla".')
    print('\nMostrando últimas 10 sesiones:')
    print('-' * 70)
    for s in sesiones[:10]:
        sid = s.get('session_id', '')
        estilo = s.get('estilo_id', 'sin estilo')
        fecha = s.get('updated_at', '')[:19]
        print(f'{sid}: {estilo} - {fecha}')
else:
    print(f'Session ID para migración: {encontrada}')
