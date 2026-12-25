# Diagnóstico: Contaminación de Estilos en Prompts de Escenarios

**Fecha**: 2024-12-25  
**Reportado por**: Usuario  
**Prioridad**: Alta

---

## 🐛 Problema Reportado

**Síntomas**:
1. Los **estilos visuales** (style_prompt) están diseñados para **personajes**, NO para escenarios
2. Se ven **"fugas"** de términos específicos de estilos de personajes en los prompts de escenarios (ej. "Paris", "gem-like", "fruity colors")
3. Los **lugares/escenarios** deben salir del **guion original** generado por Gemini (campo `escenario` en cada scene), NO del catálogo de estilos

---

## 🔍 Diagnóstico

### **Root Cause Identificado**

**Archivo**: `src/historia.py`  
**Función**: `ensamblar_prompt_escenario()` (líneas 730-758)

```python
def ensamblar_prompt_escenario(
    descripcion_visual: str,
    estilo_data: Optional[dict[str, Any]],
    lugar: str = "",
) -> str:
    """Combina descripcion_visual + PLACE + estilo.style_prompt + formato 9:16."""
    desc = str(descripcion_visual or "").strip()
    lugar_str = str(lugar or "").strip()
    
    # ❌ PROBLEMA: style_prompt es para PERSONAJES, no para escenarios
    style_prompt = str((estilo_data or {}).get("style_prompt") or "").strip()
    negative = str((estilo_data or {}).get("negative_rules") or "").strip()
    
    formato = "Vertical 9:16 format, 1080x1920 px."
    avoid = f"\n\nAVOID\n{negative}" if negative else ""
    place_block = f"PLACE\n{lugar_str}" if lugar_str else ""
    
    partes = [p for p in [desc, place_block, style_prompt, formato] if p]
    return "\n\n".join(partes) + avoid
```

**Qué hace actualmente** (INCORRECTO):
1. Recibe `descripcion_visual` del escenario (ej. "Un parque al atardecer")
2. Recibe `lugar` del campo `escenario` de la scene (ej. "El Paseo Romántico")
3. ❌ **Agrega `style_prompt` del estilo** (que habla de personajes: "gem-like skin", "fruity palette", etc.)
4. ❌ **Agrega `negative_rules`** (que habla de personajes: "avoid realistic human", "avoid cetacean")
5. Resultado: prompt contaminado con info de personajes que NO debe estar en escenarios

---

### **Ejemplo de Contaminación**

**Estilo**: `joyitas-mexicanas`  
**style_prompt**:
```
Personajes con piel brillante como gemas, colores intensos (esmeralda, rubí, zafiro), 
iluminación con rim light dorado, estética de gemas preciosas mexicanas.
```

**negative_rules**:
```
Avoid realistic human skin, avoid dull colors, avoid Paris landmarks
```

**Prompt de escenario generado** (ACTUAL - INCORRECTO):
```
El Paseo Romántico

Un parque tranquilo al atardecer, con bancas de madera y farolas antiguas.

PLACE
El Paseo Romántico

Personajes con piel brillante como gemas, colores intensos (esmeralda, rubí, zafiro), 
iluminación con rim light dorado, estética de gemas preciosas mexicanas.  ← ❌ NO DEBE ESTAR

Vertical 9:16 format, 1080x1920 px.

AVOID
Avoid realistic human skin, avoid dull colors, avoid Paris landmarks  ← ❌ "Paris" no tiene sentido aquí
```

**Problema**:
- El generador de imágenes lee "piel brillante como gemas" y lo aplica al **escenario** (árboles brillantes, bancas brillantes)
- El "avoid Paris landmarks" es confuso porque el escenario es "El Paseo Romántico" (nada que ver con París)
- La "estética de gemas" contamina el ambiente del parque

---

### **¿De dónde DEBEN salir los escenarios?**

**Flujo correcto**:

```
1. Usuario proporciona video/idea
   ↓
2. Gemini extrae ficha_maestra (Paso 1)
   ↓
3. Gemini genera 3 versiones de historia (Paso 2)
   - version.ambientacion: "Un mundo futurista con tecnología avanzada"
   ↓
4. Usuario elige versión
   ↓
5. Gemini genera desglose (Paso 3)
   - breakdown.scenes[0].escenario: "Laboratorio de investigación"  ← AQUÍ SE DEFINE EL LUGAR
   - breakdown.scenes[0].action: "P1 examina un dispositivo extraño"
   - breakdown.scenes[1].escenario: "Pasillo oscuro"
   - breakdown.scenes[1].action: "P1 huye de un robot"
   ↓
6. extraer_escenarios_unicos() (pasos_llm.py)
   - Crea un escenario por cada scene
   - escenarios[0].nombre: "Laboratorio de investigación"  ← EL LUGAR VIENE DEL BREAKDOWN
   - escenarios[0].lugar_base: "Laboratorio de investigación"
   ↓
7. enriquecer_escenarios_ollama() (Paso 5)
   - Gemini/Ollama genera:
     - descripcion_visual: "Laboratorio futurista con pantallas holográficas, tubos de ensayo brillantes, luces neón azules"
     - iluminacion: "Luz fría neón azul, sombras duras, contraste alto"
     - elementos_clave: ["pantallas holográficas", "tubos de ensayo", "consola central", "cables colgantes"]
     - prompt_visual_final: descripcion_visual + iluminacion + elementos_clave + "Vertical 9:16, 1080x1920"
   ↓
8. UI Paso 5: Usuario ve el prompt y puede editarlo
   ↓
9. Paso 6: Se genera imagen del escenario usando prompt_visual_final
```

