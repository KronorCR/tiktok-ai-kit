import sys, time
sys.path.insert(0, 'src')
from dotenv import load_dotenv
load_dotenv()

print('paso 1', flush=True)
from llm.types import LLMRequest
print('paso 2', flush=True)
from llm import config
print('paso 3 - groq key:', config.GROQ_API_KEY[:8], flush=True)
from llm.providers.groq import GroqProvider
print('paso 4', flush=True)
from llm.providers.gemini import GeminiProvider
print('paso 5', flush=True)
from llm.providers.ollama import OllamaProvider
print('paso 6', flush=True)
from llm import telemetry
print('paso 7', flush=True)
from llm.validators import validar
print('paso 8', flush=True)
from llm.steps import build_desglose_request
print('paso 9 - DONE', flush=True)
