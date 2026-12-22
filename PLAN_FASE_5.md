# 🎯 PLAN FASE 5 - Refactorización de Pipelines

**Proyecto:** ProyectoTikTok (TikTok AI Kit)  
**Fecha:** 2024-12-21  
**Base:** Fases 1-4 completadas  
**Objetivo:** Eliminar código duplicado en pipelines y flujos de generación

---

## 📋 PROBLEMA A RESOLVER

### A5: Código Duplicado en Pipelines

**Archivos afectados:**
- `src/historia.py` - Lógica de flujos (nueva_historia, remake, segunda_parte)
- `src/pasos_llm.py` - Pasos LLM individuales
- `src/produccion.py` - Pipeline de producción (escenas → video)
- `src/pipeline_utils.py` - Utilidades compartidas
- `src/main.py` - CLI/worker para procesamiento

**Duplicación identificada:**

#### 1. Validación de pasos
```python
# Se repite en múltiples lugares
if paso_id == "inicio":
    modo = proyecto.get("modo")
    if modo not in MODOS_INFO:
        return False
    if modo in ("remake", "segunda_parte"):
        return bool(proyecto.get("video_referencia"))
    return True
```

#### 2. Checkpoint/guardado
```python
# Patrón repetido en historia.py, pasos_llm.py, produccion.py
checkpoint_path = get_checkpoints_dir() / f"{session_id}_{paso}.json"
checkpoint_path.write_text(json.dumps(data), encoding="utf-8")
```

#### 3. Llamadas LLM con reintentos
```python
# Repetido en múltiples funciones
for intento in range(3):
    try:
        response = call(step_name, request, ...)
        break
    except Exception as e:
        if intento == 2:
            raise
        time.sleep(1)
```

#### 4. Parseo y validación de respuestas
```python
# Repetido para cada tipo de ficha
try:
    ficha = FichaMaestraGemini.model_validate(data)
except ValidationError as e:
    # Manejar error...
```

---

## 🎯 SOLUCIÓN: ARQUITECTURA BASE CLASS

### Opción Elegida: **Pipeline Base Class + Template Method Pattern**

**Ventajas:**
- Elimina 60-70% de código duplicado
- Mantiene flexibilidad para casos especiales
- Fácil agregar nuevos pasos
- Testing más simple (mock base class)

**Desventajas:**
- Requiere refactor moderado (1-2 días)
- Introduce abstracción (curva de aprendizaje)

### Alternativas Consideradas

#### Opción B: Funciones Compartidas
**Ventajas:** Cambio mínimo  
**Desventajas:** Duplicación parcial persiste, 20+ funciones helper

#### Opción C: Strategy Pattern
**Ventajas:** Más flexible  
**Desventajas:** Complejidad innecesaria para este caso

---

## 🏗️ DISEÑO DE SOLUCIÓN

### Nueva Estructura

```
src/
├── pipelines/
│   ├── __init__.py
│   ├── base.py              # BasePipeline, BaseStep
│   ├── historia_pipeline.py  # Historia workflow
│   ├── produccion_pipeline.py # Producción workflow
│   └── validators.py         # Validadores reutilizables
├── historia.py              # LEGACY (mantener temporalmente)
├── pasos_llm.py             # LEGACY
└── produccion.py            # LEGACY
```

### Clase Base: `BasePipeline`

