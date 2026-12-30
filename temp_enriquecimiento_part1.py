"""
src/llm/enriquecimiento.py

Enriquecimiento visual automático de ficha_maestra usando Gemini 2.0 Flash Vision API.

Analiza frames del video para extraer:
- Códigos de color hex precisos
- Texturas con parámetros medibles
- Iluminación técnica (temperatura Kelvin + ángulos)
- Dimensiones aproximadas de objetos

Autor: ProyectoTikTok
Fecha: 2024
"""
from __future__ import annotations

import json
import logging
import re
import time
from collections import deque
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Callable, Literal, TypedDict

from PIL import Image

# Imports internos del proyecto
from constants import (
    get_preprocessed_dir,
    MAX_FRAMES_GEMINI,
    MAX_FRAMES_POR_PERSONAJE,
    MAX_FRAMES_POR_ESCENARIO,
    MIN_BRILLO_FRAME,
    MAX_BLUR_VARIANCE,
    GEMINI_RATE_LIMIT_RPM,
    ENRIQUECIMIENTO_TIMEOUT_S,
)

# Logger
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# TypedDicts para tipos de retorno
# ---------------------------------------------------------------------------

class EnriquecimientoStats(TypedDict):
    """Estadísticas del proceso de enriquecimiento."""
    personajes_enriquecidos: int
    escenarios_enriquecidos: int
    campos_agregados: int
    tiempo_s: float
    frames_usados: int
    llamadas_llm: int


class ProgressCallback(TypedDict):
    """Datos para callback de progreso a UI."""
    fase: str  # "seleccionando_frames" | "analizando_personajes" | "analizando_escenarios" | "guardando"
    progreso: float  # 0.0 - 1.0
    detalle: str  # Ej: "Analizando P1 (Melona)..."


# ---------------------------------------------------------------------------
# Constantes - Prompts para Gemini Vision
# ---------------------------------------------------------------------------

PROMPT_PERSONAJE_TEMPLATE = """
Eres un experto en análisis visual técnico para generación de video con IA.

Analiza estos {num_frames} frames del personaje **{nombre}** (ID: {id}) y extrae detalles visuales precisos.

**Descripción actual del personaje:**
{descripcion_actual}

**Tu tarea:**
Extraer información técnica visual precisa en formato JSON. Usa SOLO lo que ves en los frames.

**1. Colores (códigos hex #RRGGBB):**
   - piel
   - cabello
   - ojos
   - rubor (si visible)
   - Otros rasgos distintivos (ej: "melon", "hojas", etc.)

**2. Texturas detalladas (con parámetros):**
   Describe cada parte con:
   - Tipo de superficie (mate/satinado/brillante/rugoso)
   - Rugosidad estimada (0.0=liso perfecto, 1.0=muy rugoso)
   - Detalles visibles (poros, vetas, patrones)

**3. Iluminación del personaje:**
   Para cada fuente de luz visible:
   - Tipo (luz_clave, luz_relleno, contraluz, etc.)
   - Temperatura Kelvin estimada (2000-7000K: 2000=cálida naranja, 5000=neutra, 7000=fría azul)
   - Dirección angular (ej: "45° izquierda-superior", "90° derecha", "posterior")

**4. Medidas aproximadas:**
   Dimensiones visibles en mm o cm:
   - Ojos: diámetro aproximado
   - Cejas: grosor aproximado
   - Boca: ancho aproximado
   - Otros rasgos medibles

**5. Ropa (si visible en estos frames):**
   Por cada prenda:
   - Colores hex
   - Material específico (ej: "algodón felpa 280 g/m²", "tejido canalé")
   - Detalles de textura (costuras, botones, cierres, patrones)

**RESTRICCIONES:**
- Usa SOLO códigos hex (#RRGGBB en MAYÚSCULAS), NO nombres de colores
- Temperaturas Kelvin entre 2000-7000K
- Dimensiones con unidades (mm, cm)
- Si algo no es visible en los frames, omite ese campo (NO uses "N/A" ni "desconocido")
- Sé preciso pero conciso

**FORMATO DE SALIDA (JSON):**
{{
  "colores_hex": {{
    "piel": "#FFD93D",
    "cabello": "#000000",
    ...
  }},
  "texturas_detalladas": {{
    "piel": "acabado liso mate, rugosidad 0.15, sin poros visibles",
    "cabello": "textura lisa brillante, especularidad alta en zonas iluminadas",
    ...
  }},
  "iluminacion_personaje": {{
    "luz_clave": "3200K ámbar desde 45° izquierda-superior, intensidad alta",
    "luz_relleno": "5000K neutra difusa desde derecha, intensidad media",
    "contraluz": "6500K fría desde ventana posterior, intensidad baja"
  }},
  "medidas_aproximadas": {{
    "ojos": "15mm diámetro",
    "cejas": "4mm grosor",
    ...
  }},
  "looks_enriquecidos": [
    {{
      "look_id": "L1",
      "colores_hex_ropa": {{
        "prenda_superior": "#3B3B3B",
        "cuello": "#C8A2D0"
      }},
      "materiales_especificos": {{
        "prenda_superior": "algodón felpa 280 g/m², superficie mate",
        "cuello": "tejido canalé elástico, nervaduras verticales 2mm"
      }},
      "detalles_textura": {{
        "prenda_superior": "micro-pelusas visibles en superficie, cierre metálico plateado #C0C0C0",
        "cuello": "nervaduras verticales con ligero brillo satinado"
      }}
    }}
  ]
}}

Responde ÚNICAMENTE con el JSON, sin explicaciones adicionales.
"""

