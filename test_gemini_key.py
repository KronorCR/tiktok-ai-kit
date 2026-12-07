import sys, time
sys.path.insert(0, 'src')
from dotenv import load_dotenv
load_dotenv()
import os
from llm import config

print('GEMINI key:', config.GEMINI_API_KEY[:20])
print('is_available:', bool(config.GEMINI_API_KEY))

# Intentar crear el cliente y hacer una llamada mínima con timeout manual
from google import genai
import threading

result = {}

def try_gemini():
    try:
        client = genai.Client(api_key=config.GEMINI_API_KEY)
        resp = client.models.generate_content(
            model='gemini-2.0-flash-lite',
            contents='Di hola'
        )
        result['ok'] = resp.text
    except Exception as e:
        result['error'] = f'{type(e).__name__}: {str(e)[:200]}'

t = threading.Thread(target=try_gemini, daemon=True)
t0 = time.monotonic()
t.start()
t.join(timeout=15)
ms = round((time.monotonic()-t0)*1000)

if t.is_alive():
    print(f'GEMINI SE CUELGA (timeout 15s) - key inválida, bloquea la red')
elif 'error' in result:
    print(f'GEMINI ERROR en {ms}ms:', result['error'])
else:
    print(f'GEMINI OK en {ms}ms:', result.get('ok','')[:100])
