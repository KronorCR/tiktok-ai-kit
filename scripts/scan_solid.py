#!/usr/bin/env python3
"""
Scanner de Principios SOLID para ProyectoTikTok.
Detecta violaciones en el código Python del proyecto.

Uso:
    python scripts/scan_solid.py
    python scripts/scan_solid.py --output SOLID_VIOLATIONS.md
"""
from __future__ import annotations

import ast
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional


@dataclass
class Violation:
    """Representa una violación de principio SOLID."""
    principle: str  # S, O, L, I, D
    severity: str   # critical, high, medium, low
    file: str
    line: int
    function: Optional[str]
    class_name: Optional[str]
    message: str
    suggestion: str


@dataclass
class SOLIDReport:
    """Reporte completo de análisis SOLID."""
    violations: list[Violation] = field(default_factory=list)
    files_scanned: int = 0
    total_lines: int = 0
    total_functions: int = 0
    total_classes: int = 0
    
    def add_violation(
        self,
        principle: str,
        severity: str,
        file: str,
        line: int,
        message: str,
        suggestion: str,
        function: Optional[str] = None,
        class_name: Optional[str] = None,
    ) -> None:
        """Agrega una violación al reporte."""
        self.violations.append(
            Violation(
                principle=principle,
                severity=severity,
                file=file,
                line=line,
                function=function,
                class_name=class_name,
                message=message,
                suggestion=suggestion,
            )
        )
    
    def summary(self) -> dict[str, Any]:
        """Genera resumen del reporte."""
        by_principle = {}
        by_severity = {}
        
        for v in self.violations:
            by_principle[v.principle] = by_principle.get(v.principle, 0) + 1
            by_severity[v.severity] = by_severity.get(v.severity, 0) + 1
        
        return {
            "total_violations": len(self.violations),
            "by_principle": by_principle,
            "by_severity": by_severity,
            "files_scanned": self.files_scanned,
            "total_lines": self.total_lines,
        }


