# HOTFIX #2: Campo 'nombre' Faltante en Categorías

**Fecha:** 2026-12-22 14:24:46
**Commit:** aaaae37
**Severidad:** CRÍTICA (bloqueaba UI)

## Problema

Tras resolver el UTF-8 BOM (commit ea9e0ae), la validación local detectó que todos los nombres de categorías aparecían vacíos en PowerShell. El JSON tenía la estructura correcta (7 categorías, 58 estilos) pero faltaba el campo `nombre` a nivel raíz de cada categoría.

### Error detectado
```
PS> $json | ForEach-Object { Write-Host "$($_.nombre): $($_.estilos.Count)" }
 : 5 estilos    # nombre vacío
 : 6 estilos    # nombre vacío
 : 13 estilos   # nombre vacío
```

Streamlit necesita `categoria.nombre` para renderizar el selector de estilos. Sin este campo, la UI mostraría categorías sin nombre.

## Causa Raíz

El script PowerShell de generación (commit 6e98ef4) creó la estructura JSON con:
- ✓ `categoria` (campo redundante en cada estilo)
- ✓ `descripcion_categoria`
- ✓ `estilos[]`
- ✗ **Faltaba** `nombre` a nivel del objeto categoría

## Solución Aplicada

```powershell
# Extraer nombre del primer estilo de cada categoría
for ($i = 0; $i -lt $json.Count; $i++) {
    $cat = $json[$i]
    if ($cat.estilos.Count -gt 0) {
        $nombreCat = $cat.estilos[0].categoria
        $cat | Add-Member -NotePropertyName "nombre" -NotePropertyValue $nombreCat -Force
    }
}

# Guardar sin BOM
$jsonText = $json | ConvertTo-Json -Depth 10 -Compress:$false
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText("$PWD\data\estilos_catalogo.json", $jsonText, $utf8NoBom)
```

## Validación Post-Fix

✅ **Total estilos:** 58 / 58 esperados
✅ **Categorías con nombres:**
  1. Realistas : 5 estilos
  2. Humanos animados : 6 estilos
  3. Caricatura Pixar (París moderno) : 9 estilos
  4. Fantástico : 4 estilos
  5. Objetos cotidianos (París real) : 3 estilos
  6. Grilla general : 18 estilos
  7. Materiales : 13 estilos

✅ **animales-marinos:** Intacto (231 chars)
✅ **UTF-8 sin BOM:** Verificado (Railway compatible)
✅ **Nuevos estilos clave:** oro-y-cromo, encanto, gorditos-mexicanos, comics, holografico, chibi-fruta, pixel-art

## Timeline

| Hora | Acción |
|------|--------|
| T+0  | Hotfix #1 (ea9e0ae) - Remover BOM |
| T+5  | Validación local detecta nombres vacíos |
| T+7  | Hotfix #2 (aaaae37) - Agregar campo nombre |
| T+9  | Push a Railway, redeploy automático |

## Estado Actual

- **Downtime acumulado:** ~10min (desde primer error BOM)
- **Commits de fix:** 2 (ea9e0ae + aaaae37)
- **Archivos afectados:** 1 (data/estilos_catalogo.json)
- **Tests afectados:** Ninguno (tests usan mocks, no JSON real)
- **Railway:** Redeployando con commit aaaae37

## Próximos Pasos

1. ✅ Push completado
2. ⏳ Monitorear logs de Railway
3. ⏳ Validar que Streamlit carga sin errores
4. ⏳ Verificar selector muestra 7 categorías con nombres
5. ⏳ Completar checklist POST_DEPLOY_VALIDACION.md

## Lecciones

1. **Validación de estructura JSON:** PowerShell `ConvertFrom-Json` puede cargar JSON válido pero con campos faltantes que rompen contratos de la app
2. **Tests de integración:** Falta test que valide estructura completa de `estilos_catalogo.json` contra schema esperado por `session_store.py`
3. **Proceso de generación:** Scripts de generación de JSON deben validarse contra schema antes de commit

---
Generado automáticamente: 2026-12-22 14:24:46
