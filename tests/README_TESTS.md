# Guía de Tests - ProyectoTikTok

**Fase 4 - A6:** Aislamiento de tests con fixtures y golden files

---

## 🎯 Filosofía de Testing

Los tests en este proyecto son **herméticos**:
- ✅ No gastan cuota de API (LLMs mockeados)
- ✅ No tocan la red (proveedores deshabilitados)
- ✅ No comparten estado (BD aislada por test)
- ✅ Reproducibles (golden files versionados)

---

## 🚀 Ejecutar Tests

### Todos los tests
```bash
pytest tests/ -v
```

### Test específico
```bash
pytest tests/test_isolated_example.py -v
```

### Con coverage
```bash
pytest tests/ --cov=src --cov-report=html
```

### Solo tests rápidos (sin integración)
```bash
pytest tests/ -m "not integration" -v
```

---

## 🧰 Fixtures Disponibles

### `db_isolated` - Base de Datos Temporal

Cada test recibe una BD SQLite limpia con schema completo.

```python
def test_crear_proyecto(db_isolated):
    import sqlite3
    
    conn = sqlite3.connect(str(db_isolated))
    conn.execute("""
        INSERT INTO proyectos (tipo_historia, duracion_s, idioma)
        VALUES ('nueva_historia', 60, 'es-419')
    """)
    conn.commit()
    conn.close()
    
    # BD se destruye automáticamente al terminar el test
```

**Características:**
- Crea BD nueva en `tmp_path` antes de cada test
- Carga schema completo desde `src/db_schema.sql`
- Monkeypatches `db_cloud.get_conn()` para usar BD temporal
- Se destruye automáticamente al terminar

### `mock_llm_call` - LLM Mockeado con Golden Files

Mockea `llm.orchestrator.call()` para evitar llamadas reales.

```python
def test_generar_ficha(mock_llm_call):
    from pasos_llm import generar_ficha_completa
    
    # Esta llamada NO gasta cuota, usa golden file
    ficha = generar_ficha_completa(...)
    
    # Verificar cuántas veces se llamó el LLM
    assert mock_llm_call["count"] == 1
```

**Comportamiento:**
1. Busca golden file en `tests/golden/{step_name}.json`
2. Si existe: devuelve respuesta guardada
3. Si no existe: devuelve respuesta genérica mockeada

**Contador de llamadas:**
```python
def test_contador(mock_llm_call):
    from llm.orchestrator import call
    from llm.types import LLMRequest
    
    for i in range(5):
        call(f"step_{i}", LLMRequest(prompt="test"))
    
    assert mock_llm_call["count"] == 5
```

### `sin_proveedores_llm` - Desactiva Proveedores

Fuerza a todos los proveedores a reportarse como no disponibles.

```python
def test_sin_llm(sin_proveedores_llm):
    from llm import config
    
    assert config.GEMINI_API_KEY == ""
    assert config.GROQ_API_KEY == ""
```

**Uso:** Tests que verifican comportamiento cuando LLMs no están disponibles.

---

## 📂 Golden Files

Golden files guardan respuestas reales de LLMs para usar en tests.

### Estructura

```
tests/golden/
├── desglose_nueva_historia.json
├── expandir_idea.json
├── generar_dialogos.json
└── ...
```

### Formato

```json
{
  "text": "{\"duracion_s\": 60, ...}",
  "parsed_json": {
    "duracion_s": 60,
    "personajes": [...]
  },
  "provider": "gemini",
  "model": "gemini-2.0-flash-exp",
  "tokens_in": 1234,
  "tokens_out": 567,
  "latency_ms": 2212
}
```

### Regenerar Golden Files

Cuando un prompt cambia significativamente:

1. Editar `tests/update_golden_files.py`:
```python
PROMPTS_TO_CAPTURE = [
    ("desglose_nueva_historia", "Genera historia sobre...", {}),
    ("expandir_idea", "Expande esta idea...", {"max_tokens": 500}),
]
```

2. Ejecutar:
```bash
python tests/update_golden_files.py
```

3. Verificar archivos generados:
```bash
ls tests/golden/
```

4. Commitear cambios:
```bash
git add tests/golden/*.json
git commit -m "test: actualizar golden files para paso X"
```

---

## 🧪 Patrones de Testing

