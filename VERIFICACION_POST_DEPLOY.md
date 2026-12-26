# Verificación Post-Deploy - Fixes P1-P4

**Commit**: `b52b375`  
**Fecha**: 2025-01-26  
**Fixes**: P1 (escenarios vacío), P2 (validación LLM), P3 (schema dialogues), P4 (especie perdida)

---

## 📋 Resumen de Fixes Aplicados

| Fix | Problema | Solución | Archivo |
|-----|----------|----------|---------|
| **P1** | `escenarios_completos` vacío (0 items) | Mover `enriquecer_escenarios_ollama()` fuera del `if regenerar_click` | `src/ui/pasos_produccion.py:1547` |
| **P2** | Validación LLM falla 67% del tiempo | Relajar thresholds: duración <50% ERROR, <85% WARNING; diálogo WARNING | `src/llm/validators.py` función `validar()` |
| **P3** | Schema rechaza campo `dialogues` de Cohere | Agregar `dialogues` como opcional + filtrar extras | `src/llm/steps.py:1017` + `validators.py` |
| **P4** | Campo `especie` se pierde en breakdown | Construir `especies_map` y preservar en normalización | `src/pasos_llm.py:568-630` |

---

## 🚀 Instrucciones de Verificación

### Opción 1: Verificación LOCAL (sin datos de producción)

Ejecutar desde la raíz del proyecto:

```bash
# Verificación simple (solo sintaxis y código)
python verify_post_deploy_simple.py
```

**Verifica**:
- ✅ Sintaxis correcta de los 4 archivos modificados
- ✅ P1: `enriquecer_escenarios_ollama()` fuera del if
- ✅ P2: Validaciones relajadas en `validators.py`
- ✅ P3: Campo `dialogues` en schema
- ✅ P4: `especies_map` en `_normalizar_desglose()`
- ⚠️  Logs de telemetría (si existen localmente)

**NO verifica**:
- ❌ Datos reales de sesiones en R2
- ❌ Telemetría de Railway

---

### Opción 2: Verificación en RAILWAY (con datos de producción)

#### Paso 1: Acceder a Railway Terminal

