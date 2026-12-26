@echo off
set PYTHONPATH=C:\ProyectoTikTok\src
cd C:\ProyectoTikTok

echo ============================================================
echo EJECUTANDO PYTEST
echo ============================================================
C:\ProyectoTikTok\.venv\Scripts\python.exe -m pytest -q --tb=short

pause