```python
# src/pipelines/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional
from pathlib import Path

@dataclass
class StepResult:
    """Resultado de un paso del pipeline."""
    success: bool
    data: Optional[dict[str, Any]]
    error: Optional[str] = None
    checkpoints: list[str] = None


class BaseStep(ABC):
    """Paso individual en un pipeline."""
    
    def __init__(self, step_id: str, session_id: str):
        self.step_id = step_id
        self.session_id = session_id
        self.logger = get_logger(f"pipeline.{step_id}")
    
    @abstractmethod
    def validate_input(self, proyecto: dict) -> bool:
        """Valida que inputs están completos."""
        pass
    
    @abstractmethod
    def execute(self, proyecto: dict) -> StepResult:
        """Ejecuta el paso."""
        pass
    
    def save_checkpoint(self, data: dict, suffix: str = "") -> Path:
        """Guarda checkpoint con nombre consistente."""
        from constants import get_checkpoints_dir
        import json
        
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
            path=str(checkpoint_path)
        )
        
        return checkpoint_path
    
    def load_checkpoint(self, suffix: str = "") -> Optional[dict]:
        """Carga checkpoint si existe."""
        from constants import get_checkpoints_dir
        import json
        
        filename = f"{self.session_id}_{self.step_id}"
        if suffix:
            filename += f"_{suffix}"
        filename += ".json"
        
        checkpoint_path = get_checkpoints_dir() / filename
        
        if not checkpoint_path.exists():
            return None
        
        return json.loads(checkpoint_path.read_text(encoding="utf-8"))


class BasePipeline(ABC):
    """Pipeline base con gestión de checkpoints y logs."""
    
    def __init__(self, session_id: str, proyecto: dict):
        self.session_id = session_id
        self.proyecto = proyecto
        self.steps: list[BaseStep] = []
        self.logger = get_logger(f"pipeline.{self.__class__.__name__}")
    
    @abstractmethod
    def define_steps(self) -> list[BaseStep]:
        """Define los pasos del pipeline."""
        pass
    
    def run(self) -> dict[str, Any]:
        """Ejecuta el pipeline completo."""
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
            
            # Validar inputs
            if not step.validate_input(self.proyecto):
                self.logger.error(
                    "step_validation_failed",
                    step=step.step_id
                )
                raise ValueError(f"Validación falló para paso {step.step_id}")
            
            # Ejecutar
            result = step.execute(self.proyecto)
            results[step.step_id] = result
            
            if not result.success:
                self.logger.error(
                    "step_failed",
                    step=step.step_id,
                    error=result.error
                )
                raise RuntimeError(f"Paso {step.step_id} falló: {result.error}")
            
            # Actualizar proyecto con resultado
            if result.data:
                self.proyecto.update(result.data)
            
            self.logger.info(
                "step_completed",
                step=step.step_id,
                checkpoints=result.checkpoints
            )
        
        self.logger.info(
            "pipeline_completed",
            pipeline=self.__class__.__name__,
            total_steps=len(self.steps)
        )
        
        return self.proyecto
```

### Ejemplo de Uso: Historia Pipeline

```python
# src/pipelines/historia_pipeline.py
from .base import BasePipeline, BaseStep, StepResult
from llm.orchestrator import call
from llm.types import LLMRequest


class ExpandirIdeaStep(BaseStep):
    """Paso: Expandir idea a ficha."""
    
    def __init__(self, session_id: str):
        super().__init__("expandir_idea", session_id)
    
    def validate_input(self, proyecto: dict) -> bool:
        """Requiere idea y estilo."""
        return bool(proyecto.get("idea")) and bool(proyecto.get("estilo_id"))
    
    def execute(self, proyecto: dict) -> StepResult:
        """Llama LLM para expandir idea."""
        try:
            # Cargar checkpoint si existe
            cached = self.load_checkpoint()
            if cached:
                self.logger.info("using_cached_result")
                return StepResult(success=True, data=cached)
            
            # Construir request
            request = LLMRequest(
                prompt=self._build_prompt(proyecto),
                response_schema={"type": "object", ...},
                max_tokens=2000
            )
            
            # Llamar LLM
            response = call(self.step_id, request)
            
            # Validar respuesta
            ficha = FichaMaestraGemini.model_validate(response.parsed_json)
            
            # Guardar checkpoint
            checkpoint = self.save_checkpoint({"ficha": ficha.model_dump()})
            
            return StepResult(
                success=True,
                data={"ficha": ficha.model_dump()},
                checkpoints=[str(checkpoint)]
            )
            
        except Exception as e:
            self.logger.error(
                "execution_failed",
                error=str(e),
                exc_info=True
            )
            return StepResult(success=False, data=None, error=str(e))
    
    def _build_prompt(self, proyecto: dict) -> str:
        """Construye prompt para LLM."""
        # ... lógica de prompt
        pass


class HistoriaPipeline(BasePipeline):
    """Pipeline completo para generar historia."""
    
    def define_steps(self) -> list[BaseStep]:
        modo = self.proyecto.get("modo")
        
        if modo == "nueva_historia":
            return [
                ExpandirIdeaStep(self.session_id),
                GenerarVersionesStep(self.session_id),
                # ... más pasos
            ]
        elif modo == "remake":
            return [
                ExtraerFichaReferenciaStep(self.session_id),
                GenerarRemakeStep(self.session_id),
                # ... más pasos
            ]
        # ... otros modos
```

---

## 📊 ESTIMACIÓN DE ESFUERZO

