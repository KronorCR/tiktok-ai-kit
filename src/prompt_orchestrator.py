"""
prompt_orchestrator.py -- Orquestador de etapas L2 → L7.

Coordina las etapas del pipeline de generación de guiones:
  L2  : estructura general del guion (EsqueletoGuion)
  L3a : personajes y utilería
  L3b : texto de cada bloque (modo híbrido Gemini, opcional)
  L3c : confirmación post-edición humana
  L6  : anti-clonación (Jaccard + coseno bge-m3)
  L7a : títulos
  L7b : descripción de portada

Cada etapa:
  1. Construye el prompt con la plantilla correspondiente.
  2. Llama a ollama_client.llamar() con el schema Pydantic.
  3. Valida la respuesta y la guarda en el supervisor (checkpoint).
  4. Registra métricas en el log.

Anti-clonación (§5.5 de v10):
  - Jaccard de 5-gramas: si > JACCARD_THRESHOLD → sospechoso.
  - Coseno bge-m3: si > COSINE_THRESHOLD → ERR_ANTICLONE.
  - Se compara contra los 9 pares de control y los RAG_TOP_K guiones recuperados.
"""

from __future__ import annotations

import json
import logging
import math
import re
from typing import Any, Optional

import config as cfg
from ollama_client import llamar
from schemas import (
    EsqueletoGuion, PersonajeEsqueleto, UtensilioObjeto,
    ConfirmacionPersonaje, ConfirmacionUtensilio,
    ResultadoTitulos, BloqueGuion,
    ERROR_CODES,
)
from supervisor import Supervisor, SupervisorError
from viral_rag import embed, coseno

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Schemas JSON para `format` (derivados de Pydantic, sin computed_fields)
# ---------------------------------------------------------------------------

def _schema_simple(fields: dict[str, Any]) -> dict:
    """Genera un JSON schema mínimo con los campos indicados."""
    return {
        "type": "object",
        "properties": fields,
        "required": list(fields.keys()),
    }


SCHEMA_L2 = {
    "type": "object",
    "properties": {
        "tesis_central":   {"type": "string"},
        "hook_texto":      {"type": "string"},
        "hook_categoria":  {"type": "string", "enum": ["pregunta_retorica","dato_sorprendente","conflicto","promesa","demostracion"]},
        "cta_texto":       {"type": "string"},
        "cta_tipo":        {"type": "string", "enum": ["follow","like_comentar","guardar","visitar_perfil","otro"]},
        "bloques": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "posicion":   {"type": "integer"},
                    "tipo":       {"type": "string", "enum": ["hook","escena","re_hook","cta"]},
                    "duracion_s": {"type": "integer"},
                    "texto_es":   {"type": "string"},
                    "ids_personajes_en_escena": {"type": "array", "items": {"type": "string"}},
                    "ids_utensilios_en_escena":  {"type": "array", "items": {"type": "string"}},
                },
                "required": ["posicion","tipo","duracion_s","texto_es"],
            }
        },
    },
    "required": ["tesis_central","hook_texto","hook_categoria","cta_texto","cta_tipo","bloques"],
}

SCHEMA_TITULOS = _schema_simple({
    "titulo_1": {"type": "string"},
    "titulo_2": {"type": "string"},
    "titulo_3": {"type": "string"},
    "descripcion_portada": {"type": "string"},
    "hashtags": {"type": "array", "items": {"type": "string"}},
})


# ---------------------------------------------------------------------------
# Anti-clonación (§5.5)
# ---------------------------------------------------------------------------

def _ngramas(texto: str, n: int = cfg.JACCARD_NGRAM) -> set[str]:
    """N-gramas de palabras del texto en minúsculas."""
    palabras = re.findall(r"\w+", texto.lower())
    return {" ".join(palabras[i:i+n]) for i in range(len(palabras) - n + 1)}


def jaccard(a: str, b: str) -> float:
    """Similitud de Jaccard sobre n-gramas de palabras."""
    sa, sb = _ngramas(a), _ngramas(b)
    if not sa and not sb:
        return 0.0
    inter = len(sa & sb)
    union = len(sa | sb)
    return inter / union if union > 0 else 0.0


