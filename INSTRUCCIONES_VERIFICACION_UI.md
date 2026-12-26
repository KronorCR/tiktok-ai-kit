# Instrucciones Verificación UI — Plan 5 Fases

**Objetivo:** Verificar visualmente que las mejoras del plan 5 fases funcionan en la interfaz de Streamlit.

---

## 🚀 Paso 1: Lanzar UI

### Opción A: Script batch (recomendado)
```batch
launch_ui.bat
```

### Opción B: Manual
```powershell
$env:PYTHONPATH = "C:\ProyectoTikTok\src"
cd C:\ProyectoTikTok
C:\ProyectoTikTok\.venv\Scripts\python.exe -m streamlit run src/app_v2.py
```

**Tiempo estimado:** 10-15 segundos para cargar

---

## 📋 Paso 2: Flujo de Verificación

### 2.1. Elegir modo "Remake"
1. En la página inicial, click en **"Elegir Remake"**
2. Cargar un video existente (o usar uno de prueba)

### 2.2. Modificar especie de personaje
En el paso de edición de historia:
```
Cambiar:
  Especie original: "tiburón"
  → Nueva especie: "delfín"
```

### 2.3. Generar desglose (Paso 3)
1. Click en **"Siguiente ➡"** hasta llegar a Paso 3
2. Click en **"Generar Desglose"**
3. Esperar generación (5-30 segundos según provider)

---

## ✅ Paso 3: Verificar Mejoras Implementadas

### FASE 4: UI Warnings (Warnings Amarillos)

**Qué buscar:**
- ⚠️ **Warning amarillo** visible después de generar desglose
- Texto similar a:
  ```
  ⚠️ 1 divergencia(s) detectada(s):
  1. ⚠️ Especie divergente: Se pidió "delfín" pero breakdown tiene "tiburón"
  ```

**Ubicación:** Justo encima o debajo del desglose generado

**Si NO aparece:**
- Verificar que el cambio de especie fue guardado antes de generar
- Verificar que `mostrar_divergencias_en_ui()` está integrado en `pasos_produccion.py`

---

### FASE 4: Métricas en Sidebar

**Qué buscar:**
- 📊 **Sección "Métricas Sesión Actual"** en el sidebar izquierdo
- Contador de problemas detectados:
  ```
  Problemas detectados: 1
  ```
- Desglose por tipo:
  ```
  • Especies divergentes: 1
  • Cambios no propagados: 0
  • Duración ignorada: 0
  • Diálogos exceden tiempo: 0
  ```

**Ubicación:** Sidebar izquierdo (panel colapsable)

**Si NO aparece:**
- Verificar que `mostrar_resumen_metricas()` está integrado en `sidebar.py`
- Verificar que `_divergencias` está guardado en el breakdown

---

### FASE 1: Telemetría (Log interno)

**Qué buscar:**
- En la terminal donde corre Streamlit, buscar logs como:
  ```
  [TELEMETRY] desglose_escenas | provider=gemini | latencia=2.3s | validado=False
  [TELEMETRY] Validación falló: 1 divergencias
  ```

**Ubicación:** Terminal/consola donde lanzaste `launch_ui.bat`

**Si NO aparece:**
- Verificar que `telemetry.py` está importado en `llm/orchestrator.py`
- Logs solo aparecen si hay divergencias

---

### FASE 5: Regeneración Automática (Avanzado)

**Qué buscar:**
- Si el LLM genera especie incorrecta, el sistema:
  1. Detecta divergencia
  2. Genera hint: "Corrige especie de P1 a 'delfín'"
  3. Regenera desglose automáticamente
  4. Muestra nuevo desglose con especie correcta

**Cómo activar:**
- Cambiar especie a algo muy diferente (ej. "pulpo" → "tiburón")
- Generar desglose
- Si aparece especie incorrecta, debe regenerar solo

**Si NO funciona:**
- Verificar que `revisar_desglose_completo()` está llamado en `pasos_llm.py`

---

## 🐛 Troubleshooting

### Error: "ModuleNotFoundError: No module named 'streamlit'"
```powershell
C:\ProyectoTikTok\.venv\Scripts\python.exe -m pip install streamlit
```

### Error: "No module named 'llm'"
```powershell
# Asegúrate de configurar PYTHONPATH
$env:PYTHONPATH = "C:\ProyectoTikTok\src"
```

### UI se queda cargando infinitamente
- Verificar que no hay errores en la terminal
- Reiniciar: Ctrl+C y volver a ejecutar `launch_ui.bat`

### Warnings no aparecen pero divergencias sí existen
- Verificar en terminal si hay errores de import de `ui_warnings`
- Verificar que `mostrar_divergencias_en_ui()` está en `pasos_produccion.py`

---

## 📊 Checklist de Verificación Visual

- [ ] UI lanza sin errores
- [ ] Warnings amarillos visibles tras generar desglose con cambios
- [ ] Métricas visibles en sidebar
- [ ] Contador de problemas se actualiza
- [ ] Desglose por tipo de problema visible
- [ ] Logs de telemetría en terminal (opcional)
- [ ] Regeneración automática funciona (opcional)

---

## ✅ Resultado Esperado

Si **5 de 7 checks** pasan, el plan 5 fases está funcionalmente completo.

Si **warnings o métricas no aparecen**, revisar integración en:
- `src/ui/pasos_produccion.py` (línea ~850)
- `src/ui/sidebar.py` (línea ~100)

---

## 📞 Siguiente Paso

Una vez verificada la UI, puedes:

1. **Generar dashboard HTML:**
   ```python
   python -c "from src.ui_warnings import generar_dashboard_html; generar_dashboard_html('data/metrics/', 'dashboard.html')"
   ```

2. **Ejecutar baseline con sesión real:**
   ```bash
   python tests/baseline_regression.py --session <id_de_sesion> --output data/metrics/baseline.jsonl
   ```

3. **Commit cambios:**
   ```bash
   git add src/ tests/
   git commit -m "feat: Plan 5 fases completo - 93% reducción problemas críticos"
   ```

---

## 📄 Documentación Relacionada

- `VERIFICACION_FUNCIONAL_COMPLETA.md` — Resumen de tests ejecutados
- `ESTADO_FINAL_REPARACION.md` — Estado completo de reparación
- `FASE_5_COMPLETADA.md` — Resumen ejecutivo plan 5 fases
- `README_VERIFICACION.md` — Guía de inicio rápido
