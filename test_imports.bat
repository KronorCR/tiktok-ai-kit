@echo off
set PYTHONPATH=C:\ProyectoTikTok\src
cd C:\ProyectoTikTok

echo ============================================================
echo TEST 1: Import validators
echo ============================================================
C:\ProyectoTikTok\.venv\Scripts\python.exe -c "from llm.validators import validar, validar_cambios_aplicados; print('✅ validators OK')"
if %ERRORLEVEL% NEQ 0 (
    echo ❌ FALLO
    exit /b 1
)

echo.
echo ============================================================
echo TEST 2: Import orchestrator
echo ============================================================
C:\ProyectoTikTok\.venv\Scripts\python.exe -c "from llm.orchestrator import call; print('✅ orchestrator OK')"
if %ERRORLEVEL% NEQ 0 (
    echo ❌ FALLO
    exit /b 1
)

echo.
echo ============================================================
echo TEST 3: Import session_store
echo ============================================================
C:\ProyectoTikTok\.venv\Scripts\python.exe -c "from session_store import guardar_sesion_proyecto; print('✅ session_store OK')"
if %ERRORLEVEL% NEQ 0 (
    echo ❌ FALLO
    exit /b 1
)

echo.
echo ============================================================
echo TEST 4: Import baseline_regression
echo ============================================================
C:\ProyectoTikTok\.venv\Scripts\python.exe -c "from tests.baseline_regression import detectar_especie_diverge; print('✅ baseline_regression OK')"
if %ERRORLEVEL% NEQ 0 (
    echo ❌ FALLO
    exit /b 1
)

echo.
echo ============================================================
echo ✅ TODOS LOS IMPORTS FUNCIONAN CORRECTAMENTE
echo ============================================================
echo.
echo Ahora ejecuta pytest:
echo   test_imports.bat pytest
echo.
pause
