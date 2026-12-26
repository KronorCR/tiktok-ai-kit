# Script para comparar Streamlit vs FastAPI
# Inicia ambos servidores y ejecuta compare_ui.py

Write-Host "=== INICIANDO SERVIDORES ===" -ForegroundColor Cyan

# Iniciar FastAPI en background
$fastapi = Start-Process -FilePath ".\.venv\Scripts\python" -ArgumentList "-m", "uvicorn", "backend.main:app", "--reload", "--port", "8000" -PassThru -NoNewWindow
Write-Host "✓ FastAPI iniciado (PID: $($fastapi.Id))" -ForegroundColor Green

# Esperar 3 segundos
Start-Sleep -Seconds 3

# Iniciar Streamlit en background
$streamlit = Start-Process -FilePath ".\.venv\Scripts\streamlit" -ArgumentList "run", "src\app_v2.py", "--server.port", "8501" -PassThru -NoNewWindow
Write-Host "✓ Streamlit iniciado (PID: $($streamlit.Id))" -ForegroundColor Green

# Esperar 5 segundos para que carguen
Write-Host "`nEsperando 10s para que los servidores carguen..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Ejecutar comparación
Write-Host "`n=== EJECUTANDO COMPARACIÓN ===" -ForegroundColor Cyan
.\.venv\Scripts\python compare_ui.py

# Limpiar procesos
Write-Host "`n=== DETENIENDO SERVIDORES ===" -ForegroundColor Cyan
Stop-Process -Id $fastapi.Id -Force -ErrorAction SilentlyContinue
Stop-Process -Id $streamlit.Id -Force -ErrorAction SilentlyContinue
Write-Host "✓ Servidores detenidos" -ForegroundColor Green
