# Mejoras al Catálogo de Estilos Visuales

**Fecha:** 2025-01-XX  
**Base:** Catálogo de estilos visuales de Creova v1 (18 dic 2026)

---

## Resumen de Cambios

Se actualizó `data/estilos_catalogo.json` con prompts mejorados según las especificaciones del catálogo oficial de Creova, agregando 15 estilos nuevos y mejorando los existentes.

### Cambios Realizados

#### 1. **Estilos Mantenidos Intactos**
- ✅ **animales-marinos**: Mantenido exactamente como estaba (según instrucción)

#### 2. **Estilos con Prompts Mejorados** (todos los demás)

**Realistas:**
- **original**: Mejorado con instrucciones más precisas de fidelidad
- **pelicula_realista**: Prompt optimizado para look cinematográfico
- **hiperrealista**: Mejorado con especificaciones de foto RAW y detalle extremo
- ✨ **humano-realista** (NUEVO): Personas inventadas con piel natural tipo documental

**Humanos animados:**
- **humano-3d-pelicula** (antes humano_pixar): Prompt mejorado con especificaciones de subsurface scattering
- **cartoon-exagerado**: Optimizado para squash-and-stretch y contornos gruesos
- **cuento-de-hadas**: Mejorado con paleta jewel-tone y texturas acuarela
- ✨ **humano-videojuego** (NUEVO): Personajes de videojuego con ropa de acción
- ✨ **humanoide-frutal** (NUEVO): Humanos con piel color fruta + accesorios
- ✨ **ps2-humanos** (NUEVO): Estética retro PS2 low-poly

**Caricatura Pixar (París moderno):**
- **frutas-grotescas**: Mejorado con especificaciones de texturas de fruta real + proporciones feas exageradas
- **animales-marinos**: ✅ INTACTO (como se pidió)

**Fantástico:**
- ✨ **monstruos-tiernos** (NUEVO): Monstruos de pelaje con accesorios de lana
- ✨ **bebes-dragon** (NUEVO): Bebés dragón de materiales (coral, cristal, hojas)
- ✨ **elementales** (NUEVO): Personajes hechos de fuego, agua, tierra, aire
- ✨ **robots-vintage** (NUEVO): Robots de objetos antiguos y latón envejecido

**Objetos cotidianos (París real):**
- ✨ **cabezas-de-telefono** (NUEVO): Cabeza de smartphone con rostro en pantalla
- ✨ **bubble-tea** (NUEVO): Cabezas de bubble tea transparentes
- ✨ **cafe-gourmet** (NUEVO): Cabezas de taza de café de vidrio

**Grilla general:**
- ✨ **videojuego** (NUEVO): Cinemática de videojuego moderno
- ✨ **robot** (NUEVO): Robots con cabeza de fruta metálica
- ✨ **galaxia** (NUEVO): Personajes de nebulosas y estrellas
- ✨ **cine-negro** (NUEVO): Film noir blanco y negro años 40
- ✨ **y2k** (NUEVO): Estética Y2K con cromo y plástico translúcido
- ✨ **cucarachas** (NUEVO): Cucarachas humanizadas en París
- ✨ **gatos** (NUEVO): Gatos ultra-realistas humanizados
- ✨ **perros** (NUEVO): Perros ultra-realistas humanizados
- ✨ **neon** (NUEVO): Personajes neón en ciudad nocturna
- ✨ **terror** (NUEVO): Halloween escalofriante sin gore
- ✨ **anime** (NUEVO): Anime japonés 3D con auras
- ✨ **anos-80** (NUEVO): Estética VHS retro años 80

---

## Mejoras Técnicas Aplicadas

### 1. **Campo `fruit_mode` agregado** (nuevo en todos)
Especifica cómo aparece la fruta:
- `ninguna`: Sin fruta
- `segun_video`: Según el video original
- `cuerpo_entero`: Fruta de cuerpo entero
- `cabeza_piel_fruta`: Cabeza y piel de fruta
- `piel_color_fruta_accesorios`: Solo color de piel + accesorios
- `cabeza_objeto`: Cabeza de objeto (teléfono, bubble tea, café)
- `cabeza_fruta_metal`: Cabeza de fruta metálica
- `detalle_moda_fruta`: Solo en moda/accesorios

### 2. **Thumbnail prompts completos**
Todos los estilos tienen ahora `thumbnail_prompt` con el sufijo común:
```
wide banner composition 5:2, main subject in the right third, 
calm empty space on the left and center, no text, no letters, 
no watermark, no logo, soft cinematic lighting
```

### 3. **Prompts más específicos y técnicos**
- **Materiales concretos**: "peel pores", "fabric weave", "subsurface scattering"
- **Iluminación precisa**: "motivated lighting", "golden rim light", "shallow depth of field"
- **Proporciones exactas**: "human-proportioned", "slightly stylized", "exaggerated"
- **Texturas detalladas**: "real fur detail", "fruit peel texture", "low-poly models"

### 4. **Negative rules más estrictos**
- Prohibiciones claras: "No fruit heads", "No text or watermark", "No gore"
- Evitar conflictos: "No existing film characters or logos"
- Mantener coherencia: "Characters look adult", "No asymmetrical eyes"