**Dónde NO debe estar `style_prompt`**:
- ❌ En el prompt de escenarios (Paso 5-6)
- ❌ En el prompt de planos/animación (Paso 6)

**Dónde SÍ debe estar `style_prompt`**:
- ✅ En el prompt de **personajes** (Paso 4)
- ✅ En el prompt de **historia/versiones** (Paso 2) - para guiar el casting

---

### **Verificación en el Código**

**Archivo**: `src/llm/steps.py`  
**Función**: `build_escenarios_request()` (líneas 695-765)

```python
def build_escenarios_request(
    escenarios_base: list[dict[str, Any]],
    estilo_data: dict[str, Any] | None,
    idioma: str = "es-419",
    contexto_historia: str = "",
    personajes_fichas: list[dict[str, Any]] | None = None,
    tono: str = "",
) -> LLMRequest:
    estilo_nombre = (estilo_data or {}).get("nombre") or "Estilo elegido"
    # ⚠️ AQUÍ SE LEE style_prompt pero es para personajes, NO para escenarios
    style_prompt = (estilo_data or {}).get("style_prompt") or ""
    
    sistema = (
        f"Eres un director de fotografía y diseñador de producción experto en {estilo_nombre}.\n"
        + f"Enriquece cada escenario con descripción visual vívida, iluminación exacta (key light, rim light, temperatura), textura/atmósfera y elementos clave concretos.\n"
        f"Idioma: {idioma}.\n"
        "Devuelve ÚNICAMENTE JSON válido con el array `escenarios`."
    )
    
    # ✅ CORRECTO: No se usa style_prompt en el sistema ni en el usuario
    # El prompt pide al LLM que genere descripción_visual desde el contexto de la historia
```

**Resultado**: El prompt de `build_escenarios_request()` **NO** usa `style_prompt` directamente. ✅

**Pero**: Cuando se llama a `ensamblar_prompt_escenario()` para generar `prompt_visual_final`, **SÍ se contamina**. ❌

---

## 🎯 Solución Propuesta

### **Fix 1: Remover style_prompt de ensamblar_prompt_escenario()**

**Archivo**: `src/historia.py`  
**Líneas**: 730-758

**ANTES** (incorrecto):
```python
def ensamblar_prompt_escenario(
    descripcion_visual: str,
    estilo_data: Optional[dict[str, Any]],
    lugar: str = "",
) -> str:
    desc = str(descripcion_visual or "").strip()
    lugar_str = str(lugar or "").strip()
    style_prompt = str((estilo_data or {}).get("style_prompt") or "").strip()  # ❌
    negative = str((estilo_data or {}).get("negative_rules") or "").strip()    # ❌
    formato = "Vertical 9:16 format, 1080x1920 px."
    avoid = f"\n\nAVOID\n{negative}" if negative else ""
    place_block = f"PLACE\n{lugar_str}" if lugar_str else ""
    partes = [p for p in [desc, place_block, style_prompt, formato] if p]
    return "\n\n".join(partes) + avoid
```

**DESPUÉS** (correcto):
```python
def ensamblar_prompt_escenario(
    descripcion_visual: str,
    estilo_data: Optional[dict[str, Any]],  # Solo para lighting/mood general
    lugar: str = "",
) -> str:
    """Combina descripcion_visual + PLACE + reglas de iluminación/ambiente + formato 9:16.
    
    NO incluye style_prompt (es para personajes).
    SÍ incluye paleta/iluminación general del estilo si aplica.
    """
    desc = str(descripcion_visual or "").strip()
    lugar_str = str(lugar or "").strip()
    
    # Reglas visuales GENERALES del estilo (iluminación, atmósfera)
    # NO el style_prompt de personajes
    paleta = str((estilo_data or {}).get("paleta_sugerida") or "").strip()
    iluminacion = str((estilo_data or {}).get("iluminacion_escena") or "").strip()
    
    formato = "Vertical 9:16 format, 1080x1920 px."
    place_block = f"PLACE\n{lugar_str}" if lugar_str else ""
    
    # Bloque de ambiente general (opcional)
    ambiente_parts = []
    if paleta:
        ambiente_parts.append(f"Color palette: {paleta}")
    if iluminacion:
        ambiente_parts.append(f"Lighting: {iluminacion}")
    
    ambiente_block = "\n".join(ambiente_parts) if ambiente_parts else ""
    
    partes = [p for p in [desc, place_block, ambiente_block, formato] if p]
    return "\n\n".join(partes)
```

