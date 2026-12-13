"""
Fase A -- Tests del fallback automático de Ollama.
Simula Ollama caído y verifica que:
1. is_available() devuelve False cuando Ollama no responde
2. ollama_client.llamar() lanza ERR_OLLAMA_UNREACHABLE inmediatamente (sin esperar reintentos)
3. OllamaProvider.is_available() devuelve False
4. enriquecer_escenarios_ollama() devuelve los escenarios base sin error cuando Ollama está caído
5. El caché de is_available() expira correctamente
"""
import sys, os, time, importlib
sys.path.insert(0, "src")

# Apuntar Ollama a un host que no existe
os.environ["OLLAMA_HOST"] = "http://localhost:19999"  # puerto que no escucha

ok = []
fail = []

def check(name, fn):
    try:
        fn()
        ok.append(name)
        print(f"  ✅ {name}")
    except Exception as e:
        fail.append(name)
        print(f"  ❌ {name}: {e}")

# ---------------------------------------------------------------------------
print("\n=== FASE A: Fallback automático de Ollama ===\n")

# Reset caché para que el ping vaya al host falso
import ollama_client
ollama_client.reset_disponibilidad()

# 1. is_available() debe devolver False
def t_is_available_false():
    result = ollama_client.is_available(timeout_s=1.5)
    assert result is False, f"Esperaba False, got {result}"
check("is_available() -> False cuando Ollama no responde", t_is_available_false)

# 2. llamar() lanza ERR_OLLAMA_UNREACHABLE inmediatamente
def t_llamar_falla_rapido():
    from supervisor import SupervisorError
    t0 = time.monotonic()
    try:
        ollama_client.llamar(
            [{"role": "user", "content": "hola"}],
            etiqueta="test",
        )
        assert False, "Debería haber lanzado SupervisorError"
    except SupervisorError as e:
        assert e.code == "ERR_OLLAMA_UNREACHABLE", f"Código inesperado: {e.code}"
        elapsed = time.monotonic() - t0
        # Debe fallar en < 3s (no esperar reintentos)
        assert elapsed < 3.0, f"Tardó demasiado ({elapsed:.1f}s) -- no está fallando rápido"
check("llamar() falla rápido con ERR_OLLAMA_UNREACHABLE", t_llamar_falla_rapido)

# 3. OllamaProvider.is_available() devuelve False
def t_provider_is_available():
    ollama_client.reset_disponibilidad()
    from llm.providers.ollama import OllamaProvider
    p = OllamaProvider()
    result = p.is_available()
    assert result is False, f"Esperaba False, got {result}"
check("OllamaProvider.is_available() -> False", t_provider_is_available)

# 4. El caché funciona (segunda llamada no hace ping)
def t_cache_funciona():
    # Primera llamada ya hizo ping y cacheó False
    t0 = time.monotonic()
    result = ollama_client.is_available(timeout_s=1.5)
    elapsed = time.monotonic() - t0
    assert result is False
    # La segunda llamada debería ser casi instantánea (< 100ms) si usa caché
    assert elapsed < 0.1, f"No usó caché ({elapsed:.3f}s)"
check("is_available() usa caché (< 100ms en segunda llamada)", t_cache_funciona)

# 5. enriquecer_escenarios_ollama() devuelve base sin error
def t_enriquecer_escenarios_fallback():
    ollama_client.reset_disponibilidad()
    from pasos_llm import enriquecer_escenarios_ollama
    escenarios_base = [
        {"id": "E1", "nombre": "Cocina", "planos_que_lo_usan": [1, 2], "descripcion_visual": "Cocina luminosa"},
        {"id": "E2", "nombre": "Jardín", "planos_que_lo_usan": [3],    "descripcion_visual": "Jardín exterior"},
    ]
    # Con chat_fn que simula fallo de orquestador también
    def _chat_fn_falla(**kw):
        raise RuntimeError("Orquestador también caído (simulado)")

    resultado = enriquecer_escenarios_ollama(
        escenarios_base,
        estilo_data={"nombre": "Pixar", "style_prompt": "3D Pixar"},
        chat_fn=_chat_fn_falla,  # fuerza la rama directa de Ollama
    )
    # Debe devolver al menos los 2 escenarios base intactos
    assert len(resultado) == 2
    ids = {e["id"] for e in resultado}
    assert ids == {"E1", "E2"}
check("enriquecer_escenarios_ollama() devuelve base cuando Ollama y orquestador caídos", t_enriquecer_escenarios_fallback)

# 6. reset_disponibilidad() fuerza re-ping
def t_reset_funciona():
    ollama_client.reset_disponibilidad()
    assert ollama_client._ollama_disponible is None
check("reset_disponibilidad() limpia el caché", t_reset_funciona)

# ---------------------------------------------------------------------------
print(f"\n{'='*50}")
print(f"  RESULTADO: {len(ok)} OK  |  {len(fail)} FAIL")
if fail:
    print("  Fallaron:", fail)
    sys.exit(1)
else:
    print("  Fase A completa -- fallback de Ollama funciona.")
