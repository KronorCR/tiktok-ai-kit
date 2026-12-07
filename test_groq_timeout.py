import sys, time
sys.path.insert(0, 'src')
from dotenv import load_dotenv
load_dotenv()

from llm import config
from llm.providers.groq import GroqProvider
from llm.types import LLMRequest

print('Probando GroqProvider.generate()...', flush=True)
p = GroqProvider()
req = LLMRequest(
    system='Eres un asistente.',
    prompt='Genera JSON con clave: "ok": true',
    step_name='test',
    json_schema={'type': 'object', 'properties': {'ok': {'type': 'boolean'}}},
    temperature=0.3,
    max_output_tokens=50,
)

t0 = time.monotonic()
try:
    resp = p.generate(req)
    ms = round((time.monotonic()-t0)*1000)
    print(f'OK en {ms}ms, proveedor:', resp.provider)
    print('Texto:', resp.text[:100])
except Exception as e:
    ms = round((time.monotonic()-t0)*1000)
    print(f'ERROR en {ms}ms: {type(e).__name__}: {str(e)[:200]}')