def verificar_anticlone(
    guion: str,
    referencias: list[str],
    etiqueta: str = "anticlone",
) -> dict[str, float]:
    """
    Compara `guion` contra cada referencia.
    Lanza SupervisorError("ERR_ANTICLONE") si alguna similitud supera el umbral.
    Devuelve {max_jaccard, max_coseno}.
    """
    max_j = 0.0
    max_c = 0.0

    if not referencias:
        return {"max_jaccard": 0.0, "max_coseno": 0.0}

    vec_guion = embed(guion)

    for ref in referencias:
        j = jaccard(guion, ref)
        max_j = max(max_j, j)
        if j > cfg.JACCARD_THRESHOLD:
            # Solo calculamos coseno si Jaccard ya es sospechoso
            vec_ref = embed(ref)
            c = coseno(vec_guion, vec_ref)
            max_c = max(max_c, c)
            if c > cfg.COSINE_THRESHOLD:
                raise SupervisorError(
                    "ERR_ANTICLONE",
                    f"{etiqueta}: coseno {c:.3f} > {cfg.COSINE_THRESHOLD} con una referencia",
                )

    return {"max_jaccard": max_j, "max_coseno": max_c}


# ---------------------------------------------------------------------------
# Tesis por bloque (§5.4)
# ---------------------------------------------------------------------------

def evaluar_tesis(
    bloques: list[BloqueGuion],
    tesis_central: str,
) -> dict[str, Any]:
    """
    Calcula la similitud coseno de cada bloque con la tesis central.
    Marca como débiles los que caen bajo el percentil TESIS_WEAK_PERCENTILE,
    excluyendo los tipos en TESIS_EXCLUDE_TYPES.
    Devuelve {sims: list[float], debiles: list[int], sim_ensamblado: float}.
    """
    vec_tesis = embed(tesis_central)
    textos = [b.texto_es or "" for b in bloques]
    guion_ensamblado = " ".join(t for t in textos if t)

    sims: list[float] = []
    for b in bloques:
        if b.tipo in cfg.TESIS_EXCLUDE_TYPES or not b.texto_es:
            sims.append(1.0)   # excluidos = no débiles
        else:
            sims.append(coseno(embed(b.texto_es), vec_tesis))

    # Percentil sobre los NO excluidos
    candidatos = [
        s for b, s in zip(bloques, sims)
        if b.tipo not in cfg.TESIS_EXCLUDE_TYPES
    ]
    if candidatos:
        candidatos_sorted = sorted(candidatos)
        idx = max(0, math.ceil(len(candidatos_sorted) * cfg.TESIS_WEAK_PERCENTILE / 100) - 1)
        umbral_percentil = candidatos_sorted[idx]
    else:
        umbral_percentil = 0.0

    debiles = [
        i for i, (b, s) in enumerate(zip(bloques, sims))
        if b.tipo not in cfg.TESIS_EXCLUDE_TYPES and s <= umbral_percentil
    ]

    sim_ensamblado = coseno(embed(guion_ensamblado), vec_tesis) if guion_ensamblado else 0.0

    return {
        "sims": sims,
        "debiles": debiles,
        "sim_ensamblado": sim_ensamblado,
        "umbral_percentil": umbral_percentil,
    }


# ---------------------------------------------------------------------------
# Construcción de prompts (simplificada; las plantillas Jinja2 van en S8)
# ---------------------------------------------------------------------------

def _msg(role: str, content: str) -> dict:
    return {"role": role, "content": content}


