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
import os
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
from src.constants import (
    get_preprocessed_dir,
    MAX_FRAMES_GEMINI,
    MAX_FRAMES_POR_PERSONAJE,
    MAX_FRAMES_POR_ESCENARIO,
    MIN_BRILLO_FRAME,
    MAX_BLUR_VARIANCE,
    GEMINI_RATE_LIMIT_RPM,
    ENRIQUECIMIENTO_TIMEOUT_S,
)
from src.llm.types import InvalidOutputError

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
    global _request_timestamps
    
    with _rate_limit_lock:
        now = time.time()
        
        # Remover timestamps fuera de la ventana actual (?ltimos 60s)
        while _request_timestamps and now - _request_timestamps[0] >= _RATE_LIMIT_WINDOW_S:
            _request_timestamps.popleft()
        
        # Si ya llegamos al l?mite, calcular cu?nto esperar
        if len(_request_timestamps) >= _MAX_REQUESTS_PER_WINDOW:
            # El timestamp m?s antiguo define cu?ndo se liberar? un slot
            oldest_timestamp = _request_timestamps[0]
            wait_until = oldest_timestamp + _RATE_LIMIT_WINDOW_S
            wait_time = wait_until - now
            
            if wait_time > 0:
                logger.debug(f"Rate limit alcanzado ({_MAX_REQUESTS_PER_WINDOW} RPM), esperando {wait_time:.1f}s")
                time.sleep(wait_time)
                
                # Recalcular after sleep
                now = time.time()
                while _request_timestamps and now - _request_timestamps[0] >= _RATE_LIMIT_WINDOW_S:
                    _request_timestamps.popleft()
        
        # Registrar esta request
        _request_timestamps.append(now)
        logger.debug(f"Request autorizada ({len(_request_timestamps)}/{_MAX_REQUESTS_PER_WINDOW} en ventana)")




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
    # Fallback: si frames_disponibles tiene key "all", distribuir uniformemente
    if "all" in frames_disponibles:
        all_frames = frames_disponibles["all"]
        if len(all_frames) <= max_frames:
            return _filtrar_frames_por_calidad(all_frames)
        # Distribuir uniformemente
        step = len(all_frames) / max_frames
        indices = [int(i * step) for i in range(max_frames)]
        frames_seleccionados = [all_frames[i] for i in indices]
        return _filtrar_frames_por_calidad(frames_seleccionados)
    
    # Lógica original con planos específicos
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
    # Fallback: si frames_disponibles tiene key "all", distribuir uniformemente
    if "all" in frames_disponibles:
        all_frames = frames_disponibles["all"]
        if len(all_frames) <= max_frames:
            return _filtrar_frames_por_calidad(all_frames)
        # Distribuir uniformemente
        step = len(all_frames) / max_frames
        indices = [int(i * step) for i in range(max_frames)]
        frames_seleccionados = [all_frames[i] for i in indices]
        return _filtrar_frames_por_calidad(frames_seleccionados)
    
    # Lógica original con planos específicos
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
        descripcion_partes.append(f"\n- Looks ({len(personaje['looks'])} atuendos):")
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
    
    descripcion_actual = "\n".join(descripcion_partes) if descripcion_partes else "Sin descripción detallada disponible."
    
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
    
    descripcion_actual = "\n".join(descripcion_partes) if descripcion_partes else "Sin descripción detallada disponible."
    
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
    # Validaciones
    if not frame_paths:
        raise ValueError("frame_paths no puede estar vac?o")
    if len(frame_paths) > MAX_FRAMES_GEMINI:
        raise ValueError(f"frame_paths excede MAX_FRAMES_GEMINI ({MAX_FRAMES_GEMINI})")
    
    # Mock para testing
    if chat_fn is not None:
        logger.debug("Usando chat_fn mock para testing")
        return chat_fn(prompt, frame_paths)
    
    # Usar orchestrator
    from src.llm.orchestrator import call as llm_call
    from src.llm.types import LLMRequest
    
    logger.info(f"Llamando Gemini Vision con {len(frame_paths)} frames")
    
    try:
        request = LLMRequest(
            system="Eres un experto en an?lisis visual t?cnico para generaci?n de video.",
            prompt=prompt,
            step_name="enriquecimiento_visual",
            json_schema=json_schema,
            temperature=0.2,  # Baja para precisi?n t?cnica
            max_output_tokens=2048,
            image_paths=frame_paths,
            image_detail="auto"
        )
        
        response = llm_call("enriquecimiento_visual", request)
        
        if response.parsed_json is None:
            raise InvalidOutputError("Gemini no devolvi? JSON v?lido", errors=["parsed_json is None"])
        
        logger.info(f"Respuesta recibida: {response.tokens_out} tokens, {response.latency_ms}ms")
        return response.parsed_json
        
    except Exception as e:
        logger.error(f"Error en llamada Gemini Vision: {e}", exc_info=True)
        raise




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
    """
    if tipo not in ("personaje", "escenario"):
        raise ValueError(f"tipo debe ser 'personaje' o 'escenario', recibido: {tipo}")
    datos = deepcopy(respuesta_json)
    valores_invalidos = {"n/a", "N/A", "none", "None", "NONE", "desconocido", "Desconocido", "DESCONOCIDO", "no visible", "No visible", "NO VISIBLE", "no disponible", "No disponible", "NO DISPONIBLE", "", "null", "NULL"}
    def limpiar_valor(v):
        if v is None: return None
        if isinstance(v, str):
            v = v.strip()
            if v in valores_invalidos or not v: return None
            return v
        return v
    def limpiar_dict(d):
        r = {}
        for k, v in d.items():
            if isinstance(v, dict): r[k] = limpiar_dict(v)
            elif isinstance(v, list): r[k] = [limpiar_dict(i) if isinstance(i, dict) else limpiar_valor(i) for i in v]
            else: r[k] = limpiar_valor(v)
        return r
    datos = limpiar_dict(datos)
    def norm_hex(v):
        if v and isinstance(v, str) and v.startswith("#"): return v.upper()
        return v
    def norm_hex_r(d):
        r = {}
        for k, v in d.items():
            if isinstance(v, dict): r[k] = norm_hex_r(v)
            elif isinstance(v, list): r[k] = [norm_hex_r(i) if isinstance(i, dict) else norm_hex(i) for i in v]
            elif "color" in k.lower() or "hex" in k.lower() or "paleta" in k.lower(): r[k] = norm_hex(v)
            else: r[k] = v
        return r
    datos = norm_hex_r(datos)
    import re
    def ext_k(t):
        if not t: return None
        if isinstance(t, int): return t
        m = re.search(r"(\d{4})K", t)
        return int(m.group(1)) if m else None
    for ci in ["iluminacion_tecnica", "iluminacion_personaje"]:
        if ci in datos and isinstance(datos[ci], dict):
            for sc, v in datos[ci].items():
                if isinstance(v, str) and "K" in v:
                    k = ext_k(v)
                    if k: datos[ci][f"{sc}_kelvin"] = k
    if tipo == "personaje":
        for c in ["colores_hex", "texturas_detalladas"]:
            if c not in datos: raise KeyError(f"Campo requerido '{c}' faltante")
    elif tipo == "escenario":
        for c in ["paleta_hex", "iluminacion_tecnica"]:
            if c not in datos: raise KeyError(f"Campo requerido '{c}' faltante")
    logger.debug(f"Respuesta parseada ({tipo}): {len(datos)} campos")
    return datos




def _validar_datos_enriquecidos(
    datos: dict,
    tipo: Literal["personaje", "escenario"]
) -> tuple[bool, list[str]]:
    """
    Valida datos enriquecidos según criterios de aceptación.
    
    Validaciones:
    - Códigos hex válidos (regex ^#[0-9A-F]{6}$)
    - Temperaturas Kelvin en rango 2000-7000K
    - Dimensiones con unidades (cm, mm, m)
    - No valores "N/A", "desconocido", "no visible"
    
    Args:
        datos: Dict con datos enriquecidos parseados
        tipo: "personaje" o "escenario"
        
    Returns:
        Tupla (es_valido, lista_de_errores)
        - es_valido: True si todos los checks pasan
        - lista_de_errores: Lista de strings con mensajes de error (vacía si válido)
    """
    if tipo not in ("personaje", "escenario"):
        raise ValueError(f"tipo debe ser 'personaje' o 'escenario', recibido: {tipo}")
    errores = []
    import re
    HEX_PATTERN = re.compile(r"^#[0-9A-F]{6}$")
    DIM_PATTERN = re.compile(r"\d+(\.\d+)?\s*(mm|cm|m)\b")
    valores_invalidos = {"n/a", "N/A", "none", "None", "NONE", "desconocido", "Desconocido", "DESCONOCIDO", "no visible", "No visible", "NO VISIBLE"}
    def val_hex(v, p):
        if v is None: return
        if not isinstance(v, str):
            errores.append(f"{p}: esperado string hex, recibido {type(v).__name__}")
            return
        if not HEX_PATTERN.match(v):
            errores.append(f"{p}: c?digo hex inv?lido '{v}' (debe ser #RRGGBB en MAY?SCULAS)")
    def val_kelvin(v, p):
        if v is None: return
        if not isinstance(v, int):
            errores.append(f"{p}: temperatura Kelvin debe ser int, recibido {type(v).__name__}")
            return
        if not (2000 <= v <= 7000):
            errores.append(f"{p}: temperatura Kelvin {v}K fuera de rango (2000-7000K)")
    def val_dim(t, p):
        if t is None or not isinstance(t, str): return
        if not DIM_PATTERN.search(t):
            errores.append(f"{p}: dimensi?n sin unidades (mm, cm, m) en '{t}'")
    def buscar_inv(d, pb=""):
        for k, v in d.items():
            pa = f"{pb}.{k}" if pb else k
            if isinstance(v, dict):
                buscar_inv(v, pa)
            elif isinstance(v, list):
                for i, item in enumerate(v):
                    if isinstance(item, dict):
                        buscar_inv(item, f"{pa}[{i}]")
                    elif isinstance(item, str) and item in valores_invalidos:
                        errores.append(f"{pa}[{i}]: valor inv?lido '{item}' no limpiado")
            elif isinstance(v, str):
                if v in valores_invalidos:
                    errores.append(f"{pa}: valor inv?lido '{v}' no limpiado")
    buscar_inv(datos)
    if tipo == "personaje":
        if "colores_hex" in datos and isinstance(datos["colores_hex"], dict):
            for c, v in datos["colores_hex"].items():
                val_hex(v, f"colores_hex.{c}")
        if "looks_enriquecidos" in datos and isinstance(datos["looks_enriquecidos"], list):
            for i, look in enumerate(datos["looks_enriquecidos"]):
                if "colores_hex_ropa" in look and isinstance(look["colores_hex_ropa"], dict):
                    for prenda, color in look["colores_hex_ropa"].items():
                        val_hex(color, f"looks_enriquecidos[{i}].colores_hex_ropa.{prenda}")
        if "iluminacion_personaje" in datos and isinstance(datos["iluminacion_personaje"], dict):
            for fuente, desc in datos["iluminacion_personaje"].items():
                ck = f"{fuente}_kelvin"
                if ck in datos["iluminacion_personaje"]:
                    val_kelvin(datos["iluminacion_personaje"][ck], f"iluminacion_personaje.{ck}")
        if "medidas_aproximadas" in datos and isinstance(datos["medidas_aproximadas"], dict):
            for parte, medida in datos["medidas_aproximadas"].items():
                val_dim(medida, f"medidas_aproximadas.{parte}")
    elif tipo == "escenario":
        if "paleta_hex" in datos and isinstance(datos["paleta_hex"], dict):
            for c, v in datos["paleta_hex"].items():
                val_hex(v, f"paleta_hex.{c}")
        if "iluminacion_tecnica" in datos and isinstance(datos["iluminacion_tecnica"], dict):
            for fuente, desc in datos["iluminacion_tecnica"].items():
                ck = f"{fuente}_kelvin"
                if ck in datos["iluminacion_tecnica"]:
                    val_kelvin(datos["iluminacion_tecnica"][ck], f"iluminacion_tecnica.{ck}")
        if "objetos_medidos" in datos and isinstance(datos["objetos_medidos"], dict):
            for obj, desc in datos["objetos_medidos"].items():
                val_dim(desc, f"objetos_medidos.{obj}")
    es_valido = len(errores) == 0
    if not es_valido:
        logger.warning(f"Validaci?n fallida para {tipo}: {len(errores)} errores encontrados")
        for error in errores:
            logger.debug(f"  - {error}")
    else:
        logger.debug(f"Validaci?n exitosa para {tipo}")
    return (es_valido, errores)




# ---------------------------------------------------------------------------
# Merge de Datos
# ---------------------------------------------------------------------------

def _merge_datos_personaje(
    personaje_original: dict,
    datos_enriquecidos: dict
) -> dict:
    """
    Mergea datos enriquecidos en estructura de personaje.
    
    - Preserva campos originales (id, nombre, rol, arquetipo)
    - Agrega/actualiza campos enriquecidos
    - No sobrescribe si dato enriquecido es None o vacío
    - Mantiene estructura de looks[] intacta
    - Usa deep copy para evitar mutaciones
    
    Args:
        personaje_original: Dict de ficha_maestra.personajes[i]
        datos_enriquecidos: Dict parseado y validado de Gemini
        
    Returns:
        Dict mergeado (copia, no muta original)
        
    Raises:
        No lanza excepciones, solo logea warnings si hay conflictos
    """
    personaje_merged = deepcopy(personaje_original)
    
    # Campos core que nunca se sobrescriben
    campos_protegidos = {"id", "nombre", "rol", "arquetipo", "looks"}
    
    # Mergear campos top-level (excepto protegidos y looks_enriquecidos)
    for campo, valor in datos_enriquecidos.items():
        if campo == "looks_enriquecidos":
            continue  # Se procesa por separado
        
        if campo in campos_protegidos:
            logger.debug(f"Campo protegido '{campo}' no se sobrescribe en personaje {personaje_original.get('id')}")
            continue
        
        # Solo agregar si el valor enriquecido no es None ni vac?o
        if valor is not None and valor != "" and valor != {}:
            personaje_merged[campo] = valor
            logger.debug(f"Agregado campo '{campo}' a personaje {personaje_original.get('id')}")
    
    # Mergear looks_enriquecidos con looks[] originales
    if "looks_enriquecidos" in datos_enriquecidos and isinstance(datos_enriquecidos["looks_enriquecidos"], list):
        if "looks" not in personaje_merged:
            personaje_merged["looks"] = []
        
        # Crear mapa look_id -> datos enriquecidos
        looks_enr_map = {
            look_enr.get("look_id"): look_enr
            for look_enr in datos_enriquecidos["looks_enriquecidos"]
            if "look_id" in look_enr
        }
        
        # Mergear datos enriquecidos en cada look original
        for look_original in personaje_merged["looks"]:
            look_id = look_original.get("id")
            if look_id and look_id in looks_enr_map:
                look_enr = looks_enr_map[look_id]
                
                # Agregar campos enriquecidos (sin sobrescribir campos existentes)
                for campo_enr, valor_enr in look_enr.items():
                    if campo_enr == "look_id":
                        continue  # Skip el campo de mapeo
                    
                    if campo_enr not in look_original and valor_enr is not None and valor_enr != "":
                        look_original[campo_enr] = valor_enr
                        logger.debug(f"Agregado '{campo_enr}' a look {look_id} de personaje {personaje_original.get('id')}")
    
    logger.info(f"Personaje {personaje_original.get('id')} enriquecido: +{len([k for k in datos_enriquecidos if k not in campos_protegidos])} campos")
    return personaje_merged




def _merge_datos_escenario(
    escenario_original: dict,
    datos_enriquecidos: dict
) -> dict:
    """
    Mergea datos enriquecidos en estructura de escenario.
    
    Similar a _merge_datos_personaje pero con estructura específica de escenarios.
    
    - Preserva campos originales (id, nombre, tipo, ubicacion)
    - Agrega/actualiza campos enriquecidos (paleta_hex, iluminacion_tecnica, etc.)
    - No sobrescribe si dato enriquecido es None o vacío
    - Usa deep copy para evitar mutaciones
    
    Args:
        escenario_original: Dict de ficha_maestra.escenarios[i]
        datos_enriquecidos: Dict parseado y validado de Gemini
        
    Returns:
        Dict mergeado (copia, no muta original)
        
    Raises:
        No lanza excepciones, solo logea warnings si hay conflictos
    """
    escenario_merged = deepcopy(escenario_original)
    
    # Campos core que nunca se sobrescriben
    campos_protegidos = {"id", "nombre", "tipo", "ubicacion", "planos_donde_aparece"}
    
    # Mergear todos los campos enriquecidos (excepto protegidos)
    for campo, valor in datos_enriquecidos.items():
        if campo in campos_protegidos:
            logger.debug(f"Campo protegido '{campo}' no se sobrescribe en escenario {escenario_original.get('id')}")
            continue
        
        # Solo agregar si el valor enriquecido no es None ni vac?o
        if valor is not None and valor != "" and valor != {}:
            escenario_merged[campo] = valor
            logger.debug(f"Agregado campo '{campo}' a escenario {escenario_original.get('id')}")
    
    logger.info(f"Escenario {escenario_original.get('id')} enriquecido: +{len([k for k in datos_enriquecidos if k not in campos_protegidos])} campos")
    return escenario_merged




# ---------------------------------------------------------------------------
# API Pública
# ---------------------------------------------------------------------------

def enriquecer_ficha_con_frames(
    ficha_maestra: dict,
    video_id: str,
    frames_dir: str | None = None,
    progress_callback: Callable[[ProgressCallback], None] | None = None,
    chat_fn: Callable | None = None,
) -> tuple[dict, EnriquecimientoStats]:
    """
    Enriquece ficha_maestra analizando frames del video con Gemini Vision.
    
    Agrega colores hex, texturas, iluminación y dimensiones precisas a personajes y escenarios.
    
    Args:
        ficha_maestra: Ficha completa con personajes, escenarios y planos
        video_id: ID del video (nombre del directorio en preprocessed/)
        frames_dir: Directorio base de frames (default: get_preprocessed_dir())
        progress_callback: Callback opcional para reportar progreso
        chat_fn: Mock para testing (default: None = usa orchestrator real)
        
    Returns:
        Tupla (ficha_enriquecida, stats_dict)
        
    Raises:
        FileNotFoundError: Si no existen frames para el video_id
        ValueError: Si ficha_maestra es inválida
    """
    # Preconditions
    from pathlib import Path
    if frames_dir is None:
        frames_dir = get_preprocessed_dir()
    fp = Path(frames_dir) / video_id
    if not fp.exists():
        raise FileNotFoundError(f"Frames no encontrados: {fp}")
    if not ficha_maestra or not isinstance(ficha_maestra, dict):
        raise ValueError("ficha_maestra inválida")
    pers = ficha_maestra.get("personajes", [])
    escs = ficha_maestra.get("escenarios", [])
    plns = ficha_maestra.get("planos", [])
    if not pers and not escs:
        logger.warning("No hay personajes ni escenarios")
        return (ficha_maestra, {"personajes_enriquecidos": 0, "escenarios_enriquecidos": 0, "campos_agregados": 0, "tiempo_total_s": 0.0, "llamadas_llm": 0, "frames_analizados": 0})
    # Prepare frames
    # Buscar en frames_gemini/ primero (todos los frames en un directorio), 
    # luego en subdirectorios por plano (estructura antigua)
    frames_gemini_dir = fp / "frames_gemini"
    fd = {}
    
    if frames_gemini_dir.exists():
        # Estructura nueva: todos los frames en frames_gemini/
        all_frames = sorted(list(frames_gemini_dir.glob("*.jpg")))
        if all_frames:
            # Asignar todos los frames a un pseudo-plano "all"
            # Las funciones _seleccionar_frames_* filtrarán según necesidad
            fd["all"] = [str(f) for f in all_frames]
            logger.info(f"Frames gemini: {len(all_frames)} frames en {frames_gemini_dir}")
    else:
        # Estructura antigua: subdirectorios por plano
        for pl in plns:
            pid = pl.get("id")
            if not pid:
                continue
            pfs = list((fp / str(pid)).glob("*.jpg")) if (fp / str(pid)).exists() else []
            if pfs:
                fd[pid] = [str(f) for f in sorted(pfs)]
    
    if not fd:
        raise FileNotFoundError(f"No JPGs en {fp} ni en {frames_gemini_dir}")
    logger.info(f"Frames: {sum(len(fs) for fs in fd.values())} en {len(fd)} planos")
    # Stats
    st = {"personajes_enriquecidos": 0, "escenarios_enriquecidos": 0, "campos_agregados": 0, "tiempo_total_s": 0.0, "llamadas_llm": 0, "frames_analizados": 0}
    t0 = time.time()
    te = len(pers) + len(escs)
    ep = 0
    def rp(d):
        nonlocal ep
        pr = ep / te if te > 0 else 0.0
        if progress_callback:
            progress_callback({"progreso": pr, "detalle": d, "entidades_procesadas": ep, "total_entidades": te})
    fe = deepcopy(ficha_maestra)
    
    # 🔍 TEST MODE: Procesar P1 y P2 para diagnóstico completo
    test_mode = os.getenv("ENRIQUECIMIENTO_TEST_MODE", "0").strip().lower() in ("1", "true", "yes")
    if test_mode:
        logger.warning("🧪 MODO TEST ACTIVADO (ENRIQUECIMIENTO_TEST_MODE=1): Solo procesando P1 y P2")
        personajes_test = fe.get("personajes", [])[:2]  # P1 (timeout) + P2 (JSON inválido)
        escenarios_test = []  # Sin escenarios por ahora
        fe["personajes"] = personajes_test
        fe["escenarios"] = escenarios_test
        te = len(personajes_test) + len(escenarios_test)
    
    # Personajes
    for i, p in enumerate(fe.get("personajes", [])):
        pid = p.get("id", f"P{i}")
        rp(f"Enriqueciendo personaje {pid}...")
        try:
            fps = _seleccionar_frames_personaje(p, plns, fd, MAX_FRAMES_POR_PERSONAJE)
            if not fps:
                logger.warning(f"Sin frames para {pid}")
                ep += 1
                continue
            prmt = _construir_prompt_personaje(p, len(fps))
            _wait_for_rate_limit()
            rj = _llamar_gemini_vision(prmt, fps, chat_fn=chat_fn)
            st["llamadas_llm"] += 1
            st["frames_analizados"] += len(fps)
            dp = _parsear_respuesta_enriquecimiento(rj, "personaje")
            vl, er = _validar_datos_enriquecidos(dp, "personaje")
            if not vl:
                logger.warning(f"Validaci?n {pid}: {len(er)} errores")
            pe = _merge_datos_personaje(p, dp)
            fe["personajes"][i] = pe
            cn = len([k for k in dp if k not in {"id", "nombre", "rol", "arquetipo", "looks"}])
            st["personajes_enriquecidos"] += 1
            st["campos_agregados"] += cn
            logger.info(f"? {pid}: {cn} campos, {len(fps)} frames")
        except Exception as e:
            logger.error(f"Error {pid}: {e}", exc_info=True)
        ep += 1
    # Escenarios
    for i, es in enumerate(fe.get("escenarios", [])):
        eid = es.get("id", f"E{i}")
        rp(f"Enriqueciendo escenario {eid}...")
        try:
            fes = _seleccionar_frames_escenario(es, plns, fd, MAX_FRAMES_POR_ESCENARIO)
            if not fes:
                logger.warning(f"Sin frames para {eid}")
                ep += 1
                continue
            prmt = _construir_prompt_escenario(es, len(fes))
            _wait_for_rate_limit()
            rj = _llamar_gemini_vision(prmt, fes, chat_fn=chat_fn)
            st["llamadas_llm"] += 1
            st["frames_analizados"] += len(fes)
            dp = _parsear_respuesta_enriquecimiento(rj, "escenario")
            vl, er = _validar_datos_enriquecidos(dp, "escenario")
            if not vl:
                logger.warning(f"Validaci?n {eid}: {len(er)} errores")
            ee = _merge_datos_escenario(es, dp)
            fe["escenarios"][i] = ee
            cn = len([k for k in dp if k not in {"id", "nombre", "tipo", "ubicacion", "planos_donde_aparece"}])
            st["escenarios_enriquecidos"] += 1
            st["campos_agregados"] += cn
            logger.info(f"? {eid}: {cn} campos, {len(fes)} frames")
        except Exception as e:
            logger.error(f"Error {eid}: {e}", exc_info=True)
        ep += 1
    # Finalize
    st["tiempo_total_s"] = time.time() - t0
    rp("? Completado")
    logger.info(f"Enriquecimiento: {st['tiempo_total_s']:.1f}s, {st['personajes_enriquecidos']} pers, {st['escenarios_enriquecidos']} escs, {st['campos_agregados']} campos, {st['llamadas_llm']} LLM")
    return (fe, st)

