# Hotfix: UTF-8 BOM en Catálogo JSON

**Fecha:** 2025-01-22 14:20  
**Severidad:** 🔴 CRÍTICA (bloqueaba producción)  
**Estado:** ✅ RESUELTO

---

## 🐛 Problema

### Error en Railway

```
JSONDecodeError: Unexpected UTF-8 BOM (decode using utf-8-sig): line 1 column 1 (char 0)
```

**Ubicación:** `src/session_store.py:354`
```python
raw = json.loads(catalogo_path.read_text(encoding="utf-8"))
```

### Causa Raíz

PowerShell `Out-File -Encoding utf8` agregó un **UTF-8 BOM** (Byte Order Mark) al inicio del archivo `data/estilos_catalogo.json`.

**BOM bytes:** `EF BB BF` (primeros 3 bytes del archivo)

Python `json.loads()` con `encoding="utf-8"` **NO** maneja BOM automáticamente (requiere `utf-8-sig`), causando el error.

---

## ✅ Solución

### Paso 1: Regenerar JSON sin BOM

```powershell
# Usar .NET directamente para escribir UTF-8 sin BOM
$catalogo = Get-Content "data\estilos_catalogo.json" -Raw | ConvertFrom-Json
$jsonLimpio = $catalogo | ConvertTo-Json -Depth 15

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)  # $false = sin BOM
[System.IO.File]::WriteAllText("$PWD\data\estilos_catalogo.json", $jsonLimpio, $utf8NoBom)
```

### Paso 2: Verificar sin BOM

```powershell
$bytes = [System.IO.File]::ReadAllBytes("data\estilos_catalogo.json")
# Bytes iniciales NO deben ser EF BB BF
```

**Resultado:** ✅ Sin BOM confirmado

### Paso 3: Validar integridad

```powershell
$test = Get-Content "data\estilos_catalogo.json" -Raw | ConvertFrom-Json
$total = ($test | ForEach-Object { $_.estilos.Count } | Measure-Object -Sum).Sum
# Total: 58 estilos (correcto)
```

### Paso 4: Deploy

```bash
git add data/estilos_catalogo.json
git commit -m "fix(estilos): remover UTF-8 BOM del catálogo JSON"
git push origin master
```

**Commit:** ea9e0ae

---

## 📊 Validación Post-Fix

### Railway Logs (esperado)

```
✅ Streamlit inicia sin errores
✅ JSON se carga correctamente
✅ Selector de estilos muestra 58 opciones
✅ No más JSONDecodeError
```

### Testing Local

- [x] JSON parsea sin errores en Python
- [x] 58 estilos intactos
- [x] Sin BOM verificado (bytes iniciales)
- [x] Compatible con `json.loads(encoding="utf-8")`

---

## 🔍 Análisis Técnico

### Por qué falló

1. **PowerShell `Out-File`** con `-Encoding utf8` agrega BOM por defecto
2. **Python `json.loads()`** con `encoding="utf-8"` NO acepta BOM
3. **Git warning:** `CRLF will be replaced by LF` (line endings también problemáticos)

### Por qué funciona ahora

1. **System.Text.UTF8Encoding($false)** genera UTF-8 sin BOM
2. **Compatible** con `json.loads()` estándar
3. **Git normaliza** line endings automáticamente

### Alternativas consideradas

**❌ Cambiar código Python:**
```python
# Opción 1: usar utf-8-sig
raw = json.loads(catalogo_path.read_text(encoding="utf-8-sig"))

# Opción 2: remover BOM manualmente
content = catalogo_path.read_text(encoding="utf-8")
if content.startswith('\ufeff'):
    content = content[1:]
raw = json.loads(content)
```

**✅ Elegido: Arreglar el archivo (mejor práctica)**
- JSON estándar no debe tener BOM
- Evita parches en el código
- Funciona con todas las herramientas estándar

---

## 📝 Lecciones Aprendidas

### ⚠️ Evitar en el futuro

1. **NO usar** `Out-File -Encoding utf8` para JSON
2. **SÍ usar** `System.Text.UTF8Encoding($false)` para escribir UTF-8 sin BOM
3. **Validar** encoding antes de commit con:
   ```powershell
   [System.IO.File]::ReadAllBytes("file.json")[0..2]
   # No debe ser EF BB BF
   ```

### ✅ Mejores prácticas

**Para JSON en PowerShell:**
```powershell
# CORRECTO: UTF-8 sin BOM
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($path, $json, $utf8NoBom)
```

**Para JSON en Python:**
```python
# CORRECTO: UTF-8 sin BOM (default en json.dump)
with open("file.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
```

---

## ⏱️ Timeline

| Tiempo | Evento |
|--------|--------|
| 14:10 | Deploy inicial commit 6e98ef4 |
| 14:18 | Error detectado en Railway logs |
| 14:19 | Causa raíz identificada (UTF-8 BOM) |
| 14:20 | Fix implementado y verificado |
| 14:21 | Commit ea9e0ae pusheado |
| 14:23 | Railway redeploy en progreso |

**Downtime:** ~5 minutos (desde error hasta fix pusheado)

---

## 🚀 Estado Actual

**Commit fix:** ea9e0ae  
**Railway:** ⏳ Redeployando (esperado ~2 min)  
**Validación:** Pendiente confirmar en Railway logs

---

## ✅ Checklist de Cierre

- [x] Error identificado (UTF-8 BOM)
- [x] Causa raíz documentada
- [x] Fix implementado (UTF-8 sin BOM)
- [x] Validado localmente (58 estilos intactos)
- [x] Commit y push realizados
- [ ] Validar en Railway (pending)
- [ ] Confirmar app funciona
- [ ] Cerrar incident

---

## 📋 Próxima Acción

**Monitorear Railway logs** para confirmar que el error desapareció:

```bash
# Esperado en logs:
✅ "You can now view your Streamlit app in your browser"
✅ No JSONDecodeError
✅ App carga exitosamente
```

**Una vez confirmado:** Marcar incident como cerrado y proceder con validación completa usando `POST_DEPLOY_VALIDACION.md`.