def _prompt_l2(
    duracion_s: int,
    estilo: str,
    idioma: str,
    contexto_rag: str,
    tesis_sugerida: str = "",
    rag_guiones: list[dict] | None = None,
) -> list[dict]:
    # Intentar usar plantilla Jinja2 según el estilo
    plantillas = {
        "TUTORIAL": "plantilla_01.md.j2",
        "HISTORIA": "plantilla_02.md.j2",
        "LISTA":    "plantilla_03.md.j2",
        "DRAMA":    "plantilla_04.md.j2",
        "REACCION": "plantilla_05.md.j2",
        "EDUCATIVO":"plantilla_06.md.j2",
    }
    nombre = plantillas.get(estilo, "plantilla_01.md.j2")
    ruta = cfg.TEMPLATES_DIR / nombre
    try:
        from jinja2 import Environment, FileSystemLoader, StrictUndefined
        env = Environment(
            loader=FileSystemLoader(str(cfg.TEMPLATES_DIR)),
            trim_blocks=True,
            lstrip_blocks=True,
            undefined=StrictUndefined,
        )
        tmpl = env.get_template(nombre)
        sistema = tmpl.render(
            duracion_s=duracion_s,
            estilo=estilo,
            idioma=idioma,
            rag_guiones=rag_guiones or [],
            tesis_sugerida=tesis_sugerida or "",
            ids_personajes_en_escena=[],
        )
    except Exception:
        # Fallback al prompt hardcodeado si Jinja2 falla
        sistema = (
            f"Eres un experto en guiones virales para TikTok en formato 9:16.\n"
            f"Genera un guion para un vídeo de {duracion_s} segundos.\n"
            f"Estilo: {estilo}. Idioma principal: {idioma}.\n"
            f"[RAG]\n{contexto_rag}\n[/RAG]\n"
            f"Responde SOLO con el JSON del esqueleto del guion."
        )
    usuario = (
        f"{cfg.NO_THINK_PREFIX}"
        f"Crea el esqueleto del guion"
        f"{f' con la siguiente idea central: {tesis_sugerida}' if tesis_sugerida else ''}.\n"
        f"Duración objetivo: {duracion_s} s."
    )
    return [_msg("system", sistema), _msg("user", usuario)]


def _prompt_l3a(
    esqueleto: EsqueletoGuion,
    contexto_rag: str,
) -> list[dict]:
    bloques_txt = "\n".join(
        f"  Bloque {b.posicion} ({b.tipo}, {b.duracion_s}s): {b.texto_es or ''}"
        for b in esqueleto.bloques
    )
    sistema = (
        f"Eres un director de arte. Define los personajes y la utilería del guion.\n"
        f"[RAG]\n{contexto_rag}\n[/RAG]\n"
        f"[PERSONAJES]\nTesis: {esqueleto.tesis_central}\n"
        f"Bloques:\n{bloques_txt}\n[/PERSONAJES]\n"
        f"Genera máximo 6 utensilios. id_personaje: P1, P2, ...; id_utensilio: U1, U2, ...\n"
        f"Responde SOLO con JSON."
    )
    usuario = f"{cfg.NO_THINK_PREFIX}Define los personajes y la utilería."
    return [_msg("system", sistema), _msg("user", usuario)]


def _prompt_l3c(
    personaje: PersonajeEsqueleto,
    nota_humana: Optional[str] = None,
) -> list[dict]:
    nota = f"\nNota del editor: {nota_humana}" if nota_humana else ""
    sistema = (
        f"Confirma la descripción del personaje para Nano Banana (generador de imágenes).\n"
        f"Personaje: {personaje.nombre_en}\n"
        f"Descripción actual: {personaje.descripcion_en}{nota}\n"
        f"Responde con JSON: {{\"descripcion_en\": \"...\", \"nota\": null_o_string}}"
    )
    usuario = f"{cfg.NO_THINK_PREFIX}Confirma o ajusta la descripción."
    return [_msg("system", sistema), _msg("user", usuario)]


def _prompt_l7a(
    guion_completo: str,
    tesis: str,
    idioma: str,
) -> list[dict]:
    sistema = (
        f"Genera 3 títulos virales para TikTok y una descripción de portada.\n"
        f"Idioma: {idioma}. Tesis: {tesis}\n"
        f"Guion:\n{guion_completo[:1500]}\n"
        f"Responde SOLO con JSON."
    )
    usuario = f"{cfg.NO_THINK_PREFIX}Genera los títulos y la descripción de portada."
    return [_msg("system", sistema), _msg("user", usuario)]


# ---------------------------------------------------------------------------
# Orquestador principal
# ---------------------------------------------------------------------------

