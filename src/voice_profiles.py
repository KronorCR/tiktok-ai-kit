"""
src/voice_profiles.py

Generación automática de perfiles de voz detallados para Google Flow/Veo.

Garantiza especificaciones consistentes y únicas para cada personaje,
incluso si el LLM no generó una descripción de voz completa.

Uso:
    from voice_profiles import enriquecer_voz_personaje
    
    personaje = {...}  # ficha con nombre, resumen_narrativo, expresiones, especie
    enriquecer_voz_personaje(personaje, idioma="es-419")
    # personaje["voz"] ahora tiene especificación detallada en inglés
"""
from typing import Any, Optional
import re


# Mapeo de edad a rango vocal
EDAD_VOZ_MAP = {
    # Infantil
    "bebé": "infant voice, 0-2 years, babbling and coos",
    "niño": "child voice, 3-7 years, high-pitched and innocent",
    "niña": "child voice, 3-7 years, high-pitched and innocent",
    "preadolescente": "preteen voice, 8-12 years, energetic and curious",
    
    # Joven
    "adolescente": "teenage voice, 13-17 years, voice cracking occasionally",
    "joven": "young adult voice, 18-25 years, clear and vibrant",
    "adulto joven": "young adult voice, 20-30 years, confident and dynamic",
    
    # Adulto
    "adulto": "adult voice, 30-50 years, mature and steady",
    "mediana edad": "middle-aged voice, 40-55 years, experienced and authoritative",
    
    # Mayor
    "mayor": "elderly voice, 60-75 years, slightly gravelly with wisdom",
    "anciano": "elderly voice, 75+ years, frail but warm, slow pace",
    "anciana": "elderly voice, 75+ years, gentle and weathered",
}


# Mapeo de género/especie a género de voz
GENERO_VOZ_MAP = {
    # Humano
    "masculino": "male",
    "hombre": "male",
    "chico": "male",
    "femenino": "female",
    "mujer": "female",
    "chica": "female",
    "niño": "child",
    "niña": "child",
    "no binario": "androgynous",
    "andrógino": "androgynous",
    
    # No-humano (default a neutro o según contexto)
    "robot": "robotic",
    "máquina": "robotic",
    "alien": "otherworldly",
    "fantasma": "ethereal",
    "espíritu": "ethereal",
    "animal": "creature",
    "bestia": "creature",
}


# Mapeo de personalidad a características tonales
PERSONALIDAD_VOZ_MAP = {
    # Positivo
    "alegre": "cheerful and bright tone",
    "optimista": "upbeat and encouraging tone",
    "juguetón": "playful and teasing tone",
    "cálido": "warm and gentle tone",
    "amable": "kind and soft-spoken tone",
    "entusiasta": "energetic and excitable tone",
    
    # Neutro/Serio
    "serio": "serious and measured tone",
    "profesional": "formal and articulate tone",
    "intelectual": "thoughtful and precise tone",
    "reservado": "calm and restrained tone",
    "misterioso": "enigmatic and hushed tone",
    
    # Negativo
    "arrogante": "smug and condescending tone",
    "malvado": "menacing and cold tone",
    "cruel": "harsh and mocking tone",
    "nervioso": "anxious and stuttering tone",
    "triste": "melancholic and subdued tone",
    "enojado": "aggressive and sharp tone",
    
    # Único
    "sabio": "wise and storytelling tone",
    "cómico": "comedic and exaggerated tone",
    "dramático": "theatrical and dramatic tone",
    "tímido": "shy and quiet tone",
}


# Mapeo de expresiones/gestos a cualidades vocales
EXPRESION_VOZ_MAP = {
    "sonriente": "smooth and pleasant",
    "serio": "steady and unwavering",
    "fruncido": "gravelly and tense",
    "nervioso": "breathy and fast-paced",
    "cansado": "tired and low-energy",
    "enérgico": "vibrant and dynamic",
    "susurrante": "whispered and intimate",
    "gritón": "loud and forceful",
}


# Mapeo de especies no-humanas a características vocales únicas
ESPECIE_VOZ_MAP = {
    # Objetos animados
    "fruta": "slightly muffled, organic texture, juicy articulation",
    "vegetal": "earthy and crisp, vegetal resonance",
    "dulce": "sweet and sticky articulation",
    "pan": "warm and grainy texture",
    "helado": "cool and smooth, slightly melting tone",
    
    # Robots/Máquinas
    "robot": "robotic monotone with slight digital distortion",
    "androide": "synthetic but human-like, precise pronunciation",
    "máquina": "mechanical buzz with metallic resonance",
    
    # Criaturas
    "animal": "animalistic undertones, primal resonance",
    "bestia": "gruff and guttural, beast-like",
    "dragón": "deep and rumbling, fire-breathing rasp",
    "pájaro": "chirpy and light, fluttering articulation",
    
    # Seres sobrenaturales
    "fantasma": "ethereal and echoing, disembodied quality",
    "espíritu": "otherworldly whisper with reverb",
    "alien": "alien harmonics, non-human cadence",
    "monstruo": "distorted and inhuman, menacing growl",
    
    # Elementos
    "agua": "flowing and liquid articulation",
    "fuego": "crackling and intense, burning passion",
    "roca": "solid and gravelly, stone-like weight",
    "viento": "airy and breezy, whistling quality",
}