class SOLIDScanner(ast.NodeVisitor):
    """Visita el AST de Python para detectar violaciones SOLID."""
    
    def __init__(self, filepath: str, report: SOLIDReport):
        self.filepath = filepath
        self.report = report
        self.current_class: Optional[str] = None
        self.current_function: Optional[str] = None
        self.imports: list[str] = []
        
    # --- S: Single Responsibility Principle ---
    
    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Detecta funciones con múltiples responsabilidades."""
        self.current_function = node.name
        self.report.total_functions += 1
        
        # Contar líneas de código (excluyendo docstrings)
        body_lines = len([n for n in ast.walk(node) if isinstance(n, ast.stmt)])
        
        # Heurística: función > 100 líneas probablemente hace demasiado
        if body_lines > 100:
            self.report.add_violation(
                principle="S",
                severity="high",
                file=self.filepath,
                line=node.lineno,
                function=node.name,
                class_name=self.current_class,
                message=f"Función '{node.name}' tiene {body_lines} líneas (muy larga, probablemente múltiples responsabilidades)",
                suggestion="Dividir en funciones más pequeñas con responsabilidades únicas (ej: validar → procesar → guardar)"
            )
        
        # Detectar funciones que mezclan UI y lógica
        has_streamlit = any(
            isinstance(n, ast.Call) and 
            isinstance(n.func, ast.Attribute) and
            isinstance(n.func.value, ast.Name) and
            n.func.value.id == "st"
            for n in ast.walk(node)
        )
        has_db_calls = any(
            isinstance(n, ast.Call) and
            isinstance(n.func, ast.Attribute) and
            (
                (isinstance(n.func.value, ast.Name) and n.func.value.id in ("cursor", "conn", "get_conn"))
                or (isinstance(n.func.value, ast.Attribute) and n.func.value.attr == "execute")
            )
            for n in ast.walk(node)
        )
        has_llm_calls = any(
            isinstance(n, ast.Call) and
            isinstance(n.func, ast.Attribute) and
            isinstance(n.func.value, ast.Name) and
            n.func.value.id in ("ollama", "orchestrator")
            for n in ast.walk(node)
        )
        
        violations = []
        if has_streamlit and has_db_calls:
            violations.append("UI (Streamlit) + Base de Datos")
        if has_streamlit and has_llm_calls:
            violations.append("UI (Streamlit) + Llamadas LLM")
        if has_db_calls and has_llm_calls and not self.filepath.endswith("pasos_llm.py"):
            violations.append("Base de Datos + LLM")
        
        if violations:
            self.report.add_violation(
                principle="S",
                severity="critical" if has_streamlit else "high",
                file=self.filepath,
                line=node.lineno,
                function=node.name,
                class_name=self.current_class,
                message=f"Función mezcla: {', '.join(violations)}",
                suggestion="Separar en capas: UI → Backend → LLM/DB (ver AGENTS.md regla #1)"
            )
        
        self.generic_visit(node)
        self.current_function = None
    
    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        """Detecta clases con múltiples responsabilidades."""
        old_class = self.current_class
        self.current_class = node.name
        self.report.total_classes += 1
        
        # Contar métodos públicos (excluyendo __init__, __str__, etc.)
        public_methods = [
            m for m in node.body
            if isinstance(m, ast.FunctionDef) and not m.name.startswith("_")
        ]
        
        # Heurística: clase con > 10 métodos públicos probablemente hace demasiado
        if len(public_methods) > 10:
            self.report.add_violation(
                principle="S",
                severity="medium",
                file=self.filepath,
                line=node.lineno,
                class_name=node.name,
                message=f"Clase '{node.name}' tiene {len(public_methods)} métodos públicos (posible God Object)",
                suggestion="Dividir en clases más pequeñas con responsabilidades específicas"
            )
        
        self.generic_visit(node)
        self.current_class = old_class
    
    # --- O: Open/Closed Principle ---
    
    def visit_If(self, node: ast.If) -> None:
        """Detecta cadenas if/elif largas que deberían ser polimórficas."""
        # Contar elif en cadena
        elif_count = 0
        current = node
        while hasattr(current, 'orelse') and len(current.orelse) == 1 and isinstance(current.orelse[0], ast.If):
            elif_count += 1
            current = current.orelse[0]
        
        # Heurística: > 5 elif sugiere que debería ser extensible (Strategy/Factory)
        if elif_count > 5:
            self.report.add_violation(
                principle="O",
                severity="medium",
                file=self.filepath,
                line=node.lineno,
                function=self.current_function,
                class_name=self.current_class,
                message=f"Cadena if/elif con {elif_count + 1} ramas (difícil extender sin modificar)",
                suggestion="Usar patrón Strategy/Factory para hacer extensible sin modificar el código"
            )
        
        self.generic_visit(node)
    
    # --- L: Liskov Substitution Principle ---
    
    def visit_Raise(self, node: ast.Raise) -> None:
        """Detecta subclases que lanzan NotImplementedError en métodos heredados."""
        if isinstance(node.exc, ast.Name) and node.exc.id == "NotImplementedError":
            if self.current_class and self.current_function:
                self.report.add_violation(
                    principle="L",
                    severity="high",
                    file=self.filepath,
                    line=node.lineno,
                    function=self.current_function,
                    class_name=self.current_class,
                    message=f"Método '{self.current_function}' lanza NotImplementedError (viola LSP si sobrescribe método de padre)",
                    suggestion="Si el método no aplica, no heredar de esa clase base (usar composición en lugar de herencia)"
                )
        
        self.generic_visit(node)
    
    # --- I: Interface Segregation Principle ---
    
    def visit_Call(self, node: ast.Call) -> None:
        """Detecta funciones que reciben demasiados parámetros."""
        # Solo analizar definiciones, no llamadas (esto se hace en visit_FunctionDef)
        self.generic_visit(node)
    
    def visit_FunctionDef_ISP(self, node: ast.FunctionDef) -> None:
        """Detecta funciones con demasiados parámetros (violación ISP)."""
        # Contar parámetros obligatorios (sin defaults)
        args = node.args
        total_params = len(args.args)
        defaults = len(args.defaults)
        required_params = total_params - defaults
        
        # Heurística: > 7 parámetros es demasiado
        if total_params > 7:
            self.report.add_violation(
                principle="I",
                severity="medium",
                file=self.filepath,
                line=node.lineno,
                function=node.name,
                class_name=self.current_class,
                message=f"Función '{node.name}' tiene {total_params} parámetros ({required_params} obligatorios)",
                suggestion="Agrupar parámetros relacionados en un objeto/dict o dividir función"
            )
    
    # --- D: Dependency Inversion Principle ---
    
    def visit_Import(self, node: ast.Import) -> None:
        """Registra imports para análisis de dependencias."""
        for alias in node.names:
            self.imports.append(alias.name)
        self.generic_visit(node)
    
    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        """Registra imports para análisis de dependencias."""
        if node.module:
            self.imports.append(node.module)
        self.generic_visit(node)
    
    def visit_FunctionDef_DIP(self, node: ast.FunctionDef) -> None:
        """Detecta funciones que instancian dependencias concretas directamente."""
        # Buscar llamadas a constructores dentro de la función
        instantiations = [
            n for n in ast.walk(node)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
        ]
        
        # Heurística: si instancia clases dentro, podría ser violación DIP
        if len(instantiations) > 3 and not node.name.startswith("_"):
            self.report.add_violation(
                principle="D",
                severity="low",
                file=self.filepath,
                line=node.lineno,
                function=node.name,
                class_name=self.current_class,
                message=f"Función '{node.name}' instancia {len(instantiations)} objetos directamente",
                suggestion="Considerar inyección de dependencias para facilitar testing y extensibilidad"
            )
    
    def visit(self, node: ast.AST) -> None:
        """Override visit para agregar chequeos ISP y DIP."""
        # Llamar chequeos específicos
        if isinstance(node, ast.FunctionDef):
            self.visit_FunctionDef_ISP(node)
            self.visit_FunctionDef_DIP(node)
        
        # Continuar con visita normal
        super().visit(node)


def scan_file(filepath: Path, report: SOLIDReport) -> None:
    """Escanea un archivo Python y agrega violaciones al reporte."""
    try:
        content = filepath.read_text(encoding="utf-8")
        tree = ast.parse(content, filename=str(filepath))
        
        report.files_scanned += 1
        report.total_lines += len(content.splitlines())
        
        scanner = SOLIDScanner(str(filepath.relative_to(Path.cwd())), report)
        scanner.visit(tree)
        
    except SyntaxError as e:
        print(f"⚠️  Syntax error en {filepath}: {e}", file=sys.stderr)
    except Exception as e:
        print(f"⚠️  Error escaneando {filepath}: {e}", file=sys.stderr)


def scan_project(root: Path, exclude: list[str] | None = None) -> SOLIDReport:
    """Escanea todo el proyecto y genera reporte."""
    exclude = exclude or [".venv", "__pycache__", "node_modules", ".git", "tests"]
    report = SOLIDReport()
    
    # Buscar todos los .py en src/
    src_dir = root / "src"
    if not src_dir.exists():
        print(f"❌ No se encontró directorio src/ en {root}", file=sys.stderr)
        return report
    
    for py_file in src_dir.rglob("*.py"):
        # Excluir directorios
        if any(ex in py_file.parts for ex in exclude):
            continue
        
        scan_file(py_file, report)
    
    return report


def generate_markdown_report(report: SOLIDReport, output: Path) -> None:
    """Genera reporte en formato Markdown."""
    summary = report.summary()
    
    lines = [
        "# 🔍 Reporte de Análisis SOLID",
        "",
        f"**Proyecto:** TikTok AI Kit  ",
        f"**Archivos escaneados:** {summary['files_scanned']}  ",
        f"**Líneas totales:** {summary['total_lines']:,}  ",
        f"**Funciones:** {report.total_functions}  ",
        f"**Clases:** {report.total_classes}  ",
        "",
        "---",
        "",
        "## 📊 Resumen Ejecutivo",
        "",
        f"**Total de violaciones:** {summary['total_violations']}",
        "",
        "### Por Principio",
        "",
    ]
    
    principle_names = {
        "S": "Single Responsibility",
        "O": "Open/Closed",
        "L": "Liskov Substitution",
        "I": "Interface Segregation",
        "D": "Dependency Inversion",
    }
    
    for principle, count in sorted(summary["by_principle"].items()):
        name = principle_names.get(principle, principle)
        lines.append(f"- **{principle} ({name}):** {count}")
    
    lines.extend([
        "",
        "### Por Severidad",
        "",
    ])
    
    for severity, count in sorted(summary["by_severity"].items(), key=lambda x: ["critical", "high", "medium", "low"].index(x[0])):
        emoji = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵"}.get(severity, "⚪")
        lines.append(f"- {emoji} **{severity.capitalize()}:** {count}")
    
    lines.extend([
        "",
        "---",
        "",
        "## 🚨 Violaciones Detectadas",
        "",
    ])
    
    # Agrupar por principio
    by_principle: dict[str, list[Violation]] = {}
    for v in report.violations:
        by_principle.setdefault(v.principle, []).append(v)
    
    for principle in ["S", "O", "L", "I", "D"]:
        if principle not in by_principle:
            continue
        
        name = principle_names[principle]
        violations = sorted(by_principle[principle], key=lambda v: (v.severity, v.file))
        
        lines.extend([
            f"### {principle}: {name} Principle",
            "",
            f"**{len(violations)} violaciones detectadas**",
            "",
        ])
        
        for v in violations:
            emoji = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵"}.get(v.severity, "⚪")
            location = f"{v.file}:{v.line}"
            if v.class_name:
                location += f" (clase {v.class_name}"
                if v.function:
                    location += f".{v.function}"
                location += ")"
            elif v.function:
                location += f" (función {v.function})"
            
            lines.extend([
                f"#### {emoji} {location}",
                "",
                f"**Problema:** {v.message}",
                "",
                f"**Solución:** {v.suggestion}",
                "",
            ])
    
    lines.extend([
        "---",
        "",
        "## ✅ Recomendaciones Generales",
        "",
        "### Prioridad 1: Violaciones Críticas",
        "",
        "1. **Separar UI de lógica:** Mover toda lógica LLM/DB de `app_v2.py` a módulos backend",
        "2. **Completar Fase 5:** Migrar `historia.py` y `produccion.py` a pipelines con SOLID",
        "",
        "### Prioridad 2: Violaciones Altas",
        "",
        "1. **Dividir funciones grandes:** Funciones > 100 líneas deben dividirse en pasos",
        "2. **Eliminar cadenas if/elif largas:** Usar Strategy o Factory pattern",
        "",
        "### Prioridad 3: Mejoras Arquitectónicas",
        "",
        "1. **Inyección de dependencias:** Pasar dependencias como parámetros en lugar de instanciarlas",
        "2. **Reducir parámetros:** Funciones con > 7 params → agrupar en objetos",
        "",
        "---",
        "",
        "**Generado por:** `scripts/scan_solid.py`  ",
        f"**Fecha:** {Path.cwd().name}",
    ])
    
    output.write_text("\n".join(lines), encoding="utf-8")
    print(f"✅ Reporte generado: {output}")


def main() -> None:
    """Punto de entrada del scanner."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Escanear proyecto para violaciones SOLID")
    parser.add_argument(
        "--output",
        default="SOLID_VIOLATIONS.md",
        help="Archivo de salida para el reporte (default: SOLID_VIOLATIONS.md)"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Generar reporte en JSON además de Markdown"
    )
    
    args = parser.parse_args()
    
    root = Path.cwd()
    print(f"🔍 Escaneando proyecto en: {root}")
    
    report = scan_project(root)
    summary = report.summary()
    
    print(f"\n📊 Resumen:")
    print(f"  Archivos: {summary['files_scanned']}")
    print(f"  Líneas: {summary['total_lines']:,}")
    print(f"  Violaciones: {summary['total_violations']}")
    print(f"    - Críticas: {summary['by_severity'].get('critical', 0)}")
    print(f"    - Altas: {summary['by_severity'].get('high', 0)}")
    print(f"    - Medias: {summary['by_severity'].get('medium', 0)}")
    print(f"    - Bajas: {summary['by_severity'].get('low', 0)}")
    
    # Generar Markdown
    output_path = Path(args.output)
    generate_markdown_report(report, output_path)
    
    # Generar JSON si se solicita
    if args.json:
        json_path = output_path.with_suffix(".json")
        json_data = {
            "summary": summary,
            "violations": [
                {
                    "principle": v.principle,
                    "severity": v.severity,
                    "file": v.file,
                    "line": v.line,
                    "function": v.function,
                    "class_name": v.class_name,
                    "message": v.message,
                    "suggestion": v.suggestion,
                }
                for v in report.violations
            ],
        }
        json_path.write_text(json.dumps(json_data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"✅ JSON generado: {json_path}")


if __name__ == "__main__":
    main()