PROMPT_ESCENARIO_TEMPLATE = """
Eres un experto en análisis visual técnico para generación de video con IA.

Analiza estos {num_frames} frames del escenario **{nombre}** (ID: {id}) y extrae detalles visuales precisos del ambiente.

**Descripción actual del escenario:**
{descripcion_actual}

**Tu tarea:**
Extraer información técnica visual precisa del ambiente en formato JSON. Usa SOLO lo que ves en los frames.

**1. Paleta de colores (hex codes estructurada):**
   - primario: color dominante de paredes/fondo
   - secundario: color de elementos grandes (cortinas, muebles)
   - acento: color de detalles destacados
   - neutro: tonos grises/blancos/negros

**2. Iluminación técnica:**
   - temperatura_global: Temperatura Kelvin general del ambiente (2000-7000K)
   - luz_natural: Descripción de ventanas, dirección angular, intensidad
   - luz_artificial: Lámparas, dirección, temperatura Kelvin
   - contraste: Ratio entre zona más iluminada y sombra (ej: "3:1", "5:1")

**3. Objetos medidos (dimensiones aproximadas):**
   Para objetos clave visibles (muebles, decoración):
   - Nombre del objeto: dimensiones en formato "LxAxH" en cm o m
   - Incluye detalles (ej: "espejo 180x60cm con marco dorado ornamentos 5cm relieve")

**4. Materiales de superficies:**
   Describe materiales principales:
   - paredes: tipo de acabado, textura
   - suelo: material, patrón, color
   - muebles: materiales, acabados

**RESTRICCIONES:**
- Usa SOLO códigos hex (#RRGGBB en MAYÚSCULAS), NO nombres de colores
- Temperaturas Kelvin entre 2000-7000K
- Dimensiones con unidades (cm, m) en formato claro
- Si algo no es visible en los frames, omite ese campo (NO uses "N/A")
- Sé preciso pero conciso

**FORMATO DE SALIDA (JSON):**
{{
  "paleta_hex": {{
    "primario": "#D8BFD8",
    "secundario": "#8B4789",
    "acento": "#D4AF37",
    "neutro": "#696969"
  }},
  "iluminacion_tecnica": {{
    "temperatura_global": "4500K luz día cálida",
    "luz_natural": "ventana lateral izquierda, ángulo 60° desde horizontal, intensidad alta con sombras suaves difusas",
    "luz_artificial": "none",
    "contraste": "ratio 3:1 entre zona iluminada (ventana) y sombra"
  }},
  "objetos_medidos": {{
    "espejo": "180x60cm marco dorado con ornamentos florales de 5cm relieve",
    "cama": "140x190cm colcha con patrón geométrico acolchado profundidad 3cm",
    "alfombra": "120x180cm textura de pelo corto 10mm grosor"
  }},
  "materiales_superficies": {{
    "paredes": "pintura mate uniforme textura lisa, acabado lavable",
    "suelo": "madera laminado vetas verticales, acabado semi-brillante",
    "cortinas": "tela translúcida tipo voile, textura ligera con caída natural"
  }}
}}

Responde ÚNICAMENTE con el JSON, sin explicaciones adicionales.
"""

