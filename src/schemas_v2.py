"""
src/schemas_v2.py
Modelos Pydantic, regex del pipeline y schemas JSON compartidos.
Extraído de app_v2.py para que el backend no dependa de la UI.
"""
from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from constants import HOOK_CATEGORIAS_VALIDAS, ROLES_VALIDOS

# ---------------------------------------------------------------------------
# Progreso del pipeline CLI (main.py)
# ---------------------------------------------------------------------------
_STEP_PROGRESS = {1: 0.15, 2: 0.30, 3: 0.45, 4: 0.60, 5: 0.70, 6: 0.96}

_SUBSTAGE_INFO = {
    "L2": (0.78, "Generando esqueleto ✍️ (L2 🔄)"),
    "L3a": (0.84, "Personajes y utilería listos ✅ (L3a 🔄)"),
    "L6": (0.89, "Validación anti-clonación ok ✅ (L6 🔄)"),
    "L7a": (0.93, "Títulos y portada generados ✅ (L7a 🔄)"),
}

_RE_STEP = re.compile(r"\[(\d+)/(\d+)\]\s*(.+)")
_RE_RUN_ID = re.compile(r"run_id=([A-Za-z0-9_-]+)")
# main.py imprime "L2 ✓ · ..." (checkmark U+2713); se acepta también ✅
_RE_SUBSTAGE = re.compile(r"\b(L2|L3a|L6|L7a)\s*[✓✅]")

# ---------------------------------------------------------------------------
# Modelos Pydantic y JSON Schemas (sin $defs para compatibilidad Ollama 0.6.x)
# ---------------------------------------------------------------------------
class FichaPersonajeGemini(BaseModel):
    id: str = Field(..., min_length=1)
    nombre: str = Field(..., min_length=1)
    rol: Literal["protagonista", "antagonista", "secundario", "narrador"]
    descripcion_visual: str = Field(..., min_length=1)
    vestuario: str = ""
    arquetipo: str = ""
    especie_o_tipo: str = ""
    tipo_de_cuerpo: str = ""
    altura_y_complexion: str = ""
    cabeza: str = ""
    piel_o_superficie: str = ""
    ojos_y_cejas: str = ""
    expresion_base: str = ""
    manos_y_extremidades: str = ""
    postura_y_gestos: str = ""
    rasgo_memorable: str = ""
    personalidad: str = ""
    motivacion_y_miedo: str = ""
    contraste_visual_rol: str = ""
    tics_o_gestos_clave: str = ""
    voz: str = ""
    relacion_con_otros: str = ""
    character_concept_en: str = ""
    looks: list[dict] = Field(default_factory=list)


class FichaAudioGemini(BaseModel):
    timestamp: str = Field(..., min_length=1)
    hablante: str = Field(..., min_length=1)
    emocion: str = ""
    dialogo: str = ""
    inicio: str = ""
    fin: str = ""
    subtexto: str = ""


class FichaPlanoGemini(BaseModel):
    id: int = Field(..., ge=1)
    inicio: str = Field(..., min_length=1)
    fin: str = Field(..., min_length=1)
    accion: str = Field(..., min_length=1)
    encuadre: str = Field(..., min_length=1)
    angulo: str = ""
    movimiento: str = ""
    escenario: str = ""
    iluminacion: str = ""
    escenario_id: str = ""
    personajes_en_plano: list[str] = Field(default_factory=list)
    look_ids: list[str] = Field(default_factory=list)
    lente_y_profundidad: str = ""
    composicion: str = ""
    dialogo_asociado: str = ""
    utileria_en_foco: str = ""
    transicion_al_siguiente: str = ""
    proposito_narrativo: str = ""
    expresion_clave: str = ""


class FichaEscenarioGemini(BaseModel):
    id: str = Field(..., min_length=1)
    nombre: str = ""
    tipo: str = ""
    ubicacion: str = ""
    arquitectura_y_decorado: str = ""
    iluminacion: str = ""
    paleta: str = ""
    momento_del_dia: str = ""
    atmosfera: str = ""
    capas_profundidad: str = ""
    temperatura_emocional: str = ""
    scene_prompt_en: str = ""


