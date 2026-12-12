"""style_pack.py -- Contrato de un estilo visual completo (Fase 2 del plan).

Un estilo deja de ser "texto suelto": es un paquete validado. El código lee
campos; ya no incrusta frases de un estilo concreto (gemas, especie marina).

Campos nuevos, todos aditivos respecto al catálogo actual:
  - casting_rule: cómo se traduce un personaje al mundo del estilo (español).
  - veo: bloque Veo (identity_lock_default, keep_base, camera_lock, etc.).
  - leak_terms: términos de otros estilos prohibidos en la salida generada.
  - prompt_version: sube con cada cambio de prompt del estilo.
"""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator

CAMARA_FIJA: str = (
    "Fixed tripod camera, no zoom, no push-in, no pan, no cuts. "
    "End framing identical to start framing."
)


class VeoPack(BaseModel):
    """Bloque Veo de un estilo. Todos los campos de texto son obligatorios."""

    model_config = ConfigDict(extra="ignore")

    timing_seconds: int = 8
    words_per_second: float = 2.75
    max_words_per_clip: int = 23
    camera_lock: str = CAMARA_FIJA
    performance_note: str
    identity_lock_default: str
    identity_template: str
    keep_base: str
    keep_extra_template: str
    reinforce_note: str
    fps_generacion: int = 24

    @field_validator(
        "performance_note",
        "identity_lock_default",
        "identity_template",
        "keep_base",
        "keep_extra_template",
        "reinforce_note",
        "camera_lock",
    )
    @classmethod
    def _no_vacio(cls, valor: str) -> str:
        texto = str(valor or "").strip()
        if not texto:
            raise ValueError("el campo veo no puede estar vacío")
        return texto


class EstiloPack(BaseModel):
    """Estilo completo: identidad + reglas de casting + bloque Veo + fugas."""

    model_config = ConfigDict(extra="ignore")

    id: str
    nombre: str
    categoria: str
    tipo_personaje: str
    style_prompt: Optional[str] = None
    casting_rule: str
    leak_terms: list[str]
    veo: VeoPack
    prompt_version: int = 1

    @field_validator("casting_rule")
    @classmethod
    def _casting_no_vacio(cls, valor: str) -> str:
        texto = str(valor or "").strip()
        if not texto:
            raise ValueError("casting_rule no puede estar vacío")
        return texto

    @field_validator("leak_terms")
    @classmethod
    def _leaks_minimos(cls, valor: list[str]) -> list[str]:
        limpios = [str(t).strip() for t in (valor or []) if str(t).strip()]
        if not limpios:
            raise ValueError("leak_terms no puede estar vacío")
        return limpios

    @field_validator("style_prompt")
    @classmethod
    def _style_prompt(cls, valor: Optional[str], info) -> Optional[str]:
        # Solo estilo_propio (segun_referencia) puede vivir sin style_prompt:
        # se extrae de la imagen de referencia antes de avanzar de paso.
        if valor is None and info.data.get("tipo_personaje") == "segun_referencia":
            return valor
        if valor is None or not str(valor).strip():
            raise ValueError("style_prompt es obligatorio salvo en estilo_propio")
        return valor


def validar_estilo(estilo: dict[str, Any], categoria: str | None = None) -> list[str]:
    """Errores del estilo contra el contrato EstiloPack. Vacío = válido.

    `categoria` llega del bloque padre del catálogo cuando el estilo no la
    lleva incrustada.
    """
    datos = dict(estilo)
    if categoria and not str(datos.get("categoria") or "").strip():
        datos["categoria"] = categoria
    try:
        EstiloPack.model_validate(datos)
    except Exception as exc:  # noqa: BLE001 - pydantic agrupa varios errores
        return [str(exc)]
    return []