### Patrón 1: Test de Función Pura

```python
def test_normalizar_texto():
    from utils import normalizar_texto
    
    resultado = normalizar_texto("  Hola  ")
    assert resultado == "hola"
```

### Patrón 2: Test con BD Aislada

```python
def test_crear_proyecto(db_isolated):
    from historia import crear_proyecto_nuevo
    
    proyecto = crear_proyecto_nuevo(
        tipo_historia="nueva_historia",
        duracion_s=60
    )
    
    # Verificar que se guardó en BD
    import sqlite3
    conn = sqlite3.connect(str(db_isolated))
    cursor = conn.execute("SELECT COUNT(*) FROM proyectos")
    count = cursor.fetchone()[0]
    conn.close()
    
    assert count == 1
```

### Patrón 3: Test con LLM Mockeado

```python
def test_generar_ficha(mock_llm_call):
    from pasos_llm import generar_ficha_completa
    
    # LLM será mockeado automáticamente
    ficha = generar_ficha_completa(
        idea="Historia sobre un gato"
    )
    
    # Verificar estructura de respuesta
    assert "duracion_s" in ficha
    assert mock_llm_call["count"] >= 1
```

### Patrón 4: Test Completo (BD + LLM)

```python
def test_flujo_completo(db_isolated, mock_llm_call):
    from historia import crear_proyecto_nuevo
    from pasos_llm import generar_ficha_completa
    
    # 1. Crear proyecto (BD)
    proyecto = crear_proyecto_nuevo(...)
    
    # 2. Generar ficha (LLM mockeado)
    ficha = generar_ficha_completa(...)
    
    # 3. Guardar ficha en proyecto
    proyecto["ficha"] = ficha
    
    # 4. Verificar
    assert mock_llm_call["count"] == 1
    # Verificar BD...
```

### Patrón 5: Test Parametrizado

```python
@pytest.mark.parametrize("duracion,esperada", [
    (45, 45),
    (60, 60),
    (90, 90),
])
def test_duraciones(duracion, esperada):
    from utils import normalizar_duracion
    
    resultado = normalizar_duracion(duracion)
    assert resultado == esperada
```

---

## 🔧 Configuración de Tests

### `conftest.py` (raíz)

Configuración global:
- Agrega `src/` al path
- Configura `shared_imports`

### `tests/conftest.py`

Fixtures y configuración de tests:
- Deshabilita API keys (hermético)
- Stubs de Ollama y faster_whisper
- Resetea circuit breakers
- Redirige telemetría a tmp
- **Fase 4:** Fixtures `db_isolated`, `mock_llm_call`

---

## 📊 Coverage

Generar reporte de coverage:

```bash
pytest --cov=src --cov-report=html
```

Ver reporte:
```bash
# Windows
start htmlcov/index.html

# Linux/Mac
open htmlcov/index.html
```

---

## 🐛 Debugging Tests

### Ejecutar con output completo
```bash
pytest tests/test_isolated_example.py -v -s
```

### Ejecutar con pdb
```bash
pytest tests/test_isolated_example.py --pdb
```

### Ver logs de structlog
```bash
pytest tests/test_isolated_example.py -v --log-cli-level=DEBUG
```

### Ejecutar solo tests que fallaron
```bash
pytest --lf
```

---

## ✅ Checklist para Nuevos Tests

- [ ] Test es hermético (no usa red ni APIs reales)
- [ ] Usa `db_isolated` si toca base de datos
- [ ] Usa `mock_llm_call` si llama LLMs
- [ ] Tiene docstring explicando qué verifica
- [ ] Assertions claras con mensajes de error
- [ ] Nombre descriptivo (`test_<accion>_<resultado>`)
- [ ] Limpia recursos si crea archivos temporales
- [ ] Pasa en CI/CD (GitHub Actions)

---

## 🎓 Referencias

- [pytest docs](https://docs.pytest.org/)
- [pytest fixtures](https://docs.pytest.org/en/stable/explanation/fixtures.html)
- [pytest parametrize](https://docs.pytest.org/en/stable/how-to/parametrize.html)
- [Golden testing pattern](https://ro-che.info/articles/2017-12-04-golden-tests)

---

**Generado:** Fase 4 - A6  
**Responsable:** Kiro (AI Agent)