def detectar_edad(texto: str) -> Optional[str]:
    """Detecta la edad aproximada del personaje desde el texto descriptivo."""
    texto_lower = texto.lower()
    
    # Buscar menciones explícitas de edad
    for clave, descripcion in EDAD_VOZ_MAP.items():
        if clave in texto_lower:
            return descripcion
    
    # Búsqueda por rangos numéricos (ej: "25 años", "age 30")
    match = re.search(r'(\d+)\s*(?:años|year|age)', texto_lower)
    if match:
        edad_num = int(match.group(1))
        if edad_num < 3:
            return EDAD_VOZ_MAP["bebé"]
        elif edad_num < 8:
            return EDAD_VOZ_MAP["niño"]
        elif edad_num < 13:
            return EDAD_VOZ_MAP["preadolescente"]
        elif edad_num < 18:
            return EDAD_VOZ_MAP["adolescente"]
        elif edad_num < 30:
            return EDAD_VOZ_MAP["joven"]
        elif edad_num < 55:
            return EDAD_VOZ_MAP["adulto"]
        elif edad_num < 75:
            return EDAD_VOZ_MAP["mayor"]
        else:
            return EDAD_VOZ_MAP["anciano"]
    
    # Default: adulto
    return EDAD_VOZ_MAP["adulto"]


def detectar_genero(texto: str, rol: str) -> str:
    """Detecta el género de voz desde el texto descriptivo."""
    texto_lower = texto.lower()
    
    # Buscar menciones explícitas
    for clave, genero in GENERO_VOZ_MAP.items():
        if clave in texto_lower:
            return genero
    
    # Default según rol (protagonista/antagonista suelen ser adultos)
    return "androgynous"  # Neutro si no se detecta


def detectar_personalidad(texto: str) -> str:
    """Detecta características de personalidad desde el texto descriptivo."""
    texto_lower = texto.lower()
    
    rasgos_encontrados = []
    for clave, tono in PERSONALIDAD_VOZ_MAP.items():
        if clave in texto_lower:
            rasgos_encontrados.append(tono)
    
    if rasgos_encontrados:
        return rasgos_encontrados[0]  # Usar el primero encontrado
    
    # Default
    return "neutral and balanced tone"


def detectar_cualidad_vocal(texto: str) -> str:
    """Detecta cualidades vocales desde expresiones/gestos."""
    texto_lower = texto.lower()
    
    for clave, cualidad in EXPRESION_VOZ_MAP.items():
        if clave in texto_lower:
            return cualidad
    
    # Default
    return "clear and natural"


def detectar_especie_voz(texto: str) -> Optional[str]:
    """Detecta modificadores vocales por especie no-humana."""
    texto_lower = texto.lower()
    
    for clave, modificador in ESPECIE_VOZ_MAP.items():
        if clave in texto_lower:
            return modificador
    
    return None