**Cambios**:
1. ❌ **Removido**: `style_prompt` (es para personajes)
2. ❌ **Removido**: `negative_rules` (es para personajes)
3. ✅ **Agregado** (opcional): `paleta_sugerida` (si el estilo tiene paleta general de ambiente)
4. ✅ **Agregado** (opcional): `iluminacion_escena` (si el estilo tiene reglas de iluminación general)

**Nota**: `paleta_sugerida` e `iluminacion_escena` son campos nuevos que se pueden agregar al catálogo de estilos si se desea, pero **NO son obligatorios**. Si no existen, el prompt de escenario solo tiene:
- descripcion_visual (generada por LLM)
- PLACE (nombre del lugar)
- Formato 9:16

---

### **Fix 2: Verificar que el catálogo de estilos NO tenga referencias de lugares**

**Archivo**: `data/estilos_catalogo.json`

**Buscar**:
- Términos como "Paris", "Tokyo", "New York", etc. en `negative_rules` o `leak_terms`

**Acción**:
- Si un estilo tiene "avoid Paris landmarks" pero el estilo NO es específico de París, **remover esa regla**
- Las reglas de lugar deben estar SOLO en estilos que realmente son específicos de un lugar (ej. "steampunk-victorian-london")

---

### **Fix 3: Documentar flujo correcto de lugares/escenarios**

**Archivo**: `ARQUITECTURA_ALMACENAMIENTO.md` o nuevo doc `FLUJO_ESCENARIOS.md`

**Contenido**:
1. Los lugares/escenarios se definen en Paso 3 (Desglose) por Gemini
2. Campo `scene.escenario` contiene el nombre del lugar
3. Paso 5 enriquece visualmente cada lugar (descripción, iluminación, elementos)
4. El `style_prompt` del catálogo es SOLO para personajes
5. Los escenarios pueden tener reglas de ambiente general (paleta, iluminación) pero NO reglas de especies/tipos de personajes

---

## 📋 Tareas

- [ ] **Fix 1**: Modificar `ensamblar_prompt_escenario()` para NO usar `style_prompt` ni `negative_rules`
- [ ] **Fix 2**: Revisar catálogo de estilos y remover referencias de lugares en `negative_rules` que no apliquen
- [ ] **Fix 3**: Documentar flujo correcto de escenarios
- [ ] **Verificación**: Crear sesión de prueba y verificar que prompts de escenarios NO tengan contaminación

---

## 🧪 Verificación Post-Fix

**Comando de verificación**:
```python
python -c "
import sys
sys.path.insert(0, 'src')
from session_store import cargar_sesion_proyecto
from historia import ensamblar_prompt_escenario

sid = 'TU_SESSION_ID'
proyecto = cargar_sesion_proyecto(sid)

escenarios = proyecto.get('escenarios', [])
estilo_data = proyecto.get('estilo_data', {})

print('=== VERIFICACIÓN PROMPTS ESCENARIOS ===')
for esc in escenarios[:3]:
    nombre = esc.get('nombre', '?')
    desc = esc.get('descripcion_visual', '')
    lugar = esc.get('lugar_base', '')
    
    prompt = ensamblar_prompt_escenario(desc, estilo_data, lugar)
    
    print(f'Escenario: {nombre}')
    print(f'Prompt:\n{prompt}')
    print()
    
    # Verificar que NO contenga términos de personajes
    contaminacion = []
    if 'gem' in prompt.lower():
        contaminacion.append('gem')
    if 'skin' in prompt.lower():
        contaminacion.append('skin')
    if 'fruity' in prompt.lower():
        contaminacion.append('fruity')
    if 'cetacean' in prompt.lower():
        contaminacion.append('cetacean')
    if 'paris' in prompt.lower() and 'paris' not in nombre.lower():
        contaminacion.append('paris (fuera de contexto)')
    
    if contaminacion:
        print(f'⚠️ CONTAMINACIÓN DETECTADA: {contaminacion}')
    else:
        print('✅ Prompt limpio (sin contaminación de personajes)')
    print('---')
"
```

**Output esperado** (correcto):
```
=== VERIFICACIÓN PROMPTS ESCENARIOS ===
Escenario: El Paseo Romántico
Prompt:
Un parque tranquilo al atardecer, con bancas de madera y farolas antiguas.

PLACE
El Paseo Romántico

Vertical 9:16 format, 1080x1920 px.

✅ Prompt limpio (sin contaminación de personajes)
---
```

**Output NO deseado** (antes del fix):
```
Escenario: El Paseo Romántico
Prompt:
Un parque tranquilo al atardecer, con bancas de madera y farolas antiguas.

PLACE
El Paseo Romántico

Personajes con piel brillante como gemas...  ← ❌

⚠️ CONTAMINACIÓN DETECTADA: ['gem', 'skin']
---
```

---

**Generado por**: Kiro AI Agent  
**Fecha**: 2024-12-25  
**Estado**: Diagnóstico completo, pendiente implementación de fixes