class FichaMaestraGemini(BaseModel):
    idioma: str = "es-419"
    duracion_s: int = Field(..., ge=1)
    total_planos: int = Field(..., ge=0)
    tesis_central: str = Field(..., min_length=3)
    hook_texto: str = Field(..., min_length=1)
    hook_categoria: Literal[
        "pregunta_retorica",
        "dato_sorprendente",
        "conflicto",
        "promesa",
        "demostracion",
    ]
    cta_texto: str = "ninguno"
    formato: dict = Field(default_factory=dict)
    estilo_visual: dict = Field(default_factory=dict)
    estructura_narrativa: dict = Field(default_factory=dict)
    escenarios: list[FichaEscenarioGemini] = Field(default_factory=list)
    personajes: list[FichaPersonajeGemini] = Field(default_factory=list)
    audio_timeline: list[FichaAudioGemini] = Field(default_factory=list)
    planos: list[FichaPlanoGemini] = Field(default_factory=list)


class PersonajeVersion(BaseModel):
    id: str = Field(..., min_length=1)
    nombre: str = Field(..., min_length=1)
    rol: str = Field(..., min_length=1)
    rasgo_visual: str = Field(..., min_length=1)
    descripcion_completa: str = Field(..., min_length=1)
    especie: str = ""  # especie/tipo según el estilo elegido (ej. "pez payaso")


class VersionHistoria(BaseModel):
    id: int = Field(..., ge=1)
    titulo: str = Field(..., min_length=1)
    angulo: str = Field(..., min_length=1)
    source: Literal["ollama", "gemini", "manual"] = "ollama"
    personajes: list[PersonajeVersion] = Field(..., min_length=1)
    sinopsis: str = Field(..., min_length=10)
    gancho_final: str = Field(..., min_length=3)
    tesis_central: str = Field(..., min_length=5)
    hook_categoria: Literal[
        "pregunta_retorica",
        "dato_sorprendente",
        "conflicto",
        "promesa",
        "demostracion",
    ] = "conflicto"
    hook_apertura: str = ""       # frase hablada de apertura de esta versión
    ambientacion: str = ""        # lugar/mundo donde ocurre la historia
    que_cambia: str = ""          # qué cambia respecto al video original
    como_sirve_a_la_tesis: str = ""  # cómo este ángulo refuerza la tesis
    tono: str = ""                # tono narrativo elegido (comedia_negra, thriller_psicologico, etc.)
    duracion_sugerida_s: int | None = None  # estimación IA dentro de [-10s, +15s]
    duracion_motivo: str = ""     # razón breve si difiere del objetivo


def _build_version_item_schema() -> dict[str, Any]:
    """Schema JSON plano por versión (sin $defs ni $ref para Ollama 0.6.x)."""
    return {
        "type": "object",
        "properties": {
            "titulo": {"type": "string"},
            "angulo": {"type": "string"},
            "personajes": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "nombre": {"type": "string"},
                        "rol": {
                            "type": "string",
                            "enum": list(ROLES_VALIDOS),
                        },
                        "rasgo_visual": {"type": "string"},
                        "descripcion_completa": {"type": "string"},
                    },
                    "required": [
                        "id",
                        "nombre",
                        "rol",
                        "rasgo_visual",
                        "descripcion_completa",
                    ],
                },
            },
            "sinopsis": {"type": "string"},
            "gancho_final": {"type": "string"},
            "tesis_central": {"type": "string"},
            "hook_categoria": {
                "type": "string",
                "enum": list(HOOK_CATEGORIAS_VALIDAS),
            },
        },
        "required": [
            "titulo",
            "angulo",
            "personajes",
            "sinopsis",
            "gancho_final",
            "tesis_central",
            "hook_categoria",
        ],
    }


SCHEMA_3_VERSIONES_OLLAMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "version_1": _build_version_item_schema(),
        "version_2": _build_version_item_schema(),
        "version_3": _build_version_item_schema(),
    },
    "required": ["version_1", "version_2", "version_3"],
}