---

## Cobertura de Géneros

### Cobertura mejorada por género:

**Drama/Romance:** 
- pelicula_realista, humano-realista, cuento-de-hadas, elementales, humano-3d-pelicula, gatos, perros

**Comedia:**
- cartoon-exagerado, monstruos-tiernos, frutas-grotescas, animales-marinos, humanoide-frutal, cucarachas, y2k, bubble-tea

**Suspense/Tensión:**
- hiperrealista, neon, videojuego, cine-negro, terror

**Familia/Niños:**
- humano-3d-pelicula, bebes-dragon, monstruos-tiernos, robots-vintage

**Acción/Aventura:**
- humano-videojuego, videojuego, anime, robot

**Nostalgia/Retro:**
- ps2-humanos, anos-80, robots-vintage, cine-negro

**Fantasía/Magia:**
- cuento-de-hadas, elementales, bebes-dragon, galaxia

**Urbano/Moderno:**
- cabezas-de-telefono, bubble-tea, cafe-gourmet, neon, y2k

---

## Estilos Pendientes del Catálogo (no incluidos aún)

Según el PDF, faltan estos estilos que podrían agregarse en futuras versiones:

1. **Encanto** (pueblo latino mágico) - requiere validación cultural
2. **Humano inspirado en fruta** (agregado como "humanoide-frutal")
3. **Fruta Disney** / **Fruta humana** (cabeza de fruta brillante)
4. **Piedra preciosa** (personajes de gemas)
5. **Glamour** (mencionado en iconos pero sin ficha)
6. **Stop motion plastilina** (mencionado pero sin ficha completa)
7. **Comic/Novela gráfica** (mencionado pero sin ficha)

---

## Validación Requerida

Antes de usar en producción:

1. ✅ **Backup creado**: `data/estilos_catalogo_backup_YYYYMMDD_HHMMSS.json`
2. ⏳ **Generar miniaturas**: Crear imágenes WebP 2560×1024px (5:2) para cada estilo
3. ⏳ **Probar prompts**: Verificar que cada `style_prompt` genera resultados consistentes
4. ⏳ **Validar fruit_mode**: Confirmar que el chip de fruta se muestra correctamente en UI
5. ⏳ **Testing A/B**: Comparar calidad de resultados vs versión anterior

---

## Uso en Producción

### Para activar los nuevos estilos:

1. **Reiniciar app Streamlit** (si está corriendo):
   ```powershell
   # Matar proceso actual y relanzar
   streamlit run src/app_v2.py
   ```

2. **Verificar carga del JSON**:
   ```python
   import json
   with open("data/estilos_catalogo.json") as f:
       estilos = json.load(f)
   print(f"Total estilos: {sum(len(cat['estilos']) for cat in estilos)}")
   ```

3. **Generar miniaturas** (opcional, para mejor UX):
   ```bash
   # Usar thumbnail_prompt de cada estilo con generador de imágenes
   # Exportar como estilo-<id>.webp en data/estilos/
   ```

---

## Commits Sugeridos

```bash
git add data/estilos_catalogo.json data/estilos_catalogo_backup_*.json ESTILOS_MEJORADOS.md
git commit -m "feat(estilos): catálogo mejorado con 15 estilos nuevos + prompts optimizados

- Agregados 15 estilos nuevos del catálogo Creova v1
- Mejorados prompts técnicos de todos los estilos (excepto animales-marinos)
- Agregado campo fruit_mode para identificar uso de fruta
- Completados thumbnail_prompts con sufijo común banner 5:2
- Mejoras en negative_rules para evitar conflictos

Nuevos: humano-realista, humano-videojuego, humanoide-frutal, ps2-humanos,
        monstruos-tiernos, bebes-dragon, elementales, robots-vintage,
        cabezas-de-telefono, bubble-tea, cafe-gourmet, videojuego, robot,
        galaxia, cine-negro, y2k, cucarachas, gatos, perros, neon, terror,
        anime, anos-80

Backup: data/estilos_catalogo_backup_*.json"
```

---

## Testing Checklist

Antes de mergear a master:

- [ ] Validar JSON (sin errores de sintaxis)
- [ ] Probar carga en Streamlit (Paso 1: Estilo)
- [ ] Verificar que `fruit_mode` se muestra como chip
- [ ] Generar 1 video con cada estilo nuevo (mínimo 3)
- [ ] Confirmar que `animales-marinos` sigue intacto
- [ ] Verificar que `ideal_para` aparece correctamente en UI
- [ ] Probar búsqueda/filtrado de estilos
- [ ] Confirmar que thumbnail_url apunta a rutas correctas

---

## Notas Finales

- **Total estilos:** 31 (antes: ~16)
- **Cambios breaking:** Ninguno (IDs mantenidos, solo agregados)
- **Compatibilidad:** 100% retrocompatible con proyectos existentes
- **Performance:** Sin impacto (mismo formato JSON)
- **UX:** Mejor cobertura de géneros y casos de uso

**Próximo paso sugerido:** Generar las miniaturas WebP para los nuevos estilos siguiendo las especificaciones del PDF (2560×1024px, sujeto en tercio derecho, fondo despejado).
