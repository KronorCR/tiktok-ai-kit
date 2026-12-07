import sys, time
sys.path.insert(0, 'src')
from dotenv import load_dotenv
load_dotenv()

print('1. Importando config...')
from llm import config
print('   GROQ key:', config.GROQ_API_KEY[:10])
print('   GEMINI key:', config.GEMINI_API_KEY[:20])

print('2. Importando providers...')
from llm.providers.groq import GroqProvider
from llm.providers.gemini import GeminiProvider
from llm.providers.ollama import OllamaProvider
print('   Groq available:', GroqProvider().is_available())
print('   Gemini available:', GeminiProvider().is_available())
print('   Ollama available:', OllamaProvider().is_available())

print('3. Importando orchestrator...')
t0 = time.monotonic()
from llm import orchestrator as _orch
print(f'   OK en {round((time.monotonic()-t0)*1000)}ms')

print('4. Importando steps...')
from llm.steps import build_desglose_request as _build
print('   OK')

proyecto_test = {
    'ficha_maestra': {
        'tesis_central': 'Una esposa atrapa a su esposo.',
        'personajes': [{'id': 'P1', 'nombre': 'Esposa', 'rol': 'protagonista'}],
        'planos': [{'id': 1, 'inicio': '00:00', 'fin': '00:05', 'accion': 'Aplica pegamento.'}],
        'idioma': 'es-419', 'duracion_s': 95
    },
    'version_elegida': {'titulo': 'Test', 'tesis_central': 'Trampa'},
    'estilo': 'animales_marinos'
}

print('5. Construyendo request...')
_req = _build(proyecto_test, provider='groq')
print('   step_name:', _req.step_name, '| prompt len:', len(_req.prompt))

print('6. Llamando al orquestador (timeout interno 45s)...')
t1 = time.monotonic()
try:
    _resp = _orch.call('desglose', _req,
        ficha=proyecto_test['ficha_maestra'],
        version=proyecto_test['version_elegida'])
    print(f'   OK en {round((time.monotonic()-t1)*1000)}ms, proveedor: {_resp.provider}')
except Exception as e:
    print(f'   ERROR en {round((time.monotonic()-t1)*1000)}ms: {type(e).__name__}: {str(e)[:300]}')
