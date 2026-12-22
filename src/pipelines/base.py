"""
Base classes para pipelines refactorizados.
Fase 5 - A5: Template Method Pattern para eliminar duplicación.

Classes:
    - StepResult: Resultado de un paso
    - BaseStep: Paso individual con validación, ejecución, checkpoints
    - BasePipeline: Pipeline completo con orquestación de pasos
"""
from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from constants import get_checkpoints_dir
from logging_config import get_logger


@dataclass
class StepResult:
    """
    Resultado de la ejecución de un paso del pipeline.
    
    Attributes:
        success: True si el paso se ejecutó correctamente
        data: Datos resultantes del paso (None si falló)
        error: Mensaje de error (None si success=True)
        checkpoints: Lista de rutas de checkpoints guardados
        metrics: Métricas de ejecución (tokens, latencia, etc.)
    
    Example:
        >>> result = StepResult(
        ...     success=True,
        ...     data={"ficha": {...}},
        ...     checkpoints=["path/to/checkpoint.json"]
        ... )
    """
    success: bool
    data: Optional[dict[str, Any]] = None
    error: Optional[str] = None
    checkpoints: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)


class BaseStep(ABC):
    """
    Paso individual en un pipeline.
    
    Template Method Pattern: define estructura común de un paso:
    1. validate_input() - Verificar que inputs están completos
    2. execute() - Ejecutar lógica del paso
    3. save_checkpoint() / load_checkpoint() - Persistencia automática
    
    Attributes:
        step_id: Identificador único del paso
        session_id: ID de sesión para checkpoints
        logger: Logger estructurado con contexto del paso
    
    Example:
        >>> class ExpandirIdeaStep(BaseStep):
        ...     def validate_input(self, proyecto):
        ...         return bool(proyecto.get("idea"))
        ...     
        ...     def execute(self, proyecto):
        ...         # Lógica del paso
        ...         return StepResult(success=True, data={...})
    """
    
    def __init__(self, step_id: str, session_id: str):
        """
        Inicializa el paso.
        
        Args:
            step_id: Identificador del paso (ej: "expandir_idea")
            session_id: ID de sesión para checkpoints
        """
        self.step_id = step_id
        self.session_id = session_id
        self.logger = get_logger(f"pipeline.{step_id}")
        self._start_time: Optional[float] = None
    
    @abstractmethod
    def validate_input(self, proyecto: dict[str, Any]) -> bool:
        """
        Valida que los inputs requeridos están presentes y correctos.
        
        Args:
            proyecto: Diccionario con estado actual del proyecto
        
        Returns:
            True si inputs son válidos, False en caso contrario
        
        Example:
            >>> def validate_input(self, proyecto):
            ...     return bool(proyecto.get("idea")) and bool(proyecto.get("estilo_id"))
        """
        pass
    
    @abstractmethod
    def execute(self, proyecto: dict[str, Any]) -> StepResult:
        """
        Ejecuta la lógica principal del paso.
        
        Args:
            proyecto: Diccionario con estado actual del proyecto
        
        Returns:
            StepResult con success=True/False y datos resultantes
        
        Example:
            >>> def execute(self, proyecto):
            ...     try:
            ...         # Lógica del paso
            ...         result_data = ...
            ...         checkpoint = self.save_checkpoint(result_data)
            ...         return StepResult(
            ...             success=True,
            ...             data=result_data,
            ...             checkpoints=[str(checkpoint)]
            ...         )
            ...     except Exception as e:
            ...         return StepResult(success=False, error=str(e))
        """
        pass
    
    def save_checkpoint(self, data: dict[str, Any], suffix: str = "") -> Path:
        """
        Guarda checkpoint con nombre consistente.
        
        Args:
            data: Datos a guardar en el checkpoint
            suffix: Sufijo opcional para el nombre del archivo
        
        Returns:
            Path al archivo de checkpoint guardado
        
        Example:
            >>> checkpoint = self.save_checkpoint({"ficha": {...}}, suffix="v1")
            >>> # Guarda en: checkpoints/{session_id}_expandir_idea_v1.json
        """
        filename = f"{self.session_id}_{self.step_id}"
        if suffix:
            filename += f"_{suffix}"
        filename += ".json"
        
        checkpoint_path = get_checkpoints_dir() / filename
        checkpoint_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        
        self.logger.info(
            "checkpoint_saved",
            step=self.step_id,
            path=str(checkpoint_path),
            size_bytes=checkpoint_path.stat().st_size
        )
        
        return checkpoint_path
    
    def load_checkpoint(self, suffix: str = "") -> Optional[dict[str, Any]]:
        """
        Carga checkpoint si existe.
        
        Args:
            suffix: Sufijo opcional del archivo a cargar
        
        Returns:
            Diccionario con datos del checkpoint, o None si no existe
        
        Example:
            >>> cached = self.load_checkpoint(suffix="v1")
            >>> if cached:
            ...     return StepResult(success=True, data=cached)
        """
        filename = f"{self.session_id}_{self.step_id}"
        if suffix:
            filename += f"_{suffix}"
        filename += ".json"
        
        checkpoint_path = get_checkpoints_dir() / filename
        
        if not checkpoint_path.exists():
            self.logger.debug("checkpoint_not_found", path=str(checkpoint_path))
            return None
        
        try:
            data = json.loads(checkpoint_path.read_text(encoding="utf-8"))
            self.logger.info("checkpoint_loaded", path=str(checkpoint_path))
            return data
        except Exception as e:
            self.logger.warning(
                "checkpoint_load_failed",
                path=str(checkpoint_path),
                error=str(e)
            )
            return None
    
    def _measure_start(self) -> None:
        """Inicia medición de tiempo del paso."""
        self._start_time = time.time()
    
    def _measure_end(self) -> float:
        """
        Finaliza medición de tiempo del paso.
        
        Returns:
            Duración en milisegundos
        """
        if self._start_time is None:
            return 0.0
        duration_ms = (time.time() - self._start_time) * 1000
        self._start_time = None
        return duration_ms


