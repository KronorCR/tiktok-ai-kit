@echo off
cd c:\ProyectoTikTok
.\.venv\Scripts\pytest -q --tb=short > test_results.txt 2>&1
echo Tests completados. Resultados en test_results.txt
type test_results.txt
