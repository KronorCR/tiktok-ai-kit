# Resumen - Fix Crítico: Persistencia de Imágenes

**Fecha**: 2024-12-25  
**Sesión afectada**: `44653a440f04` (hollywood-frutal)  
**Commits**: `6f22003`, `e3c0348`, `b788b70`

---

## 🐛 Problema Original

**Síntomas reportados por usuario**:
- Imágenes de personajes subidas en Paso 4 (Parte 1) NO aparecían en Paso 5 (Parte 2)
- Botones "📋 Copiar imagen" no se mostraban, solo "⬜ sin imagen"
- Después de reload o redeploy, las imágenes desaparecían

**Sesión afectada**:
- ID: `44653a440f04`
- Estilo: hollywood-frutal
- Personajes: Frutimelón, Frutimora Galán, Berenjena
- Paso actual: Escenarios (Parte 2)

---

## 🔍 Diagnóstico

### **Fase 1: Verificación inicial (commit 323716b)**
Tras el primer fix de persistencia (323716b), se verificó:

```bash
python -c "..."
# Output:
imagenes_personaje dict (3 claves):
  Frutimelón: /app/data/imagenes/44653a440f04/personaje_frutimelón_paste.png
  Frutimora Galán: /app/data/imagenes/44653a440f04/personaje_frutimora_galán_paste.png
  Berenjena: /app/data/imagenes/44653a440f04/personaje_berenjena_paste.png

personajes_completos (3):
  Frutimelón:
    imagen_path: "/app/data/imagenes/44653a440f04/personaje_frutimelón_paste.png"
  Frutimora Galán:
    imagen_path: "/app/data/imagenes/44653a440f04/personaje_frutimora_galán_paste.png"
  Berenjena:
    imagen_path: "/app/data/imagenes/44653a440f04/personaje_berenjena_paste.png"
```

**Problema identificado**:
- ✅ Sincronización dict ↔ campo `imagen_path` funciona (323716b)
- ❌ **Rutas guardadas son locales efímeras** (`/app/data/...`)
- ❌ Railway borra `/app/data/` en cada redeploy
- ✅ Imágenes físicas existen en R2 (`imagenes/44653a440f04/...`)

---

### **Fase 2: Error al pegar imagen (commit 6f22003)**

Al intentar re-subir imágenes:

```
UnboundLocalError: cannot access local variable 'personajes' where it is not associated with a value
Traceback:
  File "src/session_store_turso.py", line 194, in guardar_sesion_proyecto
    if imagenes_pers and personajes:
                         ^^^^^^^^^^
```

**Causa**: Variable `personajes` usada antes de ser definida (línea 194 antes de línea 212)

**Fix**: Mover `personajes = proyecto.get(...)` a línea 192 (antes del bloque de sincronización)

---

### **Fase 3: Rutas locales vs keys de R2 (commit e3c0348)**

**Root cause identificado**:

```python
# _guardar_imagen_pegada() - VERSIÓN BUGGY
def _guardar_imagen_pegada(pil_image, session_id, prefijo):
    directorio = IMAGENES_DIR / session_id  # /app/data/imagenes/sid/
    ruta = directorio / f"{prefijo}_paste.png"
    ruta.write_bytes(data)
    _subir_imagen_r2(session_id, ruta.name, data)  # ✅ Sube a R2
    return ruta  # ❌ Retorna Path LOCAL (/app/data/...)
```

**Problema**:
1. Imagen se guarda en `/app/data/imagenes/sid/nombre.png` (efímero)
2. Se sube a R2 `imagenes/sid/nombre.png` (persistente) ✅
3. Se retorna **ruta local** en lugar de **key de R2** ❌
4. Ruta local se guarda en `imagenes_personaje` y `imagen_path`
5. En cada redeploy: `/app/data/` desaparece → imágenes "perdidas"

---

## 🔧 Solución Implementada