class BasePipeline(ABC):
    """
    Pipeline base con orquestación de pasos y gestión de checkpoints.
    
    Template Method Pattern: define flujo de ejecución común:
    1. define_steps() - Configurar pasos según modo/proyecto
    2. run() - Ejecutar todos los pasos en orden
    3. Logs estructurados automáticos
    4. Manejo de errores consistente
    
    Attributes:
        session_id: ID de sesión para checkpoints
        proyecto: Estado actual del proyecto
        steps: Lista de pasos a ejecutar
        logger: Logger estructurado con contexto del pipeline
    
    Example:
        >>> class HistoriaPipeline(BasePipeline):
        ...     def define_steps(self):
        ...         return [
        ...             ExpandirIdeaStep(self.session_id),
        ...             GenerarVersionesStep(self.session_id),
        ...         ]
        ... 
        >>> pipeline = HistoriaPipeline(session_id="abc123", proyecto={...})
        >>> resultado = pipeline.run()
    """
    
    def __init__(self, session_id: str, proyecto: dict[str, Any]):
        """
        Inicializa el pipeline.
        
        Args:
            session_id: ID de sesión para checkpoints
            proyecto: Estado inicial del proyecto
        """
        self.session_id = session_id
        self.proyecto = proyecto
        self.steps: list[BaseStep] = []
        self.logger = get_logger(f"pipeline.{self.__class__.__name__}")
        self._start_time: Optional[float] = None
    
    @abstractmethod
    def define_steps(self) -> list[BaseStep]:
        """
        Define los pasos del pipeline según modo/configuración.
        
        Returns:
            Lista de BaseStep a ejecutar en orden
        
        Example:
            >>> def define_steps(self):
            ...     modo = self.proyecto.get("modo")
            ...     if modo == "nueva_historia":
            ...         return [ExpandirIdeaStep(...), GenerarVersionesStep(...)]
            ...     elif modo == "remake":
            ...         return [ExtraerReferenciaStep(...), GenerarRemakeStep(...)]
        """
        pass
    
    def run(self) -> dict[str, Any]:
        """
        Ejecuta el pipeline completo.
        
        Returns:
            Diccionario con estado final del proyecto
        
        Raises:
            ValueError: Si validación de inputs falla
            RuntimeError: Si algún paso falla
        
        Example:
            >>> pipeline = HistoriaPipeline(session_id="abc123", proyecto={...})
            >>> resultado = pipeline.run()
            >>> print(resultado["ficha"])
        """
        self._start_time = time.time()
        self.steps = self.define_steps()
        results = {}
        
        self.logger.info(
            "pipeline_started",
            pipeline=self.__class__.__name__,
            session_id=self.session_id,
            total_steps=len(self.steps)
        )
        
        for idx, step in enumerate(self.steps, 1):
            self.logger.info(
                "step_started",
                step=step.step_id,
                progress=f"{idx}/{len(self.steps)}"
            )
            
            step._measure_start()
            
            # Validar inputs
            try:
                is_valid = step.validate_input(self.proyecto)
            except Exception as e:
                self.logger.error(
                    "step_validation_error",
                    step=step.step_id,
                    error=str(e),
                    exc_info=True
                )
                raise ValueError(
                    f"Error validando paso {step.step_id}: {e}"
                ) from e
            
            if not is_valid:
                self.logger.error(
                    "step_validation_failed",
                    step=step.step_id,
                    proyecto_keys=list(self.proyecto.keys())
                )
                raise ValueError(
                    f"Validación falló para paso {step.step_id}. "
                    f"Revisa que los inputs requeridos están presentes."
                )
            
            # Ejecutar
            try:
                result = step.execute(self.proyecto)
            except Exception as e:
                step_duration = step._measure_end()
                self.logger.error(
                    "step_execution_error",
                    step=step.step_id,
                    duration_ms=step_duration,
                    error=str(e),
                    exc_info=True
                )
                raise RuntimeError(
                    f"Error ejecutando paso {step.step_id}: {e}"
                ) from e
            
            step_duration = step._measure_end()
            results[step.step_id] = result
            
            if not result.success:
                self.logger.error(
                    "step_failed",
                    step=step.step_id,
                    duration_ms=step_duration,
                    error=result.error
                )
                raise RuntimeError(
                    f"Paso {step.step_id} falló: {result.error}"
                )
            
            # Actualizar proyecto con resultado
            if result.data:
                self.proyecto.update(result.data)
            
            self.logger.info(
                "step_completed",
                step=step.step_id,
                duration_ms=step_duration,
                checkpoints=result.checkpoints,
                metrics=result.metrics
            )
        
        pipeline_duration = (time.time() - self._start_time) * 1000
        
        self.logger.info(
            "pipeline_completed",
            pipeline=self.__class__.__name__,
            total_steps=len(self.steps),
            duration_ms=pipeline_duration,
            session_id=self.session_id
        )
        
        return self.proyecto
