# Verificación FASE 1 — Checklist

## ⚠️ Nota sobre el entorno

El venv de Python está roto (apunta a `C:\Users\danie\` en lugar de `C:\Users\USUARIO\`).

**Opciones:**
1. Recrear venv: `python -m venv .venv --clear`
2. Usar Python del sistema
3. Esperar a tener acceso a máquina con Python funcional

---

## 1. Verificación de sintaxis

Una vez que Python funcione, ejecutar:

```bash
# Verificar sintaxis de archivos modificados
python -m py_compile src/historia.py
python -m py_compile src/llm/steps.py
python -m py_compile src/pasos_llm.py
python -m py_compile src/telemetry.py

# Si no hay output, significa ✅ sintaxis correcta
```

---

## 2. Tests unitarios de FASE 1

**Tests prioritarios (crear):**

### `tests/test_completar_version_canon.py`
```python
def test_extraer_cambios_estructurados_flecha():
    """Parsea: 'protagonista: «Zara» → «Alex»'"""
    from historia import extraer_cambios_estructurados
    texto = "protagonista: «Zara» → «Alex»\nespecie: de tiburón a delfín"
    cambios = extraer_cambios_estructurados(texto)
    assert cambios["personaje_principal"] == "Alex"  # ✅ alias mapeado
    assert cambios["especie_protagonista"] == "delfín"

def test_completar_version_canon_hereda_campos():
    """Hereda campos de ficha_maestra que no cambiaron"""
    from historia import completar_version_canon
    ficha = {
        "personaje_principal": "Zara",
        "especie_protagonista": "tiburón",
        "genero": "suspenso",
        "duracion_s": 60,
    }
    version = {
        "que_cambia": "especie: de tiburón a delfín",
    }
    completar_version_canon(version, ficha)
    assert version["especie_protagonista"] == "delfín"  # ✅ cambio aplicado
    assert version["personaje_principal"] == "Zara"  # ✅ heredado
    assert version["genero"] == "suspenso"  # ✅ heredado
    assert "duracion_sugerida_s" in version  # ✅ calculado

def test_completar_version_canon_calcula_duracion():
    """Calcula duracion_sugerida_s basado en beats"""
    from historia import completar_version_canon
    ficha = {
        "estructura_narrativa": {
            "beats_principales": ["apertura", "conflicto", "clímax", "desenlace"]
        },
        "duracion_s": 60,
    }
    version = {"que_cambia": "cambio menor"}
    completar_version_canon(version, ficha)
    # 4 beats * 12s + 5s buffer = 53s
    assert version["duracion_sugerida_s"] == 53
```

### `tests/test_build_desglose_telemetria.py`
```python
def test_build_desglose_usa_duracion_sugerida(tmp_path, monkeypatch):
    """Verifica que build_desglose_request lee duracion_sugerida_s"""
    import json
    from llm.steps import build_desglose_request
    
    # Mock de telemetry para capturar eventos
    eventos = []
    def mock_registrar(paso, accion, datos):
        eventos.append({"paso": paso, "accion": accion, "datos": datos})
    
    monkeypatch.setattr("telemetry.registrar_evento", mock_registrar)
    
    proyecto = {
        "version_elegida": {
            "duracion_sugerida_s": 65,
            "sinopsis": "Historia de prueba",
            "personajes": [{"id": "P1", "nombre": "Test"}],
        },
        "ficha_maestra": {},
        "modo": "nueva_historia",
        "idioma": "es-419",
    }
    
    req = build_desglose_request(proyecto)
    
    # Verificar que se registró telemetría
    duracion_eventos = [e for e in eventos if e["accion"] == "leer_duracion"]
    assert len(duracion_eventos) == 1
    assert duracion_eventos[0]["datos"]["fuente"] == "version_elegida.duracion_sugerida_s"
    assert duracion_eventos[0]["datos"]["valor"] == 65  # ✅

def test_build_desglose_valida_version_vacia():
    """Lanza error si version_elegida está vacía"""
    from llm.steps import build_desglose_request
    proyecto = {
        "version_elegida": {},
        "ficha_maestra": {},
    }
    
    with pytest.raises(ValueError, match="sin version_elegida"):
        build_desglose_request(proyecto)
```

---

## 3. Verificación con baseline

**Requisito:** Tener una sesión existente con un Paso 3 ya ejecutado.

```bash
# 1. Correr baseline ANTES (sesión antigua, sin cambios)
python tests/baseline_regression.py \
    --session <session_id_antigua> \
    --output metricas_antes.jsonl

# 2. Ejecutar Paso 3 CON cambios de FASE 1
#    (desde la UI o ejecutando app_v2.py)

# 3. Correr baseline DESPUÉS (sesión nueva, con cambios)
python tests/baseline_regression.py \
    --session <session_id_nueva> \
    --output metricas_despues.jsonl

# 4. Comparar
python -c "
import json
antes = [json.loads(ln) for ln in open('metricas_antes.jsonl')]
despues = [json.loads(ln) for ln in open('metricas_despues.jsonl')]

print('═══ Comparación de detectores ═══')
for d_antes in antes:
    nombre = d_antes['detector']
    d_despues = next((d for d in despues if d['detector'] == nombre), None)
    if d_despues:
        print(f'{nombre}:')
        print(f'  Antes:   {d_antes[\"num_problemas\"]} problemas')
        print(f'  Después: {d_despues[\"num_problemas\"]} problemas')
        mejora = d_antes['num_problemas'] - d_despues['num_problemas']
        if mejora > 0:
            print(f'  ✅ Mejoró: -{mejora}')
        elif mejora < 0:
            print(f'  ❌ Empeoró: +{abs(mejora)}')
        else:
            print(f'  ⚠️  Sin cambios')
        print()
"
```

**Resultado esperado:**
```
duracion_sugerida_ignorada:
  Antes:   5 problemas
  Después: 0 problemas
  ✅ Mejoró: -5
```

---

## 4. Verificación de telemetría

```bash
# Ejecutar Paso 3 y verificar que se creó el archivo de métricas
ls -la data/metrics/metrics_*.jsonl

# Ver contenido
cat data/metrics/metrics_$(date +%Y-%m-%d).jsonl | python -m json.tool

# Esperado:
# - Eventos de completar_version_canon (con cambios y heredados)
# - Eventos de build_desglose_request (con fuente de cada campo)
# - Eventos de leer_personajes (con especies)
```

**Ejemplo de salida esperada:**
```json
{
  "timestamp": "2025-01-15T10:30:45.123Z",
  "paso": "completar_version_canon",
  "accion": "completar",
  "datos": {
    "cambios": ["especie_protagonista"],
    "heredados": ["personaje_principal", "genero", "estructura_narrativa"],
    "duracion_sugerida": 65
  }
}
{
  "timestamp": "2025-01-15T10:30:45.234Z",
  "paso": "build_desglose_request",
  "accion": "leer_duracion",
  "datos": {
    "fuente": "version_elegida.duracion_sugerida_s",
    "valor": 65
  }
}
{
  "timestamp": "2025-01-15T10:30:45.456Z",
  "paso": "build_desglose_request",
  "accion": "leer_personajes",
  "datos": {
    "fuente": "version",
    "num_personajes": 3,
    "especies": [
      {"id": "P1", "nombre": "Zara", "especie": "delfín"},
      {"id": "P2", "nombre": "Max", "especie": "pulpo"},
      {"id": "P3", "nombre": "Luna", "especie": "tortuga"}
    ]
  }
}
```

---

## 5. Tests de integración (app_v2.py)

**Verificar que no se rompió la UI:**

```bash
# Ejecutar app
streamlit run src/app_v2.py

# Flow manual:
# 1. Paso 1: cargar video → analizar
# 2. Paso 2: generar 3 versiones → elegir una
# 3. Paso 3: generar desglose
#    ⚠️  Verificar que NO falla con error de import telemetry
#    ⚠️  Verificar que se crea data/metrics/metrics_*.jsonl
# 4. Paso 8: revisar fichas → verificar especies coherentes
```

**Tests automatizados existentes:**
```bash
# Correr tests de app_v2
pytest tests/test_app_v2.py -v

# Esperado: todos pasan ✅
# Si alguno falla, investigar por qué
```

---

## 6. Checklist de regresiones

**NO debe romperse:**
- ✅ `tests/test_app_v2.py::test_import_app_v2_sin_error` — imports válidos
- ✅ `tests/test_app_v2.py::test_paso_1_carga_video` — Paso 1 funciona
- ✅ `tests/test_app_v2.py::test_paso_2_versiones` — Paso 2 genera versiones
- ✅ `tests/test_app_v2.py::test_paso_3_desglose` — Paso 3 genera desglose
- ✅ `tests/test_app_v2.py::test_paso_8_fichas` — Paso 8 genera fichas

**SI alguno falla:**
1. Verificar imports circulares (`telemetry` importa algo que importa `app_v2`?)
2. Verificar que `completar_version_canon()` no muta `ficha_maestra` (solo `version_elegida`)
3. Verificar que telemetría NO falla si falta carpeta `data/metrics/`

---

## 7. Revisión de código

**Antes de mergear a main:**

```bash
# Revisar diff completo
git diff main src/historia.py
git diff main src/llm/steps.py
git diff main src/pasos_llm.py

# Verificar:
# - No hay prints() olvidados
# - No hay TODOs sin resolver críticos
# - Telemetría usa try/except (no debe romper flujo principal)
# - Nombres de variables consistentes (_version_orq, _version_orq_mp, _version_regen)
```

---

## 8. Métricas de éxito

**FASE 1 se considera exitosa si:**

1. ✅ Sintaxis válida en todos los archivos modificados
2. ✅ Tests unitarios de `completar_version_canon` pasan
3. ✅ Tests unitarios de `build_desglose_request` pasan
4. ✅ Baseline muestra `duracion_sugerida_ignorada`: 5 → 0
5. ✅ Telemetría se genera correctamente en `data/metrics/*.jsonl`
6. ✅ No hay regresiones en `tests/test_app_v2.py`
7. ✅ UI funciona end-to-end (Paso 1 → Paso 8)

**Si 7/7 pasan:** Mergear y continuar con FASE 2 ✅  
**Si 5-6/7 pasan:** Arreglar fallas menores y retestear  
**Si <5/7 pasan:** Revisar implementación, posible rollback
