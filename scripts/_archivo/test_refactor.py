"""test_refactor.py -- prueba rapida de que el refactor no rompio nada."""
import sys
sys.path.insert(0, 'src')

# --- session_store.py ---
from session_store import crear_proyecto_nuevo, guardar_sesion_proyecto, cargar_sesion_proyecto

proy = crear_proyecto_nuevo('val_test')
proy['modo'] = 'remake'
proy['video_referencia'] = 'test.mp4'
proy['estilo_id'] = 'fruta_disney'
print('crear_proyecto_nuevo: OK')

import tempfile
from pathlib import Path
tmp = Path(tempfile.mkdtemp())
guardar_sesion_proyecto(proy, sessions_dir=tmp, db_path=None)
proy2 = cargar_sesion_proyecto('val_test', sessions_dir=tmp)
assert proy2['estilo_id'] == 'fruta_disney'
print('guardar/cargar sesion: OK')

# --- pipeline_utils.py ---
from pipeline_utils import validar_paso_completo, paso_desbloqueado

ok = validar_paso_completo(proy, 'inicio')
print(f'validar inicio (remake+video): {ok}')

ok2 = validar_paso_completo(proy, 'estilo')
print(f'validar estilo (con estilo_id): {ok2}')

print(f'inicio desbloqueado: {paso_desbloqueado(proy, "inicio")}')

# --- historia.py ---
from historia import generar_3_versiones_ollama, sintetizar_versiones_base_desde_ficha
print('historia.py funciones: OK')

# --- llm/orchestrator ---
from llm.orchestrator import call as orch_call
print('llm.orchestrator: OK')

import shutil; shutil.rmtree(tmp)
print('\nTodos los checks pasaron.')