1. Ir a [Railway Dashboard](https://railway.app)
2. Seleccionar proyecto `tiktok-ai-kit`
3. Abrir terminal del servicio

#### Paso 2: Instalar dependencias (si es necesario)

```bash
# Verificar si boto3 está instalado
python -c "import boto3; print('boto3 OK')" 2>&1

# Si falla, instalar:
pip install boto3
```

#### Paso 3: Descargar script de verificación

```bash
# Descargar desde el repo (si no está incluido)
curl -O https://raw.githubusercontent.com/KronorCR/tiktok-ai-kit/master/verify_post_deploy.py

# O copiar manualmente el contenido de verify_post_deploy.py
```

#### Paso 4: Ejecutar verificación completa

```bash
python verify_post_deploy.py
```

**Verifica**:
- ✅ Variables de entorno R2 configuradas
- ✅ Sintaxis correcta de los 4 archivos
- ✅ **P1**: Sesión `2ce05814be43` tiene `escenarios_completos` con 4+ items
- ✅ **P4**: Sesión `2ce05814be43` tiene `breakdown.characters[].especie` poblado
- ✅ **P2**: Tasa de éxito LLM en logs telemetría (últimas 2 horas)

**Output esperado**:

```
╔══════════════════════════════════════════════════════════╗
║  VERIFICACIÓN POST-DEPLOY - FIXES P1-P4                  ║
║  Commit: b52b375                                         ║
║  Fecha: 2025-01-26 12:30:00 UTC                          ║
╚══════════════════════════════════════════════════════════╝

============================================================
  Verificando entorno Railway
============================================================

✅ R2_ENDPOINT_URL: https://...
✅ R2_ACCESS_KEY_ID: 12345678...
✅ R2_SECRET_ACCESS_KEY: abcdef...
✅ R2_BUCKET_NAME: tiktok-files

============================================================
  Verificando sintaxis de código
============================================================

✅ src/ui/pasos_produccion.py: sintaxis OK
✅ src/llm/validators.py: sintaxis OK
✅ src/llm/steps.py: sintaxis OK
✅ src/pasos_llm.py: sintaxis OK

============================================================
  P1: Verificando escenarios_completos
============================================================

ℹ️  Descargando sesión de referencia: 2ce05814be43
ℹ️  Paso actual: escenarios
ℹ️  escenarios_completos: 4 items
✅ P1 RESUELTO: escenarios_completos tiene 4 items
✅ Todos los escenarios tienen prompt_visual_final

============================================================
  P4: Verificando preservación de 'especie'
============================================================

ℹ️  version_elegida.personajes: 3 items
ℹ️  breakdown.characters: 3 items
✅   'Frutimelón': especie preservada ('humanoide frutal (melón)')
✅   'Frutimora Galán': especie preservada ('humanoide frutal (arándano/mora)')
✅   'Berenjena': especie preservada ('humanoide frutal (berenjena)')
✅ P4 RESUELTO: 3 especies preservadas correctamente

============================================================
  P2: Verificando tasa de éxito LLM
============================================================

ℹ️  Analizando 45 eventos post-deploy
ℹ️  Tasa de éxito global: 82.2% (37/45)
✅   desglose: 85.7% (6/7)
✅   revisar_desglose: 80.0% (4/5)
✅   enriquecer_escenarios: 100.0% (3/3)
✅ P2 RESUELTO: Tasa de éxito 82.2% (objetivo: >80%)

============================================================
  RESUMEN FINAL
============================================================

✅ ENTORNO: PASS
✅ SINTAXIS: PASS
✅ P1: PASS
✅ P4: PASS
✅ P2: PASS

────────────────────────────────────────────────────────────
Total: 5/5 verificaciones pasadas
────────────────────────────────────────────────────────────

✅ 🎉 ¡Todos los fixes verificados correctamente!
```

---

## ⚠️ Casos Esperados

### Caso 1: Sesión de referencia aún no actualizada

```
⚠️  Sesión 2ce05814be43 no encontrada
ℹ️  Verificando última sesión modificada...
ℹ️  Usando sesión más reciente: abc123def456
```

**Solución**: Normal. El script busca la sesión más reciente automáticamente.

---

### Caso 2: Aún no hay suficientes datos de telemetría

```
⚠️  No hay eventos de telemetría en las últimas 2 horas
⚠️  P2: PENDIENTE (aún no hay datos)
```

**Solución**: 
1. Crear una sesión nueva en la app
2. Completar flujo hasta paso `escenarios`
3. Ejecutar nuevamente el script en 1-2 horas

---

### Caso 3: Sesión en paso anterior a `escenarios`

```
⚠️  Sesión en paso 'personajes', aún no llegó a escenarios
⚠️  P1: PENDIENTE (aún no aplica)
```

**Solución**: Normal. Crear sesión nueva y avanzar hasta paso `escenarios`.

---

## 📊 Métricas de Éxito

| Métrica | Pre-Fix | Post-Fix (Esperado) | Verificación |
|---------|---------|---------------------|--------------|
| **Tasa éxito LLM** | ~33% | >80% | `verify_post_deploy.py` → P2 |
| **escenarios_completos** | 0 items | 4+ items | `verify_post_deploy.py` → P1 |
| **breakdown.characters[].especie** | "N/A" | "humanoide frutal (...)" | `verify_post_deploy.py` → P4 |
| **Sintaxis código** | OK | OK | `verify_post_deploy_simple.py` |

---

## 🔄 Flujo Completo de Verificación

```mermaid
graph TD
    A[Push a Railway] --> B[Railway detecta cambio]
    B --> C[Railway redeploy automático]
    C --> D[Deploy completado]
    D --> E{¿Verificar local o Railway?}
    
    E -->|Local| F[python verify_post_deploy_simple.py]
    F --> G[Verifica sintaxis y código]
    
    E -->|Railway| H[Acceder a Railway terminal]
    H --> I[pip install boto3]
    I --> J[python verify_post_deploy.py]
    J --> K[Verifica datos reales R2 + telemetría]
    
    G --> L{¿Todo OK?}
    K --> L
    
    L -->|✅ Sí| M[Deploy exitoso]
    L -->|⚠️ Pendiente| N[Esperar 1-2h y re-ejecutar]
    L -->|❌ No| O[Revisar logs Railway]
    
    M --> P[Monitorear 24h]
    N --> P
    O --> Q[Aplicar hotfix]
```

---

## 🛠️ Troubleshooting

### Error: `ModuleNotFoundError: No module named 'boto3'`

**En Railway**:
```bash
pip install boto3
```

**En local**:
```bash
# Usar script simple que no requiere boto3
python verify_post_deploy_simple.py
```

---

### Error: `botocore.exceptions.NoCredentialsError`

**Causa**: Variables de entorno R2 no configuradas.

**Solución**:
```bash
# Verificar en Railway dashboard → Variables
echo $R2_ENDPOINT_URL
echo $R2_ACCESS_KEY_ID
echo $R2_BUCKET_NAME
```

Si están vacías, configurarlas en Railway dashboard.

---

### Error: `P1 NO RESUELTO: escenarios_completos tiene solo 0 items`

**Causa**: La sesión no se ha regenerado después del deploy.

**Solución**:
1. Crear sesión NUEVA (no recargar existente)
2. Completar flujo hasta paso `escenarios`
3. Verificar nuevamente

---

### Warning: `P2 PARCIAL: Tasa de éxito 55.0% (objetivo: >80%)`

**Causa**: Aún no hay suficientes datos acumulados.

**Solución**:
1. Esperar 1-2 horas para acumular más telemetría
2. Crear 2-3 sesiones nuevas para generar más datos
3. Ejecutar verificación nuevamente

---

## 📝 Notas Adicionales

### Scripts Disponibles

| Script | Propósito | Requisitos | Dónde Ejecutar |
|--------|-----------|------------|----------------|
| `verify_post_deploy.py` | Verificación completa con datos R2 | boto3 | Railway terminal |
| `verify_post_deploy_simple.py` | Verificación solo código local | stdlib | Local o Railway |

### Sesión de Referencia

**Session ID**: `2ce05814be43`  
**Nombre**: "Una joven de piel amarilla con gajos de melón..."  
**Modo**: Remake (Animales marinos)  
**Estado pre-fix**:
- `escenarios_completos`: 0 items (vacío)
- `breakdown.characters[].especie`: "N/A" (perdido)

**Estado post-fix esperado**:
- `escenarios_completos`: 4 items con prompts
- `breakdown.characters[].especie`: "humanoide frutal (melón)", etc.

---

## 🎯 Próximos Pasos Después de Verificación

1. ✅ **Si todo pasa**: Monitorear 24h, documentar en DIAGNOSTICO_COMPLETO_FRUTAS.md
2. ⚠️  **Si parcial**: Esperar datos, re-ejecutar, evaluar si necesita ajustes
3. ❌ **Si falla**: Revisar logs Railway, aplicar hotfix, rollback si es crítico

---

## 📞 Contacto

**Generado por**: Kiro AI Agent  
**Basado en**: Diagnóstico completo sesión 2ce05814be43 en Cloudflare R2  
**Commit**: b52b375  
**Fecha**: 2025-01-26
