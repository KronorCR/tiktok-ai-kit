import sys, time
sys.path.insert(0, 'src')
from dotenv import load_dotenv
load_dotenv()

print('A - before import orchestrator', flush=True)
t0 = time.monotonic()

# Importar solo la función, no el módulo entero
import importlib.util, pathlib
spec = importlib.util.spec_from_file_location('llm.orchestrator', 'src/llm/orchestrator.py')
# No: probemos línea a línea

from llm.types import LLMRequest, AllProvidersFailedError
print('B - types OK', flush=True)

from llm import config
print('C - config OK', flush=True)

from llm.providers.groq import GroqProvider
gp = GroqProvider()
print('D - Groq provider OK, available:', gp.is_available(), flush=True)

from llm.providers.gemini import GeminiProvider
print('E - before GeminiProvider init', flush=True)
mp = GeminiProvider()
print('F - Gemini provider OK, available:', mp.is_available(), flush=True)

print('G - before OllamaProvider', flush=True)
from llm.providers.ollama import OllamaProvider
op = OllamaProvider()
print('H - Ollama provider OK, available:', op.is_available(), flush=True)

from llm import telemetry
print('I - telemetry OK', flush=True)

from llm.validators import validar
print('J - validators OK', flush=True)

# Ahora la llamada real
req = LLMRequest(
    system='Eres un asistente.',
    prompt='Genera JSON: {"test": true}',
    step_name='test',
    json_schema={'type': 'object'},
    temperature=0.3,
    max_output_tokens=50,
)
print('K - request built', flush=True)

print('L - calling Groq directly...', flush=True)
t1 = time.monotonic()
resp = gp.generate(req)
print(f'M - Groq OK in {round((time.monotonic()-t1)*1000)}ms', flush=True)

# Simular lo que hace el orquestador
from llm.validators import validar as _validar
ok, errs = _validar('historia', resp.parsed_json, ficha={}, version={})
print('N - validar OK:', ok, errs[:2], flush=True)

from llm import telemetry
telemetry.record(resp, 'test')
print('O - telemetry record OK', flush=True)

print(f'Total: {round((time.monotonic()-t0)*1000)}ms', flush=True)
