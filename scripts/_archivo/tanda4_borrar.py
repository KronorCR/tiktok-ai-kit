"""
Tanda 4: borrar las 4 funciones de historia duplicadas y
la segunda copia de _limpiar_claves_ui_sesion de app_v2.py.
Opera en orden inverso para no desplazar índices.
"""
path = 'src/app_v2.py'
lines = open(path, encoding='utf-8').readlines()
print(f'Antes: {len(lines)} lineas')

# Rangos a borrar (1-indexed, inclusivo inicio, exclusivo fin en 0-indexed)
# Orden inverso para no desplazar
ranges = [
    (2190, 2269),   # segunda _limpiar_claves_ui_sesion (0-indexed: 2189:2269)
    (1602, 1933),   # sintetizar_versiones_base_desde_ficha
    (1210, 1601),   # generar_3_versiones_ollama
    (882,  1209),   # _construir_prompt_3_versiones
    (811,  881),    # _ollama_chat_con_timeout
]

# Convertir a 0-indexed y ordenar de mayor a menor
for line1, line_end in sorted(ranges, key=lambda x: -x[0]):
    start0 = line1 - 1   # L811 -> index 810
    end0 = line_end       # fin exclusivo (L881 -> stop at index 881)
    print(f'  Borrando L{line1}-L{line_end}: {repr(lines[start0][:60]).strip()}')
    del lines[start0:end0]

print(f'Despues: {len(lines)} lineas')

# Verificar que la PRIMERA _limpiar_claves_ui_sesion sigue ahi
hits = [i+1 for i,l in enumerate(lines) if 'def _limpiar_claves_ui_sesion' in l]
print(f'_limpiar_claves_ui_sesion restantes: {hits}')

# Verificar que las 4 de historia YA NO estan
for fn in ['def _ollama_chat_con_timeout', 'def _construir_prompt_3_versiones',
           'def generar_3_versiones_ollama', 'def sintetizar_versiones_base_desde_ficha']:
    found = [i+1 for i,l in enumerate(lines) if fn in l]
    print(f'{fn}: {found if found else "BORRADA OK"}')

open(path, 'w', encoding='utf-8').writelines(lines)
print('ESCRITO OK')
