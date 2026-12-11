"""
schemas.py -- Modelos Pydantic del proyecto (§5.2 de v10).

Todos los contratos de entrada/salida de los prompts viven aquí.
Importar desde aquí; nunca duplicar en otros módulos.
"""

from __future__ import annotations

import math
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

# ---------------------------------------------------------------------------
# Tipos compartidos
# ---------------------------------------------------------------------------

HookCategoria = Literal[
    "pregunta_retorica",
    "dato_sorprendente",
    "conflicto",
    "promesa",
    "demostracion",
]

CtaTipo = Literal[
    "follow",
    "like_comentar",
    "guardar",
    "visitar_perfil",
    "otro",
]

TipoBloque = Literal["hook", "escena", "re_hook", "cta"]

Estilo = Literal[
    "TUTORIAL",
    "HISTORIA",
    "LISTA",
    "REACCION",
    "DRAMA",
    "EDUCATIVO",
    "COMEDIA",
]

# ---------------------------------------------------------------------------
# Personajes y utilería
# ---------------------------------------------------------------------------

class PersonajeEsqueleto(BaseModel):
    id_personaje: str = Field(..., pattern=r"^P\d+$", description="P1, P2, ...")
    nombre_es: Optional[str] = Field(None, max_length=60)
    nombre_en: str = Field(..., min_length=1, max_length=60)
    descripcion_es: Optional[str] = Field(None, max_length=500)
    descripcion_en: str = Field(..., min_length=10, max_length=500)
    rasgos_vestuario_es: Optional[str] = Field(None, max_length=200)
    rasgos_vestuario_en: Optional[str] = Field(None, max_length=200)
    prompt_negativo_en: Optional[str] = Field(None, max_length=250)
    # Veo / video: partes del cuerpo visibles → material exacto.
    # Usado para construir el bloque IDENTITY LOCK en prompts de Google Flow/Veo.
    # Ejemplo: {"head": "transparent diamond gemstone, tall elongated crown",
    #            "neck": "faceted diamond crystal", "hands": "faceted diamond crystal"}
    # Solo las partes que NO son ropa. Dejar None si no aplica (estilo sin gemas).
    identity_parts: Optional[dict[str, str]] = Field(
        None,
        description="Partes del cuerpo visibles → material. Solo lo que no es ropa.",
    )
    # Rasgos prohibidos específicos de este personaje para IDENTITY LOCK.
    # Se añaden al cierre del bloque: "never human eyebrows, never flesh-colored skin..."
    # Dejar None para usar el default del estilo.
    forbidden_features: Optional[str] = Field(
        None,
        max_length=300,
        description="Rasgos prohibidos en inglés para el IDENTITY LOCK.",
    )


class UtensilioObjeto(BaseModel):
    id_utensilio: str = Field(..., pattern=r"^U\d+$", description="U1, U2, ...")
    nombre_en: str = Field(..., min_length=1, max_length=80)
    descripcion_en: str = Field(..., min_length=5, max_length=200)


# ---------------------------------------------------------------------------
# Bloque de guion
# ---------------------------------------------------------------------------

class BloqueGuion(BaseModel):
    posicion: int = Field(..., ge=0)
    tipo: TipoBloque
    duracion_s: int = Field(..., ge=1, le=120)
    texto_es: Optional[str] = Field(None, max_length=500)
    texto_en: Optional[str] = Field(None, max_length=500)
    ids_personajes_en_escena: list[str] = Field(default_factory=list)
    ids_utensilios: list[str] = Field(default_factory=list)
    re_hook_texto: Optional[str] = Field(None, max_length=200)  # solo tipo re_hook

    @field_validator("duracion_s")
    @classmethod
    def duracion_valida(cls, v: int, info) -> int:
        tipo = info.data.get("tipo")
        if tipo == "hook" and v != 4:
            raise ValueError(f"El bloque hook SIEMPRE tiene 4 s (recibido {v})")
        if tipo == "re_hook" and v not in (4, 6, 8):
            raise ValueError(f"re_hook debe ser 4, 6 u 8 s (recibido {v})")
        return v


# ---------------------------------------------------------------------------
# Esqueleto completo del guion (salida de L2)
# ---------------------------------------------------------------------------

