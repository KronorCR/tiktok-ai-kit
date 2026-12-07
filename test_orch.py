import sys, time
sys.path.insert(0, 'src')
from dotenv import load_dotenv
load_dotenv()

print('Importando orquestador...')
t0 = time.monotonic()
from llm import orchestrator as _orch
from llm.steps import build_desglose_request as _build
print(f'Import OK en {round((time.monotonic()-t0)*1000)}ms')

proyecto_test = {
    'ficha_maestra': {
        'tesis_central': 'Una esposa atrapa a su esposo con pegamento.',
        'personajes': [{'id': 'P1', 'nombre': 'Esposa', 'rol': 'protagonista'}],
        'planos': [{'id': 1, 'inicio': '00:00', 'fin': '00:05', 'accion': 'Aplica pegamento.'}],
        'idioma': 'es-419', 'duracion_s': 95
    },
    'version_elegida': {'titulo': 'Test', 'tesis_central': 'Trampa de pegamento'},
    'estilo': 'animales_marinos'
}

print('Construyendo request...')
_req = _build(proyecto_test, provider='groq')
print('Request OK:', _req.step_name)

print('Llamando al orquestador...')
t1 = time.monotonic()
_resp = _orch.call('desglose', _req,
    ficha=proyecto_test['ficha_maestra'],
    version=proyecto_test['version_elegida'])
ms = round((time.monotonic()-t1)*1000)
print(f'Respuesta en {ms}ms, proveedor: {_resp.provider}')
print('Tiene scenes:', bool((_resp.parsed_json or {}).get('scenes')))