# ---------------------------------------------------------------------------
# Rate Limiter (15 RPM para Gemini free tier)
# ---------------------------------------------------------------------------

_RATE_LIMIT_WINDOW_S = 60.0  # 1 minuto
_MAX_REQUESTS_PER_WINDOW = GEMINI_RATE_LIMIT_RPM  # 15
_request_timestamps = deque()
_rate_limit_lock = Lock()


def _wait_for_rate_limit() -> None:
    """
    Bloquea hasta que sea seguro hacer otra request (respeta límite de RPM).
    
    Implementa rate limiting local usando ventana deslizante de timestamps.
    Thread-safe mediante Lock.
    
    Raises:
        No lanza excepciones, solo hace sleep si es necesario.
    """
    # TODO: Implementar en Task 1.6
    pass


# ---------------------------------------------------------------------------
# Selección de Frames
# ---------------------------------------------------------------------------

def _filtrar_frames_por_calidad(
    frame_paths: list[str],
    min_brillo: int = MIN_BRILLO_FRAME,
    max_blur_variance: float = MAX_BLUR_VARIANCE
) -> list[str]:
    """
    Filtra frames de baja calidad (oscuros o borrosos).
    
    Usa PIL para analizar brillo promedio y detectar blur mediante Laplacian variance.
    
    Args:
        frame_paths: Lista de paths absolutos a frames JPG
        min_brillo: Brillo promedio mínimo (0-255). Default: 50
        max_blur_variance: Varianza máxima de Laplacian para blur detection. Default: 100.0
        
    Returns:
        Lista filtrada de frame paths que cumplen criterios de calidad
        
    Raises:
        No lanza excepciones, solo logea warnings y excluye frames problemáticos.
    """
    frames_validos = []
    
    for frame_path in frame_paths:
        try:
            # Verificar que el archivo existe
            if not Path(frame_path).exists():
                logger.warning(f"Frame no encontrado: {frame_path}")
                continue
            
            # Cargar imagen con PIL
            img = Image.open(frame_path)
            
            # Convertir a escala de grises para análisis
            img_gray = img.convert('L')
            
            # Calcular brillo promedio
            import numpy as np
            pixels = np.array(img_gray)
            brillo_promedio = pixels.mean()
            
            # Filtrar por brillo mínimo
            if brillo_promedio < min_brillo:
                logger.debug(f"Frame descartado por brillo bajo ({brillo_promedio:.1f} < {min_brillo}): {frame_path}")
                continue
            
            # Detectar blur con Laplacian variance
            from scipy import ndimage
            laplacian = ndimage.laplace(pixels)
            variance = laplacian.var()
            
            # Filtrar por blur (varianza baja = borroso)
            if variance < max_blur_variance:
                logger.debug(f"Frame descartado por blur ({variance:.1f} < {max_blur_variance}): {frame_path}")
                continue
            
            # Frame pasa todos los filtros
            frames_validos.append(frame_path)
            
        except Exception as e:
            logger.warning(f"Error procesando frame {frame_path}: {e}")
            continue
    
    logger.info(f"Filtrado de frames: {len(frames_validos)}/{len(frame_paths)} válidos")
    return frames_validos


