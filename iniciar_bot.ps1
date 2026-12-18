# Script para iniciar el bot de Telegram en Windows
# Usa el Python de Kiro Crew

$PYTHON = "C:\Users\danie\AppData\Local\Programs\KiroCrew\resources\backend-dist\kirocrew-backend\python.exe"

Write-Host "🤖 Iniciando Bot de Telegram..." -ForegroundColor Cyan
Write-Host ""

# Verificar que existe .env
if (-Not (Test-Path ".env")) {
    Write-Host "❌ Falta archivo .env" -ForegroundColor Red
    Write-Host "   Copia .env.example y llénalo con tus valores" -ForegroundColor Yellow
    exit 1
}

# Verificar dependencias
Write-Host "🔍 Verificando dependencias..." -ForegroundColor Yellow
& $PYTHON -c "import telegram" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "⚙️  Instalando python-telegram-bot..." -ForegroundColor Yellow
    & $PYTHON -m pip install python-telegram-bot python-dotenv --quiet
}

# Iniciar bot
Write-Host "✅ Iniciando bot..." -ForegroundColor Green
Write-Host "   Presiona Ctrl+C para detener" -ForegroundColor Gray
Write-Host ""

& $PYTHON telegram_bot.py
