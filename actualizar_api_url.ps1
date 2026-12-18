# Script para actualizar la URL de la API después del deploy
# Uso: .\actualizar_api_url.ps1 "https://tu-api.railway.app"

param(
    [Parameter(Mandatory=$true)]
    [string]$ApiUrl,
    
    [string]$ApiKey = ""
)

# Validar URL
if ($ApiUrl -notmatch '^https://') {
    Write-Host "❌ La URL debe empezar con https://" -ForegroundColor Red
    exit 1
}

# Quitar trailing slash si existe
$ApiUrl = $ApiUrl.TrimEnd('/')

# Si no termina en /api, añadirlo
if ($ApiUrl -notmatch '/api$') {
    $ApiUrl = "$ApiUrl/api"
}

Write-Host "🔧 Actualizando configuración del bot..." -ForegroundColor Cyan
Write-Host ""

# 1. Probar que la API funciona
Write-Host "1. Probando conexión a la API..." -ForegroundColor Yellow
try {
    $response = curl "$ApiUrl/health" -UseBasicParsing -TimeoutSec 10
    Write-Host "   ✅ API responde correctamente" -ForegroundColor Green
    Write-Host "   Respuesta: $($response.Content)" -ForegroundColor Gray
} catch {
    Write-Host "   ❌ No se pudo conectar a la API" -ForegroundColor Red
    Write-Host "   Error: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host ""
    Write-Host "⚠️  ¿Estás seguro de que la URL es correcta?" -ForegroundColor Yellow
    $continue = Read-Host "¿Continuar de todos modos? (s/n)"
    if ($continue -ne "s") {
        exit 1
    }
}

# 2. Actualizar .env
Write-Host ""
Write-Host "2. Actualizando .env..." -ForegroundColor Yellow

$envContent = Get-Content .env -Raw
$envContent = $envContent -replace 'API_URL=.*', "API_URL=$ApiUrl"

if ($ApiKey) {
    $envContent = $envContent -replace 'API_KEY=.*', "API_KEY=$ApiKey"
}

Set-Content -Path .env -Value $envContent -NoNewline
Write-Host "   ✅ .env actualizado" -ForegroundColor Green

# 3. Mostrar nueva configuración
Write-Host ""
Write-Host "3. Nueva configuración:" -ForegroundColor Yellow
Write-Host "   API_URL: $ApiUrl" -ForegroundColor Cyan
if ($ApiKey) {
    $maskedKey = $ApiKey.Substring(0, [Math]::Min(10, $ApiKey.Length)) + "..."
    Write-Host "   API_KEY: $maskedKey" -ForegroundColor Cyan
}

# 4. Reiniciar bot
Write-Host ""
Write-Host "4. Reiniciando bot..." -ForegroundColor Yellow

# Detener bot actual
$pythonProcesses = Get-Process -Name python -ErrorAction SilentlyContinue | Where-Object {
    $_.Path -like "*KiroCrew*"
}

if ($pythonProcesses) {
    foreach ($proc in $pythonProcesses) {
        Stop-Process -Id $proc.Id -Force
        Write-Host "   ✅ Bot detenido (PID: $($proc.Id))" -ForegroundColor Green
    }
    Start-Sleep -Seconds 2
}

# Iniciar bot
$PYTHON = "C:\Users\danie\AppData\Local\Programs\KiroCrew\resources\backend-dist\kirocrew-backend\python.exe"

Write-Host "   🚀 Iniciando bot..." -ForegroundColor Cyan
$process = Start-Process -FilePath $PYTHON -ArgumentList "telegram_bot.py" -WorkingDirectory $PWD -WindowStyle Hidden -PassThru

Start-Sleep -Seconds 3

# Verificar que esté corriendo
$running = Get-Process -Id $process.Id -ErrorAction SilentlyContinue

if ($running) {
    Write-Host "   ✅ Bot iniciado correctamente (PID: $($process.Id))" -ForegroundColor Green
} else {
    Write-Host "   ❌ El bot no se inició correctamente" -ForegroundColor Red
    Write-Host "   Revisa los logs con: python telegram_bot.py" -ForegroundColor Yellow
    exit 1
}

# Resumen
Write-Host ""
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "✅ CONFIGURACIÓN ACTUALIZADA" -ForegroundColor Green
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host ""
Write-Host "🤖 Bot corriendo con nueva API" -ForegroundColor Cyan
Write-Host "📡 API URL: $ApiUrl" -ForegroundColor Gray
Write-Host ""
Write-Host "🧪 Prueba en Telegram:" -ForegroundColor Yellow
Write-Host "   /generar Receta de brownies" -ForegroundColor White
Write-Host ""
