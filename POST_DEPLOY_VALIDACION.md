# Checklist de Validación Post-Deploy - Catálogo 58 Estilos

**Fecha deploy:** 2025-01-22  
**Commit:** 6e98ef4  
**Branch:** master → Railway production  
**Cambios:** +27 estilos nuevos (31 → 58 totales)

---

## ✅ Checklist de Validación

### 1. Carga de Aplicación

- [ ] **Streamlit inicia sin errores**
  - Verificar que no hay excepciones en logs de Railway
  - Confirmar que `data/estilos_catalogo.json` se carga correctamente
  - Validar que no hay errores de parsing JSON

- [ ] **UI renderiza correctamente**
  - Página principal carga
  - Selector de estilos está visible
  - No hay errores de imports en `app_v2.py`

---

### 2. Selector de Estilos

- [ ] **Total de estilos correctos**
  - Selector muestra **58 opciones** (antes: 31)
  - Contador de estilos actualizado en UI

- [ ] **Categorías visibles**
  - [x] Realistas (5 estilos)
  - [x] Humanos animados (6 estilos)
  - [x] Caricatura Pixar (9 estilos)
  - [x] Fantástico (4 estilos)
  - [x] Objetos cotidianos (3 estilos)
  - [x] Grilla general (18 estilos)
  - [x] **Materiales** (13 estilos) ← NUEVA categoría

- [ ] **Búsqueda funciona**
  - Buscar "oro" → encuentra `oro-y-cromo`
  - Buscar "encanto" → encuentra `encanto`
  - Buscar "pixel" → encuentra `pixel-art`

---

### 3. Validación de Nuevos Estilos

#### **Realistas**
- [ ] **gorditos-mexicanos**
  - Aparece en selector
  - Descripción se muestra correctamente
  - `ideal_para` incluye: comedia_mexicana, drama_familiar

#### **Caricatura Pixar** (probar 3 de 7)
- [ ] **encanto**
  - `fruit_mode`: cabeza_fruta_sin_cabello_satinada
  - `ideal_para`: seduccion, pareja, romance
  
- [ ] **hollywood-frutal**
  - `fruit_mode`: piel_textura_cascara_tallo_hoja_pelo
  - Descripción menciona "luz cian eléctrico y rojo intenso"

- [ ] **hiperrealista-pixar**
  - Descripción: "El más impresionante"
  - `ideal_para`: viral, impacto_visual

#### **Materiales** (probar 4 de 13)
- [ ] **oro-y-cromo**
  - `fruit_mode`: material_metal_precioso
  - Descripción menciona "reflejos de espejo"

- [ ] **cristal**
  - `fruit_mode`: material_vidrio_soplado
  - `ideal_para`: emotivo, fragil, delicado

- [ ] **lava**
  - `fruit_mode`: material_roca_volcanica
  - Descripción menciona "grietas de lava luminosas"

- [ ] **gomita**
  - `fruit_mode`: material_gummy_candy
  - `ideal_para`: tierno, gracioso, dulce

#### **Grilla general** (probar 2 de 6)
- [ ] **comics**
  - `fruit_mode`: ninguna
  - Descripción menciona "contornos negros, trama de puntos halftone"

- [ ] **pixel-art**
  - `fruit_mode`: ninguna
  - Descripción menciona "16 bits, píxeles grandes visibles"

---

### 4. Validación de Estilos Existentes (Regresión)

- [ ] **animales-marinos** (CRÍTICO - NO DEBE CAMBIAR)
  - Prompt original intacto (231 caracteres)
  - Descripción igual a antes
  - `fruit_mode`: ninguna
  - `ideal_para`: comedia, drama_cotidiano, pleito_vecinos

- [ ] **original**
  - Sigue siendo el estilo por defecto
  - Descripción no cambió

- [ ] **gatos**
  - Funciona igual que antes
  - Sin cambios en prompt

- [ ] **bubble-tea**
  - Descripción ampliada funcionando
  - `ideal_para` incluye historias de jóvenes

---

### 5. Funcionalidad de Creación de Proyecto

- [ ] **Paso 1: Elegir historia**
  - Selector de estilos carga todos los 58
  - Se puede seleccionar un estilo nuevo

- [ ] **Paso 2: Ver estilo**
  - Preview del estilo seleccionado funciona
  - Thumbnail se carga (si existe)
  - Descripción se muestra completa

- [ ] **Crear proyecto con estilo nuevo**
  - Elegir un estilo de Materiales (ej: `oro-y-cromo`)
  - Crear proyecto nuevo
  - Verificar que `style_prompt` se pasa correctamente a generación

- [ ] **Generación funciona**
  - El prompt del nuevo estilo se usa en la generación
  - No hay errores en orquestador LLM
  - Video se genera correctamente

---

### 6. Integración con que_cambia Fix

- [ ] **Remake/Segunda parte**
  - Campo "¿Qué cambia?" aparece en UI
  - Valor se pasa a `pasos_llm.revisar_desglose`
  - Logs muestran que `que_cambia` llega al prompt

- [ ] **Sin conflictos**
  - Commit 0625646 (que_cambia) funciona con commit 6e98ef4 (58 estilos)
  - No hay regresiones

---

### 7. Performance y Estabilidad

- [ ] **Tiempo de carga**
  - App carga en <5 segundos
  - Selector de estilos responde rápido

- [ ] **Memoria**
  - No hay memory leaks observables
  - Railway logs no muestran warnings de memoria

- [ ] **Logs limpios**
  - No hay errores en Railway logs
  - No hay warnings de deprecation

---

## 🐛 Issues Encontrados

_Documentar aquí cualquier problema encontrado durante validación:_

1. **Issue #1:** _Descripción del problema_
   - **Severidad:** Critical / High / Medium / Low
   - **Pasos para reproducir:** ...
   - **Solución propuesta:** ...

2. **Issue #2:** _Descripción del problema_
   - ...

---

## 📊 Métricas de Validación

| Métrica | Objetivo | Resultado | ✓/✗ |
|---------|----------|-----------|-----|
| Estilos totales | 58 | ___ | ___ |
| Categorías | 7 | ___ | ___ |
| Nuevos funcionales | 27 | ___ | ___ |
| Regresiones | 0 | ___ | ___ |
| Errores críticos | 0 | ___ | ___ |
| Tiempo de carga | <5s | ___ | ___ |

---

## ✅ Sign-off

- [ ] **Validación básica completada** (pasos 1-2)
- [ ] **Nuevos estilos validados** (paso 3, mínimo 5 de 27)
- [ ] **Regresión testing** (paso 4, mínimo 3 existentes)
- [ ] **Integración validada** (paso 6)
- [ ] **Performance aceptable** (paso 7)

**Validado por:** _______________  
**Fecha:** _______________  
**Estado final:** ✅ APROBADO / ⚠️ ISSUES MENORES / ❌ BLOQUEADO

---

## 🚀 Próximos Pasos Post-Validación

**Si aprobado:**
1. Generar miniaturas WebP para 27 nuevos estilos
2. Actualizar documentación pública
3. Anunciar nuevos estilos a usuarios

**Si issues encontrados:**
1. Crear hotfix branch
2. Corregir issues críticos
3. Re-deploy y re-validar

---

## 📝 Notas Adicionales

_Agregar aquí cualquier observación relevante durante la validación:_

- 
- 
- 

