# Guía de Uso: Baseline de Comparación

**Fase 0 del plan de mejoras**

Este baseline te permite:
1. Medir el estado actual del sistema (antes de mejoras)
2. Comparar resultados después de implementar cada fase
3. Validar que las mejoras SÍ reducen problemas

---

## Instalación

```bash
# Crear directorio de resultados
mkdir -p tests/baseline_results

# (Opcional) Agregar videos de prueba
# Ver tests/fixtures/README.md
```

---

## Uso Básico

### 1. Ejecutar baseline inicial (HACER ESTO PRIMERO)

```bash
# Desde el root del proyecto
python -m tests.baseline_regression --ejecutar
```

**Qué hace:**
- Ejecuta 5 casos representativos
- Detecta problemas en cada caso
- Guarda resultados en `tests/baseline_results/baseline_YYYY-MM-DD_HH-MM-SS.json`
- Genera reporte legible en `tests/baseline_results/reporte_YYYY-MM-DD_HH-MM-SS.txt`

**Output esperado:**
```
============================================================
EJECUTANDO BASELINE - 5 casos
============================================================

[1/5] caso_1_remake_animales
  Descripción: Remake con video real, estilo animales marinos
  Creando proyecto desde caso: caso_1_remake_animales
  Detectando problemas...
  Problemas encontrados: 8 (alta severidad: 3)
  ✓ Completado

[2/5] caso_2_nueva_historia_pulpo
  ...

============================================================
BASELINE COMPLETADO
============================================================
Resultados guardados en: tests/baseline_results/baseline_2024-01-20_15-30-45.json
Reporte resumen: tests/baseline_results/reporte_2024-01-20_15-30-45.txt
```

### 2. Ver reporte de problemas

```bash
# Ver reporte en terminal
cat tests/baseline_results/reporte_2024-01-20_15-30-45.txt
```

**Ejemplo de reporte:**
```
============================================================
REPORTE BASELINE - RESUMEN DE PROBLEMAS
============================================================

Fecha: 2024-01-20T15:30:45
Casos ejecutados: 5

------------------------------------------------------------
RESUMEN POR TIPO DE PROBLEMA
------------------------------------------------------------

  cambios_no_propagados: 6
  especie_diverge: 4
  dialogos_exceden_tiempo: 3
  duracion_sugerida_ignorada: 5
  respuestas_truncadas: 2

  TOTAL: 20

------------------------------------------------------------
DETALLE POR CASO
------------------------------------------------------------

Caso: caso_1_remake_animales
  Remake con video real, estilo animales marinos
  Total problemas: 4
  Alta severidad: 2

  Problemas ALTA severidad:
    - cambio_no_propagado: {'tipo': 'cambio_no_propagado', 'escena_id': 1, ...}
    - respuesta_truncada: {'tipo': 'respuesta_truncada', 'paso': 'personajes', ...}

Caso: caso_2_nueva_historia_pulpo
  ...
```

### 3. Después de implementar una fase, comparar

```bash
# Ejecutar nuevo baseline
python -m tests.baseline_regression --ejecutar

# Comparar con baseline anterior
python -m tests.baseline_regression --comparar tests/baseline_results/baseline_2024-01-20_15-30-45.json
```

**Output de comparación:**
```
============================================================
COMPARACIÓN DE BASELINES
============================================================

Anterior: 2024-01-20T15:30:45
Actual:   2024-01-22T10:15:30

------------------------------------------------------------
CAMBIOS POR TIPO DE PROBLEMA
------------------------------------------------------------

  ✓ cambios_no_propagados: 6 → 0 (-6)
  ✓ especie_diverge: 4 → 1 (-3)
  = dialogos_exceden_tiempo: 3 → 3 (0)
  ✓ duracion_sugerida_ignorada: 5 → 0 (-5)
  ✗ respuestas_truncadas: 2 → 3 (+1)
```

