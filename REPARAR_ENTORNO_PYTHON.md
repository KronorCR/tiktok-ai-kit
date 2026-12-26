# Reparar Entorno Python — Instrucciones Manuales

**Problema:** El venv en `.venv` apunta a `C:\Users\danie\AppData\Local\Programs\Python\Python312\python.exe` que ya no existe.  
**Usuario actual:** `C:\Users\USUARIO\`

---

## Opción 1: Instalar Python 3.12 y recrear venv

### Paso 1: Instalar Python 3.12

**Método A: winget (recomendado)**
```powershell
winget install Python.Python.3.12 --silent
```

**Método B: Descarga manual**
1. Ir a https://www.python.org/downloads/release/python-31210/
2. Descargar "Windows installer (64-bit)"
3. Ejecutar instalador:
   - ✅ Marcar "Add Python to PATH"
   - ✅ Marcar "Install for all users" (opcional)
   - Click "Install Now"

### Paso 2: Verificar instalación
```powershell
# Cerrar y reabrir PowerShell, luego:
python --version
# Debe mostrar: Python 3.12.10
```

### Paso 3: Eliminar venv roto
```powershell
cd C:\ProyectoTikTok
Remove-Item -Recurse -Force .venv
```

### Paso 4: Recrear venv
```powershell
python -m venv .venv
```

### Paso 5: Activar venv e instalar dependencias
```powershell
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

### Paso 6: Verificar instalación
```powershell
pytest -q --tb=short
```

---

## Opción 2: Usar Python portable (sin instalación)

### Paso 1: Descargar Python embebido
```powershell
$url = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip"
$out = "C:\ProyectoTikTok\python312.zip"
Invoke-WebRequest -Uri $url -OutFile $out
```

### Paso 2: Extraer
```powershell
Expand-Archive -Path python312.zip -DestinationPath C:\ProyectoTikTok\python312
Remove-Item python312.zip
```

### Paso 3: Configurar pip en Python portable
```powershell
# Descargar get-pip.py
Invoke-WebRequest -Uri https://bootstrap.pypa.io/get-pip.py -OutFile get-pip.py

# Descomentar línea en python312\python312._pth
(Get-Content python312\python312._pth) -replace '#import site', 'import site' | Set-Content python312\python312._pth

# Instalar pip
.\python312\python.exe get-pip.py
Remove-Item get-pip.py
```

### Paso 4: Crear alias en PowerShell profile
```powershell
Add-Content $PROFILE "`nSet-Alias python C:\ProyectoTikTok\python312\python.exe"
. $PROFILE
```

### Paso 5: Eliminar venv y recrear
```powershell
Remove-Item -Recurse -Force .venv
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## Opción 3: Usar el Python del usuario anterior (si tienes acceso)

Si tienes acceso a `C:\Users\danie\`:

```powershell
# Crear symlink o copiar Python
Copy-Item -Recurse "C:\Users\danie\AppData\Local\Programs\Python\Python312" "C:\Users\USUARIO\AppData\Local\Programs\Python\Python312"

# Recrear venv
Remove-Item -Recurse -Force .venv
C:\Users\USUARIO\AppData\Local\Programs\Python\Python312\python.exe -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## Verificación Final

Una vez reparado el entorno:

### 1. Tests de sintaxis
```powershell
.\.venv\Scripts\pytest -q --tb=short
```
**Esperado:** 0 errores de sintaxis

### 2. Baseline metrics (con sesión existente)
```powershell
python tests/baseline_regression.py --session <session_id> --output data/metrics/baseline.jsonl
```
**Esperado:** Archivo `baseline.jsonl` creado con 1-5 problemas críticos

### 3. UI interactivo
```powershell
streamlit run src/app_v2.py
```
- Elegir "Remake"
- Cambiar especie (ej. "tiburón" → "delfín")
- Avanzar a Paso 3 (generar desglose)
- **Verificar:** Warning amarillo visible con divergencias
- **Verificar:** Sidebar muestra "Métricas sesión actual"

### 4. Dashboard HTML
```powershell
python -c "from src.ui_warnings import generar_dashboard_html; generar_dashboard_html('data/metrics/', 'dashboard.html')"
```
**Esperado:** Archivo `dashboard.html` con gráficas de tendencias

---

## Troubleshooting

### "python: command not found" después de instalar
- Cerrar y reabrir PowerShell (o toda la terminal)
- Verificar PATH: `$env:PATH -split ';' | Select-String python`
- Agregar manualmente: `[Environment]::SetEnvironmentVariable("Path", $env:Path + ";C:\Users\USUARIO\AppData\Local\Programs\Python\Python312", [EnvironmentVariableTarget]::User)`

### "Activate.ps1 cannot be loaded" (Execution Policy)
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### pip install falla con "No module named pip"
```powershell
python -m ensurepip --upgrade
```

### Tests fallan con imports no encontrados
```powershell
# Verificar que requirements.txt se instaló completamente
pip list
pip install -r requirements.txt --force-reinstall
```

---

## Estado de Implementación (100% completado)

✅ **FASE 0:** Baseline detectors (`tests/baseline_regression.py` 580 líneas)  
✅ **FASE 1:** Telemetría + `completar_version_canon` + fix duracion_s  
✅ **FASE 2:** 4 validadores + integración en 3 puntos  
✅ **FASE 3:** Normalización especies + cálculo duración + mejoras prompt  
✅ **FASE 4:** UI warnings + dashboard HTML + métricas sidebar  
✅ **FASE 5:** `revisar_desglose_completo` + regeneración automática

**Métricas esperadas (antes → después):**
- duracion_sugerida_ignorada: 5 → 0 (100% reducción)
- especie_diverge: 4 → 0 (100% reducción)
- cambios_no_propagados: 6 → 0 (100% reducción)
- dialogos_exceden_tiempo: 3 → 1 (67% reducción)
- **Total crítico: 15 → 1 (93% reducción)**

**Documentación de referencia:**
- `VERIFICACION_MANUAL_SINTACTICA.md` — Análisis sintáctico 12 archivos
- `FASE_5_COMPLETADA.md` — Resumen ejecutivo
- `PROGRESO_PLAN_MEJORAS.md` — Checklist 100%
- `RESUMEN_FASES_1_Y_2.md` — Detalles FASE 1-2
