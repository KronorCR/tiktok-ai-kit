"""
Motor híbrido de sugerencias de optimización.
Combina reglas automáticas + análisis LLM + aprendizaje continuo.
"""
from dataclasses import dataclass
from typing import Literal, Optional
import json
from datetime import datetime, timedelta
from src.db_cloud import get_conn as get_db_connection
from src.llm import orchestrator
from src.llm.types import LLMRequest
from src.llm.config import CHAINS

@dataclass
class Suggestion:
    id: Optional[int]
    text: str
    reasoning: str
    impact: str
    priority: Literal['high', 'medium', 'low']
    source: Literal['rule', 'llm']
    confidence: float  # 0.0-1.0
    code_change: Optional[str] = None  # Código Python para aplicar
    rule_id: Optional[int] = None

class SuggestionEngine:
    def __init__(self):
        self.db = get_db_connection()
        self.rules = self._load_rules()
    
    def _load_rules(self):
        """Carga reglas desde DB"""
        return self.db.execute("""
            SELECT * FROM suggestion_rules 
            WHERE enabled = 1 
            ORDER BY confidence DESC, times_applied DESC
        """).fetchall()
    
    def generar_sugerencias(self, metrics: dict) -> list[Suggestion]:
        """
        Pipeline completo de sugerencias:
        1. Reglas built-in (instantáneas)
        2. Reglas aprendidas (desde DB)
        3. Trigger LLM si necesario
        4. Extraer nuevos patrones
        """
        suggestions = []
        
        # === REGLAS BUILT-IN ===
        suggestions.extend(self._rule_reorder_primary(metrics))
        suggestions.extend(self._rule_high_error_rate(metrics))
        suggestions.extend(self._rule_slow_latency(metrics))
        suggestions.extend(self._rule_token_waste(metrics))
        suggestions.extend(self._rule_unused_fallback(metrics))
        
        # === REGLAS APRENDIDAS ===
        for rule in self.rules:
            try:
                if self._eval_condition(json.loads(rule['condition']), metrics):
                    suggestions.append(self._apply_rule(rule, metrics))
            except Exception as e:
                print(f"[WARN] Error evaluando regla {rule['id']}: {e}")
        
        # === TRIGGER LLM ===
        if self._should_trigger_llm(metrics, suggestions):
            llm_suggestions = self._call_llm_analyst(metrics, suggestions)
            suggestions.extend(llm_suggestions)
            self._extract_patterns(llm_suggestions, metrics)
        
        # Ordenar por prioridad + confianza
        return sorted(
            suggestions, 
            key=lambda s: (
                {'high': 3, 'medium': 2, 'low': 1}[s.priority],
                s.confidence
            ),
            reverse=True
        )
    
    # ============ REGLAS BUILT-IN ============
    
    def _rule_reorder_primary(self, m: dict) -> list[Suggestion]:
        """Si un paso usa fallback >70%, reordenar cadena"""
        suggestions = []
        
        # Agrupar métricas por paso
        step_usage = {}
        for step in m['by_step']:
            step_name = step['step_name']
            if step_name not in step_usage:
                step_usage[step_name] = {}
            step_usage[step_name][step['most_used_provider']] = step['calls']
        
        for step_name, providers in step_usage.items():
            total_calls = sum(providers.values())
            if total_calls == 0:
                continue
                
            primary = CHAINS.get(step_name, [])[0] if step_name in CHAINS else None
            
            if not primary:
                continue
            
            most_used = max(providers.items(), key=lambda x: x[1])
            most_used_provider, most_used_calls = most_used
            usage_pct = (most_used_calls / total_calls) * 100
            
            if most_used_provider != primary and usage_pct > 70:
                current_chain = CHAINS[step_name]
                new_chain = [most_used_provider] + [p for p in current_chain if p != most_used_provider]
                
                suggestions.append(Suggestion(
                    id=None,
                    text=f"Reordenar cadena de '{step_name}'",
                    reasoning=f"{most_used_provider} se usa {usage_pct:.0f}% del tiempo, "
                               f"pero la cadena empieza con {primary}",
                    impact=f"~{int((100 - usage_pct) * 2)}ms menos latencia promedio",
                    priority='high',
                    source='rule',
                    confidence=0.95,
                    code_change=f'CHAINS["{step_name}"] = {new_chain}'
                ))
        
        return suggestions
    
    def _rule_high_error_rate(self, m: dict) -> list[Suggestion]:
        """Si un provider falla >15%, moverlo al final"""
        suggestions = []
        
        for prov in m['by_provider']:
            error_rate = 1 - prov['success_rate']
            
            if error_rate > 0.15:
                suggestions.append(Suggestion(
                    id=None,
                    text=f"Mover '{prov['provider']}' al final de cadenas",
                    reasoning=f"Tiene {error_rate*100:.1f}% de errores (límite: 15%)",
                    impact=f"+{int(error_rate*100)}% de éxito global",
                    priority='high',
                    source='rule',
                    confidence=0.90,
                    code_change=f"# Revisar CHAINS y mover '{prov['provider']}' a posición final"
                ))
        
        return suggestions
    
    def _rule_slow_latency(self, m: dict) -> list[Suggestion]:
        """Si un provider es >2x más lento que promedio"""
        suggestions = []
        
        if not m['by_provider']:
            return suggestions
            
        avg_latency = sum(p['avg_latency_ms'] for p in m['by_provider']) / len(m['by_provider'])
        
        for prov in m['by_provider']:
            if prov['avg_latency_ms'] > avg_latency * 2:
                suggestions.append(Suggestion(
                    id=None,
                    text=f"'{prov['provider']}' es 2x más lento",
                    reasoning=f"{prov['avg_latency_ms']:.0f}ms vs {avg_latency:.0f}ms promedio",
                    impact="Considerar solo para pasos no críticos",
                    priority='medium',
                    source='rule',
                    confidence=0.85
                ))
        
        return suggestions
    
    def _rule_token_waste(self, m: dict) -> list[Suggestion]:
        """Si un paso consume >5K tokens, revisar prompt"""
        suggestions = []
        
        step_tokens = {}
        for step in m['by_step']:
            step_name = step['step_name']
            if step_name not in step_tokens:
                step_tokens[step_name] = 0
            step_tokens[step_name] += step['tokens']
        
        for step_name, total_tokens in step_tokens.items():
            # Calcular promedio por llamada
            step_calls = sum(s['calls'] for s in m['by_step'] if s['step_name'] == step_name)
            avg_tokens = total_tokens / step_calls if step_calls > 0 else 0
            
            if avg_tokens > 5000:
                suggestions.append(Suggestion(
                    id=None,
                    text=f"'{step_name}' usa {int(avg_tokens)} tokens/llamada",
                    reasoning="Pasos >5K tokens pueden optimizarse reduciendo prompt o contexto",
                    impact=f"~{int((avg_tokens - 5000) * 0.3)} tokens ahorrados/llamada",
                    priority='low',
                    source='rule',
                    confidence=0.70
                ))
        
        return suggestions
    
    def _rule_unused_fallback(self, m: dict) -> list[Suggestion]:
        """Si fallback nunca se usa (primario >98% éxito), removerlo"""
        suggestions = []
        
        # Agrupar por paso y provider
        step_provider_success = {}
        for step in m['by_step']:
            step_name = step['step_name']
            provider = step['most_used_provider']
            
            if step_name not in step_provider_success:
                step_provider_success[step_name] = {}
            
            # Calcular success rate aproximado
            # (Simplificado: asumir que most_used es el primario)
            step_provider_success[step_name][provider] = step.get('calls', 0)
        
        for step_name, providers in step_provider_success.items():
            total_calls = sum(providers.values())
            if total_calls == 0:
                continue
                
            primary_provider = CHAINS.get(step_name, [])[0] if step_name in CHAINS else None
            if not primary_provider:
                continue
            
            primary_calls = providers.get(primary_provider, 0)
            primary_usage = (primary_calls / total_calls) * 100
            
            if primary_usage > 98:
                chain_length = len(CHAINS.get(step_name, []))
                if chain_length > 1:
                    suggestions.append(Suggestion(
                        id=None,
                        text=f"Fallback en '{step_name}' nunca se usa",
                        reasoning=f"{primary_provider} tiene {primary_usage:.1f}% de uso (cadena: {chain_length} providers)",
                        impact="Simplificar cadena a solo primario reduce latencia en edge cases",
                        priority='low',
                        source='rule',
                        confidence=0.75,
                        code_change=f'CHAINS["{step_name}"] = ["{primary_provider}"]'
                    ))
        
        return suggestions
    
    # ============ TRIGGER LLM ============
    
    def _should_trigger_llm(self, metrics: dict, auto_suggestions: list) -> bool:
        """Decide si vale la pena llamar al LLM"""
        
        # 1. Alertas críticas
        if any(s.priority == 'high' for s in auto_suggestions):
            return True
        
        # 2. Scheduled: cada 7 días
        last_llm = self.db.execute("""
            SELECT MAX(created_at) as last_date FROM llm_suggestions
        """).fetchone()
        
        if last_llm and last_llm['last_date']:
            last_date = datetime.fromisoformat(last_llm['last_date'])
            if datetime.now() - last_date < timedelta(days=7):
                return False
        
        # 3. Reglas con baja confianza (<0.7)
        low_confidence = any(r['confidence'] < 0.7 for r in self.rules)
        if low_confidence:
            return True
        
        # Si no hay alertas y ya se analizó recientemente, skip
        return len(auto_suggestions) == 0
    
    def _call_llm_analyst(self, metrics: dict, auto_suggestions: list) -> list[Suggestion]:
        """Llama al LLM para análisis profundo"""
        
        prompt = f"""
Eres un experto en optimización de orquestadores LLM multi-provider.

## Métricas (últimos 30 días)
{json.dumps(metrics, indent=2, ensure_ascii=False)}

## Configuración actual
{json.dumps(CHAINS, indent=2, ensure_ascii=False)}

## Sugerencias automáticas ya generadas
{json.dumps([{'text': s.text, 'reasoning': s.reasoning} for s in auto_suggestions], indent=2, ensure_ascii=False)}

## Tarea
Analiza las métricas y genera 2-4 sugerencias ADICIONALES que las reglas automáticas NO detectaron.

Enfócate en:
1. Patrones complejos (ej: "desglose falla con gemini solo cuando tokens_in >4K")
2. Optimizaciones no obvias (ej: "títulos no necesita fallback")
3. Anomalías temporales (ej: "cohere lento los lunes")

Formato JSON:
{{
  "suggestions": [
    {{
      "text": "Acción concreta",
      "reasoning": "Por qué (con datos numéricos)",
      "impact": "Resultado esperado (con estimación)",
      "priority": "high|medium|low",
      "pattern": "Regla general extraíble (opcional, formato: 'Si [condición] entonces [acción]')"
    }}
  ]
}}
"""
        
        try:
            response = orchestrator.call(
                step_name="sugerir_optimizaciones",
                request=LLMRequest(
                    system="Eres un analizador experto de métricas LLM. Responde solo en JSON válido.",
                    prompt=prompt,
                    json_schema={
                        "type": "object",
                        "required": ["suggestions"],
                        "properties": {
                            "suggestions": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "required": ["text", "reasoning", "impact", "priority"],
                                    "properties": {
                                        "text": {"type": "string"},
                                        "reasoning": {"type": "string"},
                                        "impact": {"type": "string"},
                                        "priority": {"type": "string", "enum": ["high", "medium", "low"]},
                                        "pattern": {"type": "string"}
                                    }
                                }
                            }
                        }
                    },
                    temperature=0.3,
                    max_output_tokens=2000
                )
            )
            
            # Guardar en historial
            self.db.execute("""
                INSERT INTO llm_suggestions (created_at, trigger_reason, metrics_snapshot, suggestions)
                VALUES (?, ?, ?, ?)
            """, (
                datetime.now().isoformat(),
                "auto_trigger",
                json.dumps(metrics, ensure_ascii=False),
                response.text
            ))
            self.db.commit()
            
            # Parsear respuesta
            llm_data = json.loads(response.text)
            suggestions = []
            
            for s in llm_data['suggestions']:
                suggestions.append(Suggestion(
                    id=None,
                    text=s['text'],
                    reasoning=s['reasoning'],
                    impact=s['impact'],
                    priority=s['priority'],
                    source='llm',
                    confidence=0.75  # Inicial
                ))
            
            return suggestions
            
        except Exception as e:
            print(f"[ERROR] Error al llamar LLM analista: {e}")
            return []
    
    def _extract_patterns(self, llm_suggestions: list[Suggestion], metrics: dict):
        """Extrae reglas de sugerencias LLM (para aprender)"""
        # TODO: Implementar parsing de patrones y guardado como reglas candidatas
        # Por ahora, skip (Fase 8B)
        pass
    
    def _eval_condition(self, condition: dict, metrics: dict) -> bool:
        """Evalúa si una condición de regla se cumple"""
        # TODO: Implementar evaluador de condiciones (Fase 8B)
        # Formato esperado: {"step": "historia", "metric": "error_rate", "op": ">", "value": 0.15}
        return False
    
    def _apply_rule(self, rule: dict, metrics: dict) -> Suggestion:
        """Aplica una regla aprendida"""
        # TODO: Implementar aplicación de reglas (Fase 8B)
        action = json.loads(rule['action'])
        
        return Suggestion(
            id=None,
            text=f"Regla aprendida: {rule['rule_type']}",
            reasoning="Patrón detectado por análisis previos",
            impact="Basado en feedback histórico",
            priority='medium',
            source='rule',
            confidence=rule['confidence'],
            rule_id=rule['id']
        )
    
    # ============ FEEDBACK ============
    
    def registrar_feedback(
        self,
        suggestion_id: Optional[int],
        rule_id: Optional[int],
        action: Literal['applied', 'dismissed', 'helpful'],
        result_metrics: Optional[dict] = None
    ):
        """Registra feedback del usuario sobre una sugerencia"""
        
        self.db.execute("""
            INSERT INTO suggestion_feedback (suggestion_id, rule_id, user_action, result_metrics, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            suggestion_id,
            rule_id,
            action,
            json.dumps(result_metrics, ensure_ascii=False) if result_metrics else None,
            datetime.now().isoformat()
        ))
        self.db.commit()
        
        # Si se aplicó, actualizar confianza de regla
        if action == 'applied' and rule_id and result_metrics:
            improvement = self._calculate_improvement(result_metrics)
            
            self.db.execute("""
                UPDATE suggestion_rules
                SET times_applied = times_applied + 1,
                    times_correct = times_correct + ?,
                    confidence = CAST(times_correct AS FLOAT) / NULLIF(times_applied, 0)
                WHERE id = ?
            """, (1 if improvement > 0 else 0, rule_id))
            
            # Habilitar regla si alcanza threshold
            self.db.execute("""
                UPDATE suggestion_rules
                SET enabled = 1
                WHERE id = ? AND times_applied >= 3 AND confidence >= 0.8
            """, (rule_id,))
            
            self.db.commit()
    
    def _calculate_improvement(self, result_metrics: dict) -> float:
        """Calcula si métricas mejoraron tras aplicar sugerencia"""
        # TODO: Comparar métricas antes/después (Fase 8B)
        # Por ahora, asumir mejora si se aplicó
        return 1.0
