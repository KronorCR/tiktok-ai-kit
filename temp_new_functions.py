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
    
    # Deep copy para no mutar el original
    datos = deepcopy(respuesta_json)
    
    # Lista de valores inválidos para limpiar
    valores_invalidos = {
        "n/a", "N/A", "none", "None", "NONE",
        "desconocido", "Desconocido", "DESCONOCIDO",
        "no visible", "No visible", "NO VISIBLE",
        "no disponible", "No disponible", "NO DISPONIBLE",
        "", "null", "NULL"
    }
    
    def limpiar_valor(valor):
        """Convierte valores inválidos a None, mantiene valores válidos."""
        if valor is None:
            return None
        if isinstance(valor, str):
            # Limpiar espacios y verificar si está en valores inválidos
            valor_limpio = valor.strip()
            if valor_limpio in valores_invalidos or not valor_limpio:
                return None
            return valor_limpio
        return valor
    
    def limpiar_dict_recursivo(d: dict) -> dict:
        """Aplica limpiar_valor recursivamente a todos los valores de un dict."""
        resultado = {}
        for clave, valor in d.items():
            if isinstance(valor, dict):
                resultado[clave] = limpiar_dict_recursivo(valor)
            elif isinstance(valor, list):
                resultado[clave] = [
                    limpiar_dict_recursivo(item) if isinstance(item, dict)
                    else limpiar_valor(item)
                    for item in valor
                ]
            else:
                resultado[clave] = limpiar_valor(valor)
        return resultado
    
    # Aplicar limpieza recursiva
    datos = limpiar_dict_recursivo(datos)
    
    # Normalizar hex codes a MAYÚSCULAS
    def normalizar_hex(valor):
        """Convierte hex codes a formato #RRGGBB uppercase."""
        if valor is None:
            return None
        if isinstance(valor, str) and valor.startswith('#'):
            return valor.upper()
        return valor
    
    def normalizar_hex_recursivo(d: dict) -> dict:
        """Aplica normalización de hex codes recursivamente."""
        resultado = {}
        for clave, valor in d.items():
            if isinstance(valor, dict):
                resultado[clave] = normalizar_hex_recursivo(valor)
            elif isinstance(valor, list):
                resultado[clave] = [
                    normalizar_hex_recursivo(item) if isinstance(item, dict)
                    else normalizar_hex(item)
                    for item in valor
                ]
            elif 'color' in clave.lower() or 'hex' in clave.lower() or 'paleta' in clave.lower():
                resultado[clave] = normalizar_hex(valor)
            else:
                resultado[clave] = valor
        return resultado
    
    datos = normalizar_hex_recursivo(datos)
    
    # Extraer y normalizar temperaturas Kelvin (ej: "4500K" → 4500)
    def extraer_kelvin(texto: str | None) -> int | None:
        """Extrae valor numérico de temperatura Kelvin de un string."""
        if texto is None:
            return None
        if isinstance(texto, int):
            return texto
        # Buscar pattern "####K" en el string
        match = re.search(r'(\d{4})K', texto)
        if match:
            return int(match.group(1))
        return None
    
    # Normalizar temperaturas en iluminacion_tecnica o iluminacion_personaje
    for campo_ilum in ['iluminacion_tecnica', 'iluminacion_personaje']:
        if campo_ilum in datos and isinstance(datos[campo_ilum], dict):
            for subcampo, valor in datos[campo_ilum].items():
                if isinstance(valor, str) and 'K' in valor:
                    # Extraer Kelvin del texto pero mantener descripción completa
                    kelvin = extraer_kelvin(valor)
                    if kelvin is not None:
                        # Crear nuevo campo con sufijo _kelvin
                        datos[campo_ilum][f"{subcampo}_kelvin"] = kelvin
    
    # Validar campos requeridos según tipo
    if tipo == "personaje":
        campos_requeridos = ["colores_hex", "texturas_detalladas"]
        for campo in campos_requeridos:
            if campo not in datos:
                raise KeyError(f"Campo requerido '{campo}' faltante en respuesta de personaje")
    
    elif tipo == "escenario":
        campos_requeridos = ["paleta_hex", "iluminacion_tecnica"]
        for campo in campos_requeridos:
            if campo not in datos:
                raise KeyError(f"Campo requerido '{campo}' faltante en respuesta de escenario")
    
    logger.debug(f"Respuesta parseada ({tipo}): {len(datos)} campos top-level")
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
    
    # Regex para validar hex codes (#RRGGBB)
    HEX_PATTERN = re.compile(r'^#[0-9A-F]{6}$')
    
    # Regex para detectar dimensiones con unidades (ej: "180cm", "15mm", "1.5m")
    DIMENSION_PATTERN = re.compile(r'\d+(\.\d+)?\s*(mm|cm|m)\b')
    
    # Valores inválidos que no deberían aparecer después del parsing
    valores_invalidos = {
        "n/a", "N/A", "none", "None", "NONE",
        "desconocido", "Desconocido", "DESCONOCIDO",
        "no visible", "No visible", "NO VISIBLE"
    }
    
    def validar_hex(valor: str, path: str):
        """Valida un código hex y agrega error si es inválido."""
        if valor is None:
            return
        if not isinstance(valor, str):
            errores.append(f"{path}: esperado string hex, recibido {type(valor).__name__}")
            return
        if not HEX_PATTERN.match(valor):
            errores.append(f"{path}: código hex inválido '{valor}' (debe ser #RRGGBB en MAYÚSCULAS)")
    
    def validar_kelvin(valor: int, path: str):
        """Valida temperatura Kelvin en rango 2000-7000K."""
        if valor is None:
            return
        if not isinstance(valor, int):
            errores.append(f"{path}: temperatura Kelvin debe ser int, recibido {type(valor).__name__}")
            return
        if not (2000 <= valor <= 7000):
            errores.append(f"{path}: temperatura Kelvin {valor}K fuera de rango (2000-7000K)")
    
    def validar_dimension(texto: str, path: str):
        """Valida que un texto contenga dimensiones con unidades."""
        if texto is None or not isinstance(texto, str):
            return
        if not DIMENSION_PATTERN.search(texto):
            errores.append(f"{path}: dimensión sin unidades (mm, cm, m) en '{texto}'")
    
    def buscar_valores_invalidos(d: dict, path_base: str = ""):
        """Busca recursivamente valores inválidos que deberían haber sido limpiados."""
        for clave, valor in d.items():
            path_actual = f"{path_base}.{clave}" if path_base else clave
            
            if isinstance(valor, dict):
                buscar_valores_invalidos(valor, path_actual)
            elif isinstance(valor, list):
                for i, item in enumerate(valor):
                    if isinstance(item, dict):
                        buscar_valores_invalidos(item, f"{path_actual}[{i}]")
                    elif isinstance(item, str) and item in valores_invalidos:
                        errores.append(f"{path_actual}[{i}]: valor inválido '{item}' no limpiado")
            elif isinstance(valor, str):
                if valor in valores_invalidos:
                    errores.append(f"{path_actual}: valor inválido '{valor}' no limpiado")
    
    # 1. Buscar valores inválidos
    buscar_valores_invalidos(datos)
    
    # 2. Validar hex codes según tipo
    if tipo == "personaje":
        if "colores_hex" in datos and isinstance(datos["colores_hex"], dict):
            for campo, valor in datos["colores_hex"].items():
                validar_hex(valor, f"colores_hex.{campo}")
        
        # Validar looks_enriquecidos si existe
        if "looks_enriquecidos" in datos and isinstance(datos["looks_enriquecidos"], list):
            for i, look in enumerate(datos["looks_enriquecidos"]):
                if "colores_hex_ropa" in look and isinstance(look["colores_hex_ropa"], dict):
                    for prenda, color in look["colores_hex_ropa"].items():
                        validar_hex(color, f"looks_enriquecidos[{i}].colores_hex_ropa.{prenda}")
        
        # Validar temperaturas Kelvin en iluminacion_personaje
        if "iluminacion_personaje" in datos and isinstance(datos["iluminacion_personaje"], dict):
            for fuente, descripcion in datos["iluminacion_personaje"].items():
                # Buscar campo con sufijo _kelvin creado en parsing
                campo_kelvin = f"{fuente}_kelvin"
                if campo_kelvin in datos["iluminacion_personaje"]:
                    validar_kelvin(datos["iluminacion_personaje"][campo_kelvin], f"iluminacion_personaje.{campo_kelvin}")
        
        # Validar dimensiones en medidas_aproximadas
        if "medidas_aproximadas" in datos and isinstance(datos["medidas_aproximadas"], dict):
            for parte, medida in datos["medidas_aproximadas"].items():
                validar_dimension(medida, f"medidas_aproximadas.{parte}")
    
    elif tipo == "escenario":
        if "paleta_hex" in datos and isinstance(datos["paleta_hex"], dict):
            for campo, valor in datos["paleta_hex"].items():
                validar_hex(valor, f"paleta_hex.{campo}")
        
        # Validar temperaturas Kelvin en iluminacion_tecnica
        if "iluminacion_tecnica" in datos and isinstance(datos["iluminacion_tecnica"], dict):
            for fuente, descripcion in datos["iluminacion_tecnica"].items():
                # Buscar campo con sufijo _kelvin creado en parsing
                campo_kelvin = f"{fuente}_kelvin"
                if campo_kelvin in datos["iluminacion_tecnica"]:
                    validar_kelvin(datos["iluminacion_tecnica"][campo_kelvin], f"iluminacion_tecnica.{campo_kelvin}")
        
        # Validar dimensiones en objetos_medidos
        if "objetos_medidos" in datos and isinstance(datos["objetos_medidos"], dict):
            for objeto, descripcion in datos["objetos_medidos"].items():
                validar_dimension(descripcion, f"objetos_medidos.{objeto}")
    
    # Resumen
    es_valido = len(errores) == 0
    if not es_valido:
        logger.warning(f"Validación fallida para {tipo}: {len(errores)} errores encontrados")
        for error in errores:
            logger.debug(f"  - {error}")
    else:
        logger.debug(f"Validación exitosa para {tipo}")
    
    return (es_valido, errores)