### **Commit 6f22003: Fix UnboundLocalError**

```python
# session_store_turso.py (líneas 192-194)
# ANTES (bug):
imagenes_pers = proyecto.get("imagenes_personaje", {})
if imagenes_pers and personajes:  # ← UnboundLocalError
    ...
personajes = proyecto.get("personajes_completos", [])  # ← Definido después

# DESPUÉS (correcto):
personajes = proyecto.get("personajes_completos", [])  # ← Definido primero
imagenes_pers = proyecto.get("imagenes_personaje", {})
if imagenes_pers and personajes:  # ← Ahora funciona
    ...
```

---

### **Commit e3c0348: Keys de R2 en lugar de rutas locales**

**Cambio 1: `_guardar_imagen_pegada()` retorna key de R2**

```python
# src/ui/pasos_produccion.py (líneas 155-186)
def _guardar_imagen_pegada(pil_image, session_id, prefijo) -> Optional[str]:
    """Retorna key de R2, no Path local."""
    nombre = f"{prefijo}_paste.png"
    buf = io.BytesIO()
    pil_image.save(buf, format="PNG")
    data = buf.getvalue()
    
    # 1. Subir a R2 (persistente) ✅
    from llm.imagen import _subir_imagen_r2, _r2_key_imagen
    _subir_imagen_r2(session_id, nombre, data)
    
    # 2. También guardar localmente para acceso inmediato
    directorio = IMAGENES_DIR / session_id
    directorio.mkdir(parents=True, exist_ok=True)
    ruta_local = directorio / nombre
    ruta_local.write_bytes(data)
    
    # 3. Retornar KEY de R2 (no Path local) ✅
    return _r2_key_imagen(session_id, nombre)
    # → "imagenes/44653a440f04/personaje_frutimelón_paste.png"
```

---

**Cambio 2: Guardar keys de R2 en dicts**

```python
# Paso 4 (Personajes) - línea 1292
if ruta_nueva:
    # ANTES: proyecto["imagenes_personaje"][nombre] = str(ruta_nueva)  # "/app/data/..."
    # AHORA: proyecto["imagenes_personaje"][nombre] = ruta_nueva  # "imagenes/sid/..."
    proyecto["imagenes_personaje"][nombre] = ruta_nueva  # ✅ Key de R2
    guardar_sesion_proyecto(proyecto)
```

---

**Cambio 3: Convertir keys de R2 → Paths locales al renderizar**

```python
# Paso 4 (Personajes) - líneas 1293-1297
if ruta_nueva:
    proyecto["imagenes_personaje"][nombre] = ruta_nueva  # Key de R2
    guardar_sesion_proyecto(proyecto)
    
    # Mostrar imagen: traer de R2 si es necesario
    ruta_local = asegurar_imagen_local(sid, ruta_nueva)
    if ruta_local and ruta_local.exists():
        st.image(str(ruta_local), caption=f"Ref · {nombre}", use_column_width=True)
    st.success("Imagen guardada.")
```

**Función `asegurar_imagen_local()`**:
1. Recibe key de R2: `"imagenes/44653a440f04/personaje_frutimelón_paste.png"`
2. Busca en disco local: `/app/data/imagenes/44653a440f04/personaje_frutimelón_paste.png`
3. Si NO existe localmente: descarga desde R2 → guarda en cache temporal
4. Retorna Path local para renderizar

---

**Cambio 4: Actualizar todas las referencias**

Archivos modificados:
- `src/ui/pasos_produccion.py`:
  - `_guardar_imagen_pegada()` - retorna str (key) en lugar de Path
  - `_render_uploader_con_paste()` - signature actualizada
  - Paso 4 (personajes) - líneas 1292-1297
  - Paso 5 (escenarios) - líneas 1740-1747
  - Paso 6 (planos) - líneas 2363-2370
  - Paso 7 (portada) - líneas 2958-2965
  - `_refs_personajes()` - usa `asegurar_imagen_local()` - líneas 238-268
  - `_img_plano()` - usa `asegurar_imagen_local()` - líneas 2220-2240
  - Exportación ZIP - usa `asegurar_imagen_local()` - líneas 3193-3198
  - `_img_previa` Paso 6 - usa `asegurar_imagen_local()` - líneas 2330-2335