| Tarea | Tiempo | Complejidad |
|-------|--------|-------------|
| Diseñar base classes | 2h | Media |
| Implementar `BasePipeline` y `BaseStep` | 3h | Media |
| Refactor `historia.py` → `historia_pipeline.py` | 4h | Alta |
| Refactor `pasos_llm.py` → integrar en steps | 3h | Media |
| Refactor `produccion.py` → `produccion_pipeline.py` | 3h | Media |
| Tests unitarios para base classes | 2h | Media |
| Tests de integración pipelines | 2h | Media |
| Actualizar `app_v2.py` para usar nuevos pipelines | 2h | Media |
| Documentación (`docs/PIPELINES.md`) | 1h | Baja |
| **TOTAL** | **22h (~3 días)** | - |

---

## ✅ CHECKLIST DE IMPLEMENTACIÓN

### Día 1: Fundaciones (8h)
- [ ] Crear `src/pipelines/__init__.py`
- [ ] Implementar `src/pipelines/base.py` (BasePipeline, BaseStep, StepResult)
- [ ] Implementar `src/pipelines/validators.py` (validadores reutilizables)
- [ ] Tests unitarios para base classes
- [ ] Commit: "feat(pipelines): base classes para refactor"

### Día 2: Historia Pipeline (8h)
- [ ] Crear `src/pipelines/historia_pipeline.py`
- [ ] Migrar pasos de `historia.py` a steps individuales
- [ ] Implementar `HistoriaPipeline` con 3 modos
- [ ] Tests de integración para historia pipeline
- [ ] Commit: "refactor(pipelines): migrar historia.py a pipeline base"

### Día 3: Producción + Integración (6h)
- [ ] Crear `src/pipelines/produccion_pipeline.py`
- [ ] Migrar pasos de `produccion.py` a steps
- [ ] Actualizar `app_v2.py` para usar nuevos pipelines
- [ ] Tests end-to-end
- [ ] Crear `docs/PIPELINES.md` con guía
- [ ] Commit: "refactor(pipelines): completar migración"
- [ ] Mergear a master

---

## 🎯 RESULTADO ESPERADO

### Antes (Código Duplicado)
```python
# historia.py - 500 líneas
def generar_nueva_historia(...):
    # Validación manual
    if not proyecto.get("idea"):
        return None
    
    # Checkpoint manual
    checkpoint_path = ...
    checkpoint_path.write_text(...)
    
    # Llamada LLM manual
    try:
        response = call(...)
    except Exception:
        # Reintentos manuales
        ...

# pasos_llm.py - 400 líneas
def expandir_idea(...):
    # Misma validación
    if not proyecto.get("idea"):
        return None
    
    # Mismo checkpoint
    checkpoint_path = ...
    
    # Misma llamada
    try:
        response = call(...)
    except:
        ...
```

### Después (DRY)
```python
# pipelines/historia_pipeline.py - 200 líneas
class ExpandirIdeaStep(BaseStep):
    def validate_input(self, proyecto):
        return bool(proyecto.get("idea"))
    
    def execute(self, proyecto):
        # Checkpoint automático en base class
        # Logs automáticos
        # Reintentos en base class
        response = call(...)
        return StepResult(success=True, data=...)
```

**Reducción:** ~60% menos código, 100% reutilizable

---

## 🔄 ESTRATEGIA DE MIGRACIÓN

### Sin Breaking Changes

1. **Mantener archivos legacy temporalmente**
   - `historia.py` → deprecar pero no eliminar
   - `pasos_llm.py` → deprecar pero no eliminar
   - Agregar deprecation warnings

2. **Feature flag para habilitar nuevos pipelines**
   ```python
   # .env
   USE_NEW_PIPELINES=1  # Default: 0 (legacy)
   ```

3. **Migración gradual**
   - Semana 1: Pipeline de nueva_historia
   - Semana 2: Pipeline de remake
   - Semana 3: Pipeline de segunda_parte
   - Semana 4: Pipeline de producción

4. **Eliminar legacy después de 1 release estable**

---

## 📚 REFERENCIAS

- [Template Method Pattern](https://refactoring.guru/design-patterns/template-method)
- [DRY Principle](https://en.wikipedia.org/wiki/Don%27t_repeat_yourself)
- [Pipeline Pattern](https://martinfowler.com/articles/collection-pipeline/)

---

**Generado:** 2024-12-21  
**Responsable:** Kiro (AI Agent)  
**Referencias:**
- `ESTADO_PROYECTO.md` - Auditoría inicial
- `PLAN_FASE_4.md` - Fase anterior