def _seleccionar_frames_personaje(
    personaje: dict,
    planos: list[dict],
    frames_disponibles: dict[int, list[str]],
    max_frames: int = MAX_FRAMES_POR_PERSONAJE
) -> list[str]:
    """
    Selecciona frames clave para un personaje.
    
    Criterios:
    - Priorizar planos cerrados (primer plano, plano medio)
    - Distribuir uniformemente a lo largo del video
    - Excluir frames oscuros/borrosos (usa _filtrar_frames_por_calidad)
    - Máximo {max_frames} frames por personaje
    
    Args:
        personaje: Dict con id, nombre, looks (con planos_en_que_aparece)
        planos: Lista de planos de ficha_maestra
        frames_disponibles: Dict {plano_id: [path_frame1, path_frame2, ...]}
        max_frames: Límite de frames a retornar. Default: 12
        
    Returns:
        Lista de paths absolutos a frames JPG (max {max_frames})
        
    Raises:
        ValueError: Si personaje no tiene looks o planos válidos
    """
    # Validar que personaje tiene looks
    if "looks" not in personaje or not personaje["looks"]:
        raise ValueError(f"Personaje {personaje.get('id', 'unknown')} no tiene looks")
    
    # Recolectar todos los planos donde aparece el personaje
    planos_personaje = []
    for look in personaje["looks"]:
        if "planos_en_que_aparece" in look:
            planos_personaje.extend(look["planos_en_que_aparece"])
    
    if not planos_personaje:
        raise ValueError(f"Personaje {personaje['id']} no aparece en ningún plano")
    
    # Eliminar duplicados y ordenar
    planos_personaje = sorted(set(planos_personaje))
    
    # Mapear planos a sus datos y frames disponibles
    planos_con_frames = []
    for plano_id in planos_personaje:
        # Buscar datos del plano
        plano_data = next((p for p in planos if p.get("id") == plano_id), None)
        if not plano_data:
            continue
        
        # Obtener frames disponibles para este plano
        frames = frames_disponibles.get(plano_id, [])
        if not frames:
            continue
        
        # Prioridad según tipo de encuadre (planos cerrados primero)
        encuadre = plano_data.get("encuadre", "").lower()
        prioridad = 0
        if "primer plano" in encuadre or "close" in encuadre or "detalle" in encuadre:
            prioridad = 3  # Máxima prioridad
        elif "plano medio" in encuadre or "medium" in encuadre:
            prioridad = 2
        elif "plano americano" in encuadre:
            prioridad = 1
        # Planos generales y enteros tienen prioridad 0 (default)
        
        planos_con_frames.append({
            "plano_id": plano_id,
            "encuadre": encuadre,
            "prioridad": prioridad,
            "frames": frames,
            "inicio": plano_data.get("inicio", "00:00.0")
        })
    
    if not planos_con_frames:
        logger.warning(f"No hay frames disponibles para personaje {personaje['id']}")
        return []
    
    # Ordenar por prioridad (desc) y luego por tiempo (asc)
    planos_con_frames.sort(key=lambda x: (-x["prioridad"], x["inicio"]))
    
    # Seleccionar frames distribuyendo uniformemente
    frames_seleccionados = []
    frames_por_plano = max(1, max_frames // len(planos_con_frames))
    
    for plano_info in planos_con_frames:
        # Tomar frames uniformemente espaciados de este plano
        frames_plano = plano_info["frames"]
        if len(frames_plano) <= frames_por_plano:
            frames_seleccionados.extend(frames_plano)
        else:
            # Distribuir uniformemente
            step = len(frames_plano) / frames_por_plano
            indices = [int(i * step) for i in range(frames_por_plano)]
            frames_seleccionados.extend([frames_plano[i] for i in indices])
        
        # Si ya tenemos suficientes frames, parar
        if len(frames_seleccionados) >= max_frames:
            break
    
    # Limitar al máximo permitido
    frames_seleccionados = frames_seleccionados[:max_frames]
    
    # Filtrar por calidad
    frames_filtrados = _filtrar_frames_por_calidad(frames_seleccionados)
    
    # Si después del filtro tenemos muy pocos, re-agregar algunos descartados
    if len(frames_filtrados) < max_frames // 2 and len(frames_seleccionados) > len(frames_filtrados):
        logger.warning(
            f"Solo {len(frames_filtrados)} frames válidos tras filtrado para {personaje['id']}, "
            f"usando frames adicionales sin filtro"
        )
        # Agregar frames no filtrados hasta llegar a la mitad del máximo
        for frame in frames_seleccionados:
            if frame not in frames_filtrados:
                frames_filtrados.append(frame)
                if len(frames_filtrados) >= max_frames // 2:
                    break
    
    logger.info(
        f"Seleccionados {len(frames_filtrados)} frames para personaje {personaje['id']} "
        f"de {len(planos_personaje)} planos"
    )
    
    return frames_filtrados


def _seleccionar_frames_escenario(
    escenario: dict,
    planos: list[dict],
    frames_disponibles: dict[int, list[str]],
    max_frames: int = MAX_FRAMES_POR_ESCENARIO
) -> list[str]:
    """
    Selecciona frames clave para un escenario.
    
    Criterios:
    - Priorizar planos generales (encuadre=="plano general")
    - Distribuir uniformemente a lo largo del video
    - Excluir frames con personajes oclusando elementos clave
    - Máximo {max_frames} frames por escenario
    
    Args:
        escenario: Dict con id, nombre, planos_en_que_aparece
        planos: Lista de planos de ficha_maestra
        frames_disponibles: Dict {plano_id: [path_frame1, ...]}
        max_frames: Límite de frames. Default: 10
        
    Returns:
        Lista de paths absolutos a frames JPG (max {max_frames})
        
    Raises:
        ValueError: Si escenario no tiene planos válidos
    """
    # Validar que escenario tiene planos
    if "planos_en_que_aparece" not in escenario or not escenario["planos_en_que_aparece"]:
        raise ValueError(f"Escenario {escenario.get('id', 'unknown')} no aparece en ningún plano")
    
    planos_escenario = escenario["planos_en_que_aparece"]
    
    # Mapear planos a sus datos y frames disponibles
    planos_con_frames = []
    for plano_id in planos_escenario:
        # Buscar datos del plano
        plano_data = next((p for p in planos if p.get("id") == plano_id), None)
        if not plano_data:
            continue
        
        # Obtener frames disponibles para este plano
        frames = frames_disponibles.get(plano_id, [])
        if not frames:
            continue
        
        # Prioridad según tipo de encuadre (planos generales primero para escenarios)
        encuadre = plano_data.get("encuadre", "").lower()
        prioridad = 0
        if "plano general" in encuadre or "wide" in encuadre or "establishing" in encuadre:
            prioridad = 3  # Máxima prioridad para escenarios
        elif "plano entero" in encuadre or "full" in encuadre:
            prioridad = 2
        elif "plano americano" in encuadre:
            prioridad = 1
        # Planos cerrados tienen prioridad 0 (no ideales para escenarios)
        
        planos_con_frames.append({
            "plano_id": plano_id,
            "encuadre": encuadre,
            "prioridad": prioridad,
            "frames": frames,
            "inicio": plano_data.get("inicio", "00:00.0")
        })
    
    if not planos_con_frames:
        logger.warning(f"No hay frames disponibles para escenario {escenario['id']}")
        return []
    
    # Ordenar por prioridad (desc) y luego por tiempo (asc)
    planos_con_frames.sort(key=lambda x: (-x["prioridad"], x["inicio"]))
    
    # Seleccionar frames distribuyendo uniformemente
    frames_seleccionados = []
    frames_por_plano = max(1, max_frames // len(planos_con_frames))
    
    for plano_info in planos_con_frames:
        # Tomar frames uniformemente espaciados de este plano
        frames_plano = plano_info["frames"]
        if len(frames_plano) <= frames_por_plano:
            frames_seleccionados.extend(frames_plano)
        else:
            # Distribuir uniformemente
            step = len(frames_plano) / frames_por_plano
            indices = [int(i * step) for i in range(frames_por_plano)]
            frames_seleccionados.extend([frames_plano[i] for i in indices])
        
        # Si ya tenemos suficientes frames, parar
        if len(frames_seleccionados) >= max_frames:
            break
    
    # Limitar al máximo permitido
    frames_seleccionados = frames_seleccionados[:max_frames]
    
    # Filtrar por calidad
    frames_filtrados = _filtrar_frames_por_calidad(frames_seleccionados)
    
    # Si después del filtro tenemos muy pocos, re-agregar algunos
    if len(frames_filtrados) < max_frames // 2 and len(frames_seleccionados) > len(frames_filtrados):
        logger.warning(
            f"Solo {len(frames_filtrados)} frames válidos tras filtrado para {escenario['id']}, "
            f"usando frames adicionales sin filtro"
        )
        for frame in frames_seleccionados:
            if frame not in frames_filtrados:
                frames_filtrados.append(frame)
                if len(frames_filtrados) >= max_frames // 2:
                    break
    
    logger.info(
        f"Seleccionados {len(frames_filtrados)} frames para escenario {escenario['id']} "
        f"de {len(planos_escenario)} planos"
    )
    
    return frames_filtrados


# ---------------------------------------------------------------------------
# Construcción de Prompts
# ---------------------------------------------------------------------------

def _construir_prompt_personaje(
    personaje: dict,
    num_frames: int
) -> str:
    """
    Construye prompt específico para análisis de personaje con Gemini Vision.
    
    Usa PROMPT_PERSONAJE_TEMPLATE con variables del personaje.
    
    Args:
        personaje: Dict con id, nombre, descripción actual
        num_frames: Número de frames adjuntos a la request
        
    Returns:
        String con prompt completo para Gemini Vision
        
    Raises:
        KeyError: Si personaje no tiene campos requeridos (id, nombre)
    """
    # Validar campos requeridos
    if "id" not in personaje:
        raise KeyError("Personaje no tiene campo 'id'")
    if "nombre" not in personaje:
        raise KeyError("Personaje no tiene campo 'nombre'")
    
    # Construir descripción actual del personaje para contexto
    descripcion_partes = []
    
    # Campos principales de descripción
    campos_desc = [
        "especie_o_tipo",
        "tipo_de_cuerpo",
        "altura_y_complexion",
        "cabeza",
        "piel_o_superficie",
        "ojos_y_cejas",
        "expresion_base",
        "manos_y_extremidades",
        "postura_y_gestos",
        "rasgo_memorable",
        "personalidad"
    ]
    
    for campo in campos_desc:
        if campo in personaje and personaje[campo]:
            # Formatear el nombre del campo para el prompt
            campo_legible = campo.replace("_", " ").title()
            descripcion_partes.append(f"- {campo_legible}: {personaje[campo]}")
    
    # Agregar looks si existen
    if "looks" in personaje and personaje["looks"]:
        descripcion_partes.append(f"
- Looks ({len(personaje['looks'])} atuendos):")
        for look in personaje["looks"]:
            look_desc = []
            if "nombre" in look and look["nombre"]:
                look_desc.append(f"nombre: {look['nombre']}")
            if "prenda_superior" in look and look["prenda_superior"]:
                look_desc.append(f"prenda superior: {look['prenda_superior']}")
            if "prenda_inferior" in look and look["prenda_inferior"]:
                look_desc.append(f"prenda inferior: {look['prenda_inferior']}")
            if "colores_y_materiales" in look and look["colores_y_materiales"]:
                look_desc.append(f"colores y materiales: {look['colores_y_materiales']}")
            
            if look_desc:
                descripcion_partes.append(f"  • {look.get('id', 'L?')}: {', '.join(look_desc)}")
    
    descripcion_actual = "
".join(descripcion_partes) if descripcion_partes else "Sin descripción detallada disponible."
    
    # Formatear el template con las variables
    prompt = PROMPT_PERSONAJE_TEMPLATE.format(
        num_frames=num_frames,
        nombre=personaje["nombre"],
        id=personaje["id"],
        descripcion_actual=descripcion_actual
    )
    
    return prompt


def _construir_prompt_escenario(
    escenario: dict,
    num_frames: int
) -> str:
    """
    Construye prompt específico para análisis de escenario con Gemini Vision.
    
    Usa PROMPT_ESCENARIO_TEMPLATE con variables del escenario.
    
    Args:
        escenario: Dict con id, nombre, descripción actual
        num_frames: Número de frames adjuntos a la request
        
    Returns:
        String con prompt completo para Gemini Vision
        
    Raises:
        KeyError: Si escenario no tiene campos requeridos (id, nombre)
    """
    # Validar campos requeridos
    if "id" not in escenario:
        raise KeyError("Escenario no tiene campo 'id'")
    if "nombre" not in escenario:
        raise KeyError("Escenario no tiene campo 'nombre'")
    
    # Construir descripción actual del escenario para contexto
    descripcion_partes = []
    
    # Campos principales de descripción
    campos_desc = [
        "tipo",
        "ubicacion",
        "arquitectura_y_decorado",
        "elementos_de_fondo",
        "utileria_clave",
        "paleta",
        "momento_del_dia",
        "iluminacion",
        "atmosfera",
        "capas_profundidad",
        "temperatura_emocional"
    ]
    
    for campo in campos_desc:
        if campo in escenario and escenario[campo]:
            # Formatear el nombre del campo para el prompt
            campo_legible = campo.replace("_", " ").title()
            descripcion_partes.append(f"- {campo_legible}: {escenario[campo]}")
    
    # Agregar objeto clave si existe
    if "objeto_clave_visible" in escenario and escenario["objeto_clave_visible"]:
        descripcion_partes.append(f"- Objeto Clave Visible: {escenario['objeto_clave_visible']}")
    
    descripcion_actual = "
".join(descripcion_partes) if descripcion_partes else "Sin descripción detallada disponible."
    
    # Formatear el template con las variables
    prompt = PROMPT_ESCENARIO_TEMPLATE.format(
        num_frames=num_frames,
        nombre=escenario["nombre"],
        id=escenario["id"],
        descripcion_actual=descripcion_actual
    )
    
    return prompt


# ---------------------------------------------------------------------------
# Llamadas a LLM (Gemini Vision)
# ---------------------------------------------------------------------------

def _llamar_gemini_vision(
    prompt: str,
    frame_paths: list[str],
    json_schema: dict | None = None,
    chat_fn: Callable | None = None,
    timeout_s: int = ENRIQUECIMIENTO_TIMEOUT_S
) -> dict:
    """
    Llama a Gemini Vision API vía orchestrator para analizar frames.
    
    - Si chat_fn es None: usa llm.orchestrator.call("enriquecimiento_visual", ...)
    - Si chat_fn provisto: usa para testing con mocks
    - Reintentos automáticos gestionados por orchestrator
    - Rate limiting local para respetar 15 RPM (llama _wait_for_rate_limit)
    
    Args:
        prompt: Texto del prompt
        frame_paths: Lista de paths a frames JPG (max 60)
        json_schema: Pydantic schema para validación (opcional)
        chat_fn: Override para testing con mocks
        timeout_s: Timeout por llamada. Default: 30s
        
    Returns:
        Dict con datos parseados del JSON de respuesta
        
    Raises:
        RateLimitError: Si excede 15 RPM local
        TimeoutError: Si excede timeout_s
        InvalidOutputError: Si JSON inválido o no parseable
        AllProvidersFailedError: Si falla tras reintentos de orchestrator
        ValueError: Si frame_paths vacío o >60
    """
    # TODO: Implementar en Task 2.4 (depende de Task 2.1, 2.2, 2.3)
    pass


# ---------------------------------------------------------------------------
# Parsing y Validación
# ---------------------------------------------------------------------------

def _parsear_respuesta_enriquecimiento(
    respuesta_json: dict,
    tipo: Literal["personaje", "escenario"]
) -> dict:
    """
    Parsea y limpia respuesta JSON de Gemini Vision.
    
    - Valida estructura de campos esperados
    - Limpia valores inválidos ("N/A", "desconocido", "no visible" → None)
    - Normaliza formatos (hex codes uppercase, Kelvin a int)
    
    Args:
        respuesta_json: Dict parseado de respuesta LLM
        tipo: "personaje" o "escenario"
        
    Returns:
        Dict limpio y normalizado
        
    Raises:
        KeyError: Si faltan campos requeridos en respuesta
        ValueError: Si tipo no es "personaje" o "escenario"
