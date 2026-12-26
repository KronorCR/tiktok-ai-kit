# Test simple del endpoint generar-ideas
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

Write-Host "`n=== TEST ENDPOINT /generar-ideas ===" -ForegroundColor Cyan
Write-Host "URL: http://localhost:8000/api/historia/generar-ideas" -ForegroundColor Gray
Write-Host "Timeout: 30 segundos`n" -ForegroundColor Gray

$body = @{
    estilo_nombre = "ciencia ficcion"
} | ConvertTo-Json

Write-Host "Enviando petición..." -ForegroundColor Yellow
$start = Get-Date

try {
    $response = Invoke-RestMethod `
        -Uri "http://localhost:8000/api/historia/generar-ideas" `
        -Method POST `
        -Body $body `
        -ContentType "application/json" `
        -TimeoutSec 30
    
    $elapsed = ((Get-Date) - $start).TotalSeconds
    
    Write-Host "`n✓ ÉXITO en $([math]::Round($elapsed, 2))s`n" -ForegroundColor Green
    
    Write-Host "Ideas generadas:" -ForegroundColor Cyan
    $response.ideas | ForEach-Object {
        Write-Host "  - $_" -ForegroundColor White
    }
    Write-Host ""
    
} catch {
    $elapsed = ((Get-Date) - $start).TotalSeconds
    Write-Host "`n✗ ERROR después de $([math]::Round($elapsed, 2))s" -ForegroundColor Red
    Write-Host "Mensaje: $($_.Exception.Message)" -ForegroundColor Yellow
    
    if ($_.ErrorDetails.Message) {
        Write-Host "Detalles del servidor:" -ForegroundColor Yellow
        Write-Host $_.ErrorDetails.Message -ForegroundColor Gray
    }
    Write-Host ""
    exit 1
}