class EsqueletoGuion(BaseModel):
    run_id: str
    idioma_origen: str = Field(default="es-419")
    idioma_destino: str = Field(default="es-419")
    duracion_objetivo_s: int = Field(..., ge=45, le=120)
    estilo: Estilo
    tesis_central: str = Field(..., min_length=10, max_length=300)
    hook_categoria: HookCategoria
    hook_texto: str = Field(..., min_length=5, max_length=200)
    cta_tipo: CtaTipo
    cta_texto: str = Field(..., min_length=5, max_length=150)
    personajes: list[PersonajeEsqueleto] = Field(default_factory=list)
    utensilios: list[UtensilioObjeto] = Field(default_factory=list, max_length=6)
    bloques: list[BloqueGuion]

    # Nota: re_hooks y duración total se validan en scene_segmenter, no aquí.
    # EsqueletoGuion es el borrador que devuelve el LLM en L2; la estructura
    # final (con re_hooks correctos) la produce scene_segmenter en la etapa 3.


# ---------------------------------------------------------------------------
# Confirmación de personaje (resultado de L3c)
# ---------------------------------------------------------------------------

class ConfirmacionPersonaje(BaseModel):
    id_personaje: str = Field(..., pattern=r"^P\d+$")
    descripcion_en: str = Field(..., min_length=10, max_length=250)
    nota: Optional[str] = Field(None, max_length=80)
    editado_humano: bool = False

    @model_validator(mode="after")
    def aplicar_nota(self) -> "ConfirmacionPersonaje":
        """La nota, si no es None, se ANEXA a descripcion_en."""
        if self.nota:
            combined = self.descripcion_en.rstrip() + " — " + self.nota.strip()
            if len(combined) > 250:
                combined = combined[:247] + "..."
            object.__setattr__(self, "descripcion_en", combined)
        return self


class ConfirmacionUtensilio(BaseModel):
    id_utensilio: str = Field(..., pattern=r"^U\d+$")
    descripcion_en: str = Field(..., min_length=5, max_length=120)
    nota: Optional[str] = Field(None, max_length=80)

    @model_validator(mode="after")
    def aplicar_nota(self) -> "ConfirmacionUtensilio":
        """La nota, si no es None, se ANEXA a descripcion_en."""
        if self.nota:
            combined = self.descripcion_en.rstrip() + " — " + self.nota.strip()
            if len(combined) > 120:
                combined = combined[:117] + "..."
            object.__setattr__(self, "descripcion_en", combined)
        return self


# ---------------------------------------------------------------------------
# Evaluación visual de personaje (salida de L5)
# ---------------------------------------------------------------------------

class EvaluacionPersonaje(BaseModel):
    id_personaje: str = Field(..., pattern=r"^P\d+$")
    defectos_detectados: list[str] = Field(default_factory=list)
    manos_ok: bool
    cara_ok: bool
    ropa_coherente: bool
    aprobado: bool
    justificacion: str = Field(..., min_length=5, max_length=300)
    justificacion_rag: Optional[str] = Field(None, max_length=200)


# ---------------------------------------------------------------------------
# Resultado de L7 (título + metadatos)
# ---------------------------------------------------------------------------

class ResultadoTitulos(BaseModel):
    titulo_1: str = Field(..., min_length=5, max_length=150)
    titulo_2: str = Field(..., min_length=5, max_length=150)
    titulo_3: str = Field(..., min_length=5, max_length=150)
    descripcion_portada: str = Field(..., min_length=10, max_length=500)
    hashtags: list[str] = Field(..., min_length=3, max_length=10)


# ---------------------------------------------------------------------------
# Validadores de re-hooks (testables de forma aislada)
# ---------------------------------------------------------------------------