class Orchestrator:
    """
    Coordina las etapas L2 → L7 de una corrida.

    Uso:
        orch = Orchestrator(supervisor, run_id="abc", plan="B1")
        esqueleto = orch.etapa_l2(duracion_s=72, estilo="DRAMA", ...)
        orch.etapa_l3a(esqueleto, ...)
        ...
        titulos = orch.etapa_l7a(guion_completo, tesis, idioma)
    """

    def __init__(
        self,
        supervisor: Supervisor,
        run_id: str,
        plan: str = "B1",
        referencias_anticlone: Optional[list[str]] = None,
    ):
        self.sup = supervisor
        self.run_id = run_id
        self.plan = plan
        self.referencias = referencias_anticlone or []

    # ------------------------------------------------------------------
    # L2: esqueleto del guion
    # ------------------------------------------------------------------

    def etapa_l2(
        self,
        duracion_s: int,
        estilo: str,
        idioma: str = "es-419",
        contexto_rag: str = "",
        tesis_sugerida: str = "",
        rag_guiones: list[dict] | None = None,
    ) -> EsqueletoGuion:
        self.sup.check("L2")
        msgs = _prompt_l2(duracion_s, estilo, idioma, contexto_rag, tesis_sugerida, rag_guiones)
        texto, metricas = llamar(
            msgs,
            schema=SCHEMA_L2,
            pydantic_model=None,   # validamos manualmente después de inyectar campos
            etiqueta="L2",
        )
        try:
            datos = json.loads(texto)
            # Inyectar campos que el modelo no genera pero Pydantic requiere
            datos["run_id"] = self.run_id
            datos["duracion_objetivo_s"] = duracion_s
            datos["estilo"] = estilo
            datos["idioma_origen"] = idioma
            # Forzar duracion_s=4 en el bloque hook
            for b in datos.get("bloques", []):
                if b.get("tipo") == "hook":
                    b["duracion_s"] = 4
                if "ids_utensilios_en_escena" in b and "ids_utensilios" not in b:
                    b["ids_utensilios"] = b.pop("ids_utensilios_en_escena")
            esqueleto = EsqueletoGuion.model_validate(datos)
        except Exception as exc:
            raise SupervisorError("ERR_JSON_SCHEMA", f"L2: {exc}") from exc

        self.sup.checkpoint({"l2_esqueleto": json.loads(texto)}, etapa="L2")
        log.info("L2 ok | pp=%s tg=%s", metricas.get("prompt_eval_count"), metricas.get("eval_count"))
        return esqueleto

    # ------------------------------------------------------------------
    # L3a: personajes y utilería
    # ------------------------------------------------------------------

    def etapa_l3a(
        self,
        esqueleto: EsqueletoGuion,
        contexto_rag: str = "",
    ) -> tuple[list[PersonajeEsqueleto], list[UtensilioObjeto]]:
        self.sup.check("L3a")

        # Schema plano (sin $defs) -- Ollama 0.6.x no soporta schemas con referencias
        schema_l3a = {
            "type": "object",
            "properties": {
                "personajes": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id_personaje":   {"type": "string"},
                            "nombre_en":      {"type": "string"},
                            "descripcion_en": {"type": "string"},
                            "es_recurrente":  {"type": "boolean"},
                        },
                        "required": ["id_personaje","nombre_en","descripcion_en"],
                    }
                },
                "utensilios": {
                    "type": "array",
                    "maxItems": 6,
                    "items": {
                        "type": "object",
                        "properties": {
                            "id_utensilio":   {"type": "string"},
                            "nombre_en":      {"type": "string"},
                            "descripcion_en": {"type": "string"},
                        },
                        "required": ["id_utensilio","nombre_en","descripcion_en"],
                    }
                },
            },
            "required": ["personajes","utensilios"],
        }

        msgs = _prompt_l3a(esqueleto, contexto_rag)
        texto, metricas = llamar(msgs, schema=schema_l3a, etiqueta="L3a")

        def _truncar_personaje(p: dict) -> dict:
            """Trunca campos de texto que el modelo suele generar demasiado largos."""
            for campo, limite in [
                ("descripcion_en", 500),
                ("descripcion_es", 500),
                ("rasgos_vestuario_en", 200),
                ("rasgos_vestuario_es", 200),
                ("prompt_negativo_en", 250),
                ("nombre_en", 60),
                ("nombre_es", 60),
            ]:
                if isinstance(p.get(campo), str) and len(p[campo]) > limite:
                    p[campo] = p[campo][:limite]
            return p

        def _truncar_utensilio(u: dict) -> dict:
            for campo, limite in [("nombre_en", 80), ("descripcion_en", 200)]:
                if isinstance(u.get(campo), str) and len(u[campo]) > limite:
                    u[campo] = u[campo][:limite]
            return u

        try:
            datos = json.loads(texto)
            personajes = [PersonajeEsqueleto(**_truncar_personaje(p)) for p in datos.get("personajes", [])]
            utensilios = [UtensilioObjeto(**_truncar_utensilio(u)) for u in datos.get("utensilios", [])]
        except Exception as exc:
            raise SupervisorError("ERR_JSON_SCHEMA", f"L3a: {exc}") from exc

        self.sup.checkpoint({
            "l3a_personajes": [p.model_dump() for p in personajes],
            "l3a_utensilios": [u.model_dump() for u in utensilios],
        }, etapa="L3a")
        log.info("L3a ok | %d personajes, %d utensilios", len(personajes), len(utensilios))
        return personajes, utensilios

    # ------------------------------------------------------------------
    # L3c: confirmación post-edición
    # ------------------------------------------------------------------

    def etapa_l3c(
        self,
        personaje: PersonajeEsqueleto,
        nota_humana: Optional[str] = None,
    ) -> ConfirmacionPersonaje:
        self.sup.check("L3c")
        msgs = _prompt_l3c(personaje, nota_humana)
        texto, _ = llamar(
            msgs,
            schema=_schema_simple({
                "descripcion_en": {"type": "string"},
                "nota": {"type": ["string", "null"]},
            }),
            pydantic_model=ConfirmacionPersonaje,
            etiqueta="L3c",
        )
        try:
            conf = ConfirmacionPersonaje(
                id_personaje=personaje.id_personaje,
                **json.loads(texto),
            )
        except Exception as exc:
            raise SupervisorError("ERR_JSON_SCHEMA", f"L3c: {exc}") from exc

        log.info("L3c ok | %s", personaje.id_personaje)
        return conf

    # ------------------------------------------------------------------
    # L6: anti-clonación del guion ensamblado
    # ------------------------------------------------------------------

    def etapa_l6(
        self,
        guion_completo: str,
        guiones_rag: Optional[list[str]] = None,
    ) -> dict[str, float]:
        self.sup.check("L6")
        refs = list(self.referencias)
        if guiones_rag:
            refs.extend(guiones_rag)

        metricas = verificar_anticlone(guion_completo, refs, etiqueta="L6")
        self.sup.checkpoint({"l6_anticlone": metricas}, etapa="L6")
        log.info("L6 ok | jaccard=%.3f coseno=%.3f",
                 metricas["max_jaccard"], metricas["max_coseno"])
        return metricas

    # ------------------------------------------------------------------
    # L7a: títulos y portada
    # ------------------------------------------------------------------

    def etapa_l7a(
        self,
        guion_completo: str,
        tesis: str,
        idioma: str = "es-419",
    ) -> ResultadoTitulos:
        self.sup.check("L7a")
        msgs = _prompt_l7a(guion_completo, tesis, idioma)
        texto, metricas = llamar(
            msgs,
            schema=SCHEMA_TITULOS,
            pydantic_model=ResultadoTitulos,
            etiqueta="L7a",
        )
        try:
            datos = json.loads(texto)
            for campo in ("titulo_1", "titulo_2", "titulo_3"):
                if isinstance(datos.get(campo), str) and len(datos[campo]) > 150:
                    datos[campo] = datos[campo][:150]
            if isinstance(datos.get("descripcion_portada"), str) and len(datos["descripcion_portada"]) > 500:
                datos["descripcion_portada"] = datos["descripcion_portada"][:500]
            titulos = ResultadoTitulos.model_validate(datos)
        except Exception as exc:
            raise SupervisorError("ERR_JSON_SCHEMA", f"L7a: {exc}") from exc

        self.sup.checkpoint({"l7a_titulos": datos}, etapa="L7a")
        log.info("L7a ok | %s", titulos.titulo_1[:40])
        return titulos
