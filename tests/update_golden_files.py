#!/usr/bin/env python3
"""
Script para regenerar golden files con respuestas reales de LLMs.
Usar solo cuando prompts cambien significativamente.

Uso:
    python tests/update_golden_files.py

Requiere:
    - API keys configuradas en .env
    - Conexión a internet

Fase 4 - A6: Aislamiento de tests
"""
import json
import sys
from pathlib import Path

# Agregar src/ al path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from llm.orchestrator import call
from llm.types import LLMRequest

GOLDEN_DIR = Path(__file__).parent / "golden"
GOLDEN_DIR.mkdir(exist_ok=True)

# Lista de pasos y prompts a capturar
# Format: (nombre_paso, prompt_texto, kwargs_adicionales)
PROMPTS_TO_CAPTURE = [
    # Puedes agregar aquí los pasos que quieras capturar
    # Ejemplo:
    # ("desglose_nueva_historia", "Genera una historia de TikTok sobre un perro que...", {}),
]

def capture_golden(step_name: str, prompt: str, **kwargs):
    """Captura respuesta LLM real y la guarda como golden file."""
    print(f"📡 Capturando: {step_name}")
    
    request = LLMRequest(
        prompt=prompt,
        response_schema=kwargs.get("response_schema"),
        max_tokens=kwargs.get("max_tokens", 2000)
    )
    
    try:
        response = call(step_name, request, **kwargs)
        
        golden_file = GOLDEN_DIR / f"{step_name}.json"
        golden_file.write_text(json.dumps({
            "text": response.text,
            "parsed_json": response.parsed_json,
            "provider": response.provider,
            "model": response.model,
            "tokens_in": response.tokens_in,
            "tokens_out": response.tokens_out,
            "latency_ms": response.latency_ms
        }, indent=2, ensure_ascii=False), encoding="utf-8")
        
        print(f"  ✅ Guardado en {golden_file}")
        print(f"  📊 Tokens: {response.tokens_in} in, {response.tokens_out} out")
        print(f"  ⏱️  Latencia: {response.latency_ms}ms")
        
    except Exception as e:
        print(f"  ❌ Error: {e}")


def main():
    """Regenera todos los golden files."""
    print("🔄 Regenerando golden files...")
    print(f"📂 Directorio: {GOLDEN_DIR}")
    print(f"📝 Prompts a capturar: {len(PROMPTS_TO_CAPTURE)}")
    print()
    
    if not PROMPTS_TO_CAPTURE:
        print("⚠️  No hay prompts configurados en PROMPTS_TO_CAPTURE")
        print("   Edita este script para agregar los pasos que quieras capturar")
        return
    
    for step_name, prompt, kwargs in PROMPTS_TO_CAPTURE:
        capture_golden(step_name, prompt, **kwargs)
        print()
    
    print("✅ Golden files actualizados")
    print(f"📁 Archivos generados: {len(list(GOLDEN_DIR.glob('*.json')))}")


if __name__ == "__main__":
    main()