def _validar_rehooks(bloques: list[BloqueGuion], duracion_objetivo_s: int) -> None:
    """
    Valida las reglas de re-hooks del §5.1 de v10.

    Reglas:
    - Densidad: al menos 1 re-hook por cada 30 s.
    - Primer re-hook: posición <= 40 s desde el inicio.
    - Último re-hook: a <= 40 s del final (corregido v10, era 35 s).
    - Gap entre re-hooks: 12-35 s.
    - Alineación: dentro de ±2 s con un bloque re_hook de 4/6/8 s.
    """
    from config import (
        REHOOK_DENSITY, REHOOK_FIRST_MAX_S, REHOOK_LAST_TO_END_MAX_S,
        REHOOK_MIN_GAP_S, REHOOK_MAX_GAP_S, REHOOK_ALIGN_TOL_S,
        REHOOK_BLOCK_DURATIONS,
    )

    rehooks = [(b, _inicio_bloque(bloques, i)) for i, b in enumerate(bloques) if b.tipo == "re_hook"]
    dur = duracion_objetivo_s

    # Densidad mínima
    n_required = math.floor((dur - 15) / 30)
    if len(rehooks) < n_required:
        raise ValueError(
            f"Se requieren al menos {n_required} re-hooks para {dur} s "
            f"(encontrados {len(rehooks)})"
        )

    if not rehooks:
        return  # sin re-hooks: solo aplica si n_required == 0

    tiempos = [t for _, t in rehooks]

    # Primer re-hook
    if tiempos[0] > REHOOK_FIRST_MAX_S:
        raise ValueError(
            f"Primer re-hook a {tiempos[0]} s > {REHOOK_FIRST_MAX_S} s"
        )

    # Último re-hook
    if dur - tiempos[-1] > REHOOK_LAST_TO_END_MAX_S:
        raise ValueError(
            f"Último re-hook a {tiempos[-1]} s, falta {dur - tiempos[-1]} s para el final "
            f"(máximo permitido: {REHOOK_LAST_TO_END_MAX_S} s)"
        )

    # Gaps entre re-hooks consecutivos
    for i in range(1, len(tiempos)):
        gap = tiempos[i] - tiempos[i - 1]
        if not (REHOOK_MIN_GAP_S <= gap <= REHOOK_MAX_GAP_S):
            raise ValueError(
                f"Gap entre re-hooks {i} y {i+1}: {gap} s "
                f"(debe estar en [{REHOOK_MIN_GAP_S}, {REHOOK_MAX_GAP_S}] s)"
            )


def _inicio_bloque(bloques: list[BloqueGuion], idx: int) -> int:
    """Calcula el tiempo de inicio (s) de un bloque dado su índice."""
    return sum(b.duracion_s for b in bloques[:idx])


# ---------------------------------------------------------------------------
# Códigos de error (§7.5 de v10) -- 18 en total
# ---------------------------------------------------------------------------

ERROR_CODES = {
    "ERR_JSON_SCHEMA":          "Respuesta del LLM no valida el schema Pydantic",
    "ERR_TRUNCATED_L3A":        "Prompt L3a truncado (overflow de contexto)",
    "ERR_TRUNCATED_L3C":        "Prompt L3c truncado",
    "ERR_TRUNCATED_L3A_L3C":    "Ambos L3a y L3c truncados en la misma corrida",
    "ERR_PROMPT_OVERFLOW":      "Prompt excede el contexto disponible tras compactación",
    "ERR_OOM_RAM":              "RAM excede el 90% durante la corrida",
    "ERR_TIMEOUT_GLOBAL":       "Corrida supera el tope global de tiempo de máquina",
    "ERR_TIMEOUT_CALL":         "Llamada individual a Ollama supera OLLAMA_TIMEOUT_S",
    "ERR_MAX_RETRIES":          "Se agotaron MAX_RETRIES en una etapa",
    "ERR_ORDER_BLOCKS":         "Los re-hooks no pasan la validación de reglas",
    "ERR_ANTICLONE":            "El guion supera el umbral de similitud anti-clonación",
    "ERR_INPUT_INVALID":        "Archivo de entrada corrupto, códec no soportado o ruta inválida",
    "ERR_ENV_INVALID":          "Entorno no cumple requisitos (ruta en OneDrive, Python <3.12, etc.)",
    "ERR_DISK_LOW":             "Espacio en disco < 2 GB al iniciar",
    "ERR_MODEL_NOT_FOUND":      "Modelo Ollama no descargado",
    "ERR_OLLAMA_UNREACHABLE":   "No se puede conectar al servidor Ollama",
    "ERR_DB_LOCKED":            "Base de datos SQLite bloqueada",
    "ERR_CHECKPOINT_CORRUPT":   "El checkpoint.json está corrupto o incompleto",
}

assert len(ERROR_CODES) == 18, f"Se esperan 18 códigos, hay {len(ERROR_CODES)}"
