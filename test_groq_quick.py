import sys, os, time
sys.path.insert(0, 'src')
from dotenv import load_dotenv
load_dotenv()
import groq

client = groq.Groq(api_key=os.getenv('GROQ_API_KEY'))
t0 = time.monotonic()
resp = client.chat.completions.create(
    model='qwen/qwen3.8-27b',
    messages=[{'role': 'user', 'content': 'Di hola en JSON con clave saludo'}],
    response_format={'type': 'json_object'},
    max_tokens=50,
    timeout=30,
)
ms = round((time.monotonic() - t0) * 1000)
print(f'OK en {ms}ms')
print(resp.choices[0].message.content[:200])
print('tokens in:', resp.usage.prompt_tokens, 'out:', resp.usage.completion_tokens)