def enriquecer_voz_personaje(
    personaje: dict[str, Any],
    idioma: str = "es-419",
    forzar: bool = False
) -> None:
    """Enriquece el campo 'voz' del personaje con especificación detallada.
    
    Args:
        personaje: dict con campos nombre, resumen_narrativo, expresiones,
                   personalidad, especie_o_tipo, rol, voz.
        idioma: código de idioma (para futura localización de ejemplos).
        forzar: si True, regenera incluso si ya existe una voz detallada.
    
    Modifica personaje["voz"] in-place.
    
    Ejemplo de salida:
        "Female voice, mid-20s, warm and playful tone, slightly raspy,
         medium pace, casual urban accent"
    """
    voz_actual = str(personaje.get("voz") or "").strip()
    
    # Si ya tiene una especificación detallada (>60 caracteres con palabras clave),
    # no sobrescribir a menos que se fuerce
    if not forzar and len(voz_actual) > 60 and any(
        kw in voz_actual.lower()
        for kw in ["voice", "tone", "pace", "accent", "pitch"]
    ):
        return  # Ya tiene especificación completa
    
    # Recolectar datos del personaje
    nombre = str(personaje.get("nombre") or "")
    resumen = str(personaje.get("resumen_narrativo") or "")
    personalidad_txt = str(personaje.get("personalidad") or "")
    expresiones = str(personaje.get("expresiones") or "")
    especie = str(personaje.get("especie_o_tipo") or "")
    rol = str(personaje.get("rol") or "secundario")
    
    # Concatenar todo el texto descriptivo
    texto_completo = f"{resumen} {personalidad_txt} {expresiones} {especie}"
    
    # Detectar componentes
    edad_desc = detectar_edad(texto_completo) or "adult voice, 30-50 years, mature"
    genero = detectar_genero(texto_completo, rol)
    personalidad = detectar_personalidad(texto_completo)
    cualidad = detectar_cualidad_vocal(expresiones or personalidad_txt)
    especie_mod = detectar_especie_voz(especie)
    
    # Ensamblar especificación
    partes = []
    
    # 1. Género y edad
    if genero in ["male", "female", "androgynous", "child"]:
        partes.append(f"{genero.capitalize()} voice")
    elif genero in ["robotic", "ethereal", "otherworldly", "creature"]:
        partes.append(f"{genero.capitalize()} voice")
    
    # Edad (ya viene con "voice" incluido en algunos casos)
    if "voice" not in edad_desc:
        partes.append(edad_desc)
    else:
        # Reemplazar el "voice" duplicado
        edad_desc_clean = edad_desc.replace(" voice", "").strip()
        if edad_desc_clean and edad_desc_clean not in partes[0]:
            partes.append(edad_desc_clean)
    
    # 2. Personalidad/tono
    partes.append(personalidad)
    
    # 3. Cualidad vocal
    partes.append(cualidad)
    
    # 4. Ritmo (inferir desde personalidad)
    if "energetic" in personalidad or "excitable" in personalidad:
        partes.append("fast pace")
    elif "slow" in edad_desc or "elderly" in edad_desc or "wise" in personalidad:
        partes.append("slow deliberate pace")
    else:
        partes.append("medium pace")
    
    # 5. Modificador de especie (si aplica)
    if especie_mod:
        partes.append(especie_mod)
    
    # Unir todo
    voz_nueva = ", ".join(partes)
    
    # Limitar longitud (Flow/Veo prefiere <150 caracteres)
    if len(voz_nueva) > 150:
        voz_nueva = voz_nueva[:147] + "..."
    
    personaje["voz"] = voz_nueva


def enriquecer_voces_proyecto(proyecto: dict[str, Any], forzar: bool = False) -> None:
    """Enriquece las voces de todos los personajes de un proyecto.
    
    Args:
        proyecto: dict con 'personajes_completos' o 'personajes_borrador'.
        forzar: si True, regenera todas las voces incluso si existen.
    """
    idioma = str(proyecto.get("idioma") or "es-419")
    
    personajes = (
        proyecto.get("personajes_completos")
        or proyecto.get("personajes_borrador")
        or []
    )
    
    for p in personajes:
        enriquecer_voz_personaje(p, idioma=idioma, forzar=forzar)


# ===========================================================================
# CLI para testing
# ===========================================================================

if __name__ == "__main__":
    import json
    
    # Ejemplo 1: Personaje femenino joven
    p1 = {
        "nombre": "Luna",
        "resumen_narrativo": "Una joven detective de 25 años, valiente y curiosa",
        "personalidad": "Alegre pero reservada cuando investiga",
        "expresiones": "Sonriente la mayoría del tiempo, se pone seria cuando analiza pistas",
        "especie_o_tipo": "Humana",
        "rol": "protagonista",
        "voz": ""
    }
    
    # Ejemplo 2: Robot anciano
    p2 = {
        "nombre": "R-47",
        "resumen_narrativo": "Un robot con 200 años de servicio, sabio y cansado",
        "personalidad": "Serio y nostálgico, habla lento como un narrador",
        "expresiones": "Movimientos lentos y deliberados",
        "especie_o_tipo": "Robot humanoide",
        "rol": "secundario",
        "voz": ""
    }
    
    # Ejemplo 3: Fruta animada
    p3 = {
        "nombre": "Frutimelón",
        "resumen_narrativo": "Un melón con brazos y piernas, siempre optimista",
        "personalidad": "Juguetón y entusiasta, le encanta hacer bromas",
        "expresiones": "Sonrisa permanente, gestos exagerados",
        "especie_o_tipo": "Humanoide frutal (melón)",
        "rol": "protagonista",
        "voz": ""
    }
    
    print("=" * 70)
    print("PRUEBA DE GENERACIÓN DE PERFILES DE VOZ")
    print("=" * 70)
    print()
    
    for personaje in [p1, p2, p3]:
        print(f"🎭 {personaje['nombre']}")
        print(f"   Especie: {personaje['especie_o_tipo']}")
        print(f"   Personalidad: {personaje['personalidad']}")
        print()
        
        enriquecer_voz_personaje(personaje)
        
        print(f"   🎙️ VOZ GENERADA:")
        print(f"   {personaje['voz']}")
        print()
        print("-" * 70)
        print()
