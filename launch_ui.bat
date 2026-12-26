@echo off
set PYTHONPATH=C:\ProyectoTikTok\src
cd C:\ProyectoTikTok

echo ============================================================
echo LANZANDO UI STREAMLIT
echo ============================================================
echo.
echo Para verificar las mejoras del Plan 5 Fases:
echo.
echo 1. Elegir "Remake"
echo 2. Cambiar especie (ej. "tiburon" -^> "delfin")
echo 3. Avanzar a Paso 3 -^> Generar desglose
echo 4. VERIFICAR warnings amarillos con divergencias
echo 5. VERIFICAR metricas en sidebar
echo.
echo ============================================================
echo.

C:\ProyectoTikTok\.venv\Scripts\python.exe -m streamlit run src/app_v2.py

pause