**Interpretación:**
- ✓ = Mejora (menos problemas)
- ✗ = Regresión (más problemas)
- = = Sin cambios

---

## Tipos de Problemas Detectados

### 1. `cambios_no_propagados`
**Qué detecta:** Escenas que mencionan valores "antes" cuando debería usar valores "después".

**Ejemplo:**
```json
{
  "tipo": "cambio_no_propagado",
  "escena_id": 1,
  "valor_antiguo": "relojes",
  "donde": "action/dialogues/escenario",
  "severidad": "alta"
}
```

**Significado:** La versión dice "en vez de relojes, ahora monedas de oro", pero la escena 1 todavía menciona "relojes".

---

### 2. `especie_diverge`
**Qué detecta:** Especie de personaje cambia entre version → breakdown → fichas.

**Ejemplo:**
```json
{
  "tipo": "especie_divergente",
  "personaje_id": "P2",
  "version_especie": "mero",
  "breakdown_especie": "pez",
  "severidad": "media"
}
```

**Significado:** La versión dice "mero" pero el breakdown lo cambió a "pez" genérico.

---

### 3. `dialogos_exceden_tiempo`
**Qué detecta:** Diálogos que no caben en el tiempo asignado (asumiendo 2.5 palabras/segundo).

**Ejemplo:**
```json
{
  "tipo": "dialogos_exceden_tiempo",
  "escena_id": 2,
  "duration_sec": 7,
  "tiempo_necesario": 10.2,
  "total_palabras": 23,
  "exceso_segundos": 3.2,
  "severidad": "alta"
}
```

**Significado:** Escena 2 tiene 7s asignados, pero necesita 10.2s para decir 23 palabras + acción visual.

---

### 4. `duracion_sugerida_ignorada`
**Qué detecta:** Paso 3 ignora `duracion_sugerida_s` del Paso 2.

**Ejemplo:**
```json
{
  "tipo": "duracion_sugerida_ignorada",
  "duracion_objetivo": 60,
  "duracion_sugerida_llm": 65,
  "duracion_breakdown": 60,
  "motivo_sugerencia": "Thriller necesita 5s extra para tensión",
  "severidad": "media"
}
```

**Significado:** El LLM sugirió 65s con razón válida, pero el breakdown usó 60s (original).

---

### 5. `respuestas_truncadas`
**Qué detecta:** Respuestas LLM incompletas (escenas sin diálogos, personajes sin prompt, etc.).

**Ejemplo:**
```json
{
  "tipo": "respuesta_truncada",
  "paso": "personajes",
  "personaje_id": "P2",
  "problema": "Falta prompt_visual_final",
  "severidad": "alta"
}
```

**Significado:** La ficha del personaje P2 no tiene `prompt_visual_final` (cortado por límite de tokens).

---

## Casos de Prueba

### caso_1_remake_animales
- **Modo:** remake
- **Estilo:** animales-marinos
- **Duración:** 60s
- **Qué prueba:** Flujo remake completo con cambio de mecanismo

### caso_2_nueva_historia_pulpo
- **Modo:** nueva_historia
- **Estilo:** animales-marinos
- **Duración:** 60s
- **Qué prueba:** Historia desde idea con brief extenso

### caso_3_segunda_parte_humanos
- **Modo:** segunda_parte
- **Estilo:** humano-3d-pelicula
- **Duración:** 72s
- **Qué prueba:** Continuación de historia con cliffhanger

### caso_4_remake_pixar_largo
- **Modo:** remake
- **Estilo:** caricatura-pixar
- **Duración:** 90s
- **Qué prueba:** Duración larga (prueba multipart)

### caso_5_nueva_historia_corta
- **Modo:** nueva_historia
- **Estilo:** pelicula-realista
- **Duración:** 30s
- **Qué prueba:** Duración corta (prueba mínimos)

---

## Personalización

### Agregar más casos

Edita `tests/baseline_regression.py`:

