"""
Módulo de pipelines refactorizados.
Fase 5 - A5: Eliminar código duplicado en flujos.

Exports:
    - BasePipeline: Clase base para todos los pipelines
    - BaseStep: Clase base para pasos individuales
    - StepResult: Resultado de ejecución de un paso
"""
from .base import BasePipeline, BaseStep, StepResult

__all__ = ["BasePipeline", "BaseStep", "StepResult"]