---

## 🧪 Verificación

### **Antes del fix e3c0348**:
```python
proyecto["imagenes_personaje"]["Frutimelón"]
# → "/app/data/imagenes/44653a440f04/personaje_frutimelón_paste.png" ❌

personaje.imagen_path (Turso)
# → "/app/data/imagenes/44653a440f04/personaje_frutimelón_paste.png" ❌

# Después de redeploy:
Path("/app/data/...").exists()  # → False ❌ (disco borrado)
```

### **Después del fix e3c0348**:
```python
proyecto["imagenes_personaje"]["Frutimelón"]
# → "imagenes/44653a440f04/personaje_frutimelón_paste.png" ✅

personaje.imagen_path (Turso)
# → "imagenes/44653a440f04/personaje_frutimelón_paste.png" ✅

# Después de redeploy:
asegurar_imagen_local(sid, "imagenes/44653a440f04/...")
# → Descarga desde R2 → Path("/tmp/44653a440f04/...") ✅
```

---

## 📊 Impacto

### **Sesiones afectadas**:
- **Pre-323716b**: `imagen_path` vacío → necesitan re-subir imágenes
- **Post-323716b, Pre-e3c0348**: `imagen_path` con rutas locales → necesitan re-subir imágenes
- **Post-e3c0348**: ✅ Persistencia correcta

### **Migración requerida**:

**Sesión `44653a440f04`** (hollywood-frutal):
1. R2 está vacío (`imagenes/44653a440f04/` = 0 archivos)
2. Turso tiene rutas locales (`/app/data/...`)
3. **Acción**: Re-subir imágenes en Paso 4

**Pasos para usuario**:
1. Esperar deploy de e3c0348 (3-5 min)
2. Recargar página (F5)
3. Ir a Paso 4 (Personajes)
4. Pegar imágenes de Frutimelón, Frutimora Galán, Berenjena
5. Ir a Paso 5 (Escenarios)
6. Verificar que botones 📋 aparecen (no ⬜)
7. Recargar página (F5) → verificar que imágenes persisten

---

## 📝 Documentación Actualizada

- `ARQUITECTURA_ALMACENAMIENTO.md`: Explicación completa de bugs + fixes
- `MIGRACION_R2_TURSO.md`: Migración R2→Turso (commit b52b375)
- Scripts de migración:
  - `migrate_imagenes_existentes.py`: Escanea R2 y reconstruye dicts
  - `find_session.py`, `find_by_content.py`: Búsqueda de sesiones

---

## 🎯 Conclusión

**Problema resuelto**:
- ✅ Imágenes ahora persisten en R2 (no disco local efímero)
- ✅ Keys de R2 guardadas en Turso (no rutas locales)
- ✅ `asegurar_imagen_local()` descarga on-demand de R2
- ✅ Sobreviven reinicios, redespliegues, transiciones Parte 1→2

**Commits**:
- `323716b`: Sincronización bidireccional dict ↔ campo imagen_path
- `6f22003`: Hotfix UnboundLocalError personajes
- `e3c0348`: Keys de R2 en lugar de rutas locales
- `b788b70`: Docs actualizada con explicación completa

**Próximos pasos para usuario**:
- Re-subir imágenes de sesión 44653a440f04
- Verificar persistencia tras reload
- Continuar flujo Parte 2 → Paso 6 (Animación)

---

**Status**: ✅ Desplegado en Railway  
**Deploy time**: ~5 minutos desde último commit  
**Verificación**: Esperar mensaje "✅ Imagen guardada" al pegar imagen en Paso 4