```python
BASELINE_CASES.append({
    "id": "mi_caso_custom",
    "descripcion": "Descripción del caso",
    "modo": "remake",  # o "nueva_historia" o "segunda_parte"
    "video_path": "tests/fixtures/mi_video.mp4",
    "estilo_id": "animales-marinos",
    "duracion_s": 60,
})
```

### Agregar detectores de problemas

Crea nueva función en `baseline_regression.py`:

```python
def detectar_mi_problema(proyecto: dict[str, Any]) -> list[dict]:
    """Detecta mi problema específico."""
    problemas = []
    
    # Tu lógica de detección
    if condicion_problema:
        problemas.append({
            "tipo": "mi_problema",
            "descripcion": "...",
            "severidad": "alta|media|baja"
        })
    
    return problemas

# Agregar a ejecutar_baseline():
problemas = {
    # ... detectores existentes
    "mi_problema": detectar_mi_problema(proyecto),
}
```

---

## Integración con CI/CD

### GitHub Actions

```yaml
# .github/workflows/baseline.yml
name: Baseline Check

on:
  pull_request:
    branches: [master]

jobs:
  baseline:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      
      - name: Install dependencies
        run: pip install -r requirements.txt
      
      - name: Run baseline
        run: python -m tests.baseline_regression --ejecutar
      
      - name: Compare with main
        run: |
          git fetch origin main
          git checkout origin/main -- tests/baseline_results/baseline_latest.json
          python -m tests.baseline_regression --comparar tests/baseline_results/baseline_latest.json
      
      - name: Upload results
        uses: actions/upload-artifact@v3
        with:
          name: baseline-results
          path: tests/baseline_results/
```

---

## Troubleshooting

### Error: "No module named 'src'"

```bash
# Ejecutar desde el root del proyecto, no desde tests/
cd /path/to/ProyectoTikTok
python -m tests.baseline_regression --ejecutar
```

### Error: "Video not found"

```bash
# Crear videos de prueba sintéticos (ver tests/fixtures/README.md)
cd tests/fixtures
ffmpeg -f lavfi -i color=c=blue:s=1080x1920:d=60 -f lavfi -i anullsrc \
  -c:v libx264 -t 60 -pix_fmt yuv420p video_ejemplo_1.mp4
```

### Baseline tarda mucho

Los casos usan datos MOCK, no ejecutan flujo completo. Si tarda >10s, puede haber problema de imports.

---

## Métricas de Éxito por Fase

### Después de Fase 1 (Corregir lecturas)
**Objetivo:** Eliminar lecturas incorrectas
- `duracion_sugerida_ignorada`: 5 → 0
- Nuevas métricas en telemetry: `fuente_tesis`, `fuente_personajes`, etc.

### Después de Fase 2 (Validar cambios)
**Objetivo:** Detectar y bloquear cambios no aplicados
- `cambios_no_propagados`: 6 → 0

### Después de Fase 3 (Ampliar parches)
**Objetivo:** Permitir editar más campos
- Nuevas métricas: `parches_dialogues_aplicados`

### Después de Fase 4 (Alertas divergencia)
**Objetivo:** Alertar divergencias sin bloquear
- `especie_diverge`: 4 → 2 (algunas son legítimas)

### Después de Fase 5 (Calidad narrativa)
**Objetivo:** Mejorar calidad sin incrementar problemas técnicos
- Nuevas métricas: `puntaje_calidad_narrativa`
- `cambios_no_propagados`, `respuestas_truncadas`: deben MANTENERSE en 0

---

## Próximos Pasos

1. ✅ **Ejecutar baseline inicial** (este paso)
2. ⏳ Implementar Fase 1 (corregir lecturas)
3. ⏳ Ejecutar baseline y comparar
4. ⏳ Implementar Fase 2 (validar cambios)
5. ⏳ Ejecutar baseline y comparar
6. ⏳ Continuar con Fases 3-5

**Regla de oro:** Ejecutar baseline ANTES y DESPUÉS de cada fase para medir impacto real.
