import sys
sys.path.insert(0, 'src')
from session_store import listar_sesiones_guardadas

sesiones = listar_sesiones_guardadas()
print('Sesiones recientes:')
print('-' * 70)
for s in sesiones[:10]:
    sid = s.get('session_id', '')
    estilo = s.get('estilo_id', 'sin estilo')
    fecha = s.get('updated_at', '')[:19]
    print(f'{sid}: {estilo} - {fecha}')
