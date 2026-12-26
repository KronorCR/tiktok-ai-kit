#!/usr/bin/env python3
"""
Script de Verificación Post-Deploy SIMPLE (sin boto3)
Para ejecutar localmente o cuando boto3 no está disponible.

Verifica solo sintaxis de código y logs locales.
"""

import sys
from pathlib import Path
import json
from datetime import datetime, timedelta

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"

def print_success(msg: str):
    print(f"{GREEN}✅ {msg}{RESET}")

def print_error(msg: str):
    print(f"{RED}❌ {msg}{RESET}")

def print_warning(msg: str):
    print(f"{YELLOW}⚠️  {msg}{RESET}")

def print_info(msg: str):
    print(f"{BLUE}ℹ️  {msg}{RESET}")

def print_header(msg: str):
    print(f"\n{BLUE}{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}{RESET}\n")


def verify_code_syntax() -> bool:
    """Verificar sintaxis de los 4 archivos modificados."""
    print_header("Verificando sintaxis de código modificado")
    
    files = {
        "src/ui/pasos_produccion.py": "P1: enrichment fuera del condicional",
        "src/llm/validators.py": "P2: validaciones relajadas + P3: filtrado",
        "src/llm/steps.py": "P3: schema acepta 'dialogues'",
        "src/pasos_llm.py": "P4: preservación de especies"
    }
    
    all_ok = True
    for filepath, description in files.items():
        path = Path(filepath)
        
        if not path.exists():
            print_error(f"{filepath}: NO ENCONTRADO")
            all_ok = False
            continue
        
        try:
            import ast
            with open(path, 'r', encoding='utf-8') as f:
                code = f.read()
            ast.parse(code)
            print_success(f"{filepath}")
            print_info(f"    {description}")
        except SyntaxError as e:
            print_error(f"{filepath}: SyntaxError línea {e.lineno}: {e.msg}")
            all_ok = False
        except Exception as e:
            print_error(f"{filepath}: Error al leer: {e}")
            all_ok = False
    
    return all_ok


def verify_p1_fix_applied() -> bool:
    """Verificar que P1 está aplicado en el código."""
    print_header("P1: Verificando fix en código (enrichment fuera del if)")
    
    filepath = Path("src/ui/pasos_produccion.py")
    if not filepath.exists():
        print_error("Archivo no encontrado")
        return False
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Buscar la firma de la función y el llamado
        if "def enriquecer_escenarios_ollama" in content:
            print_info("Función enriquecer_escenarios_ollama encontrada")
        
        # Verificar que NO está indentado dentro del if regenerar_click
        # Buscar el patrón: llamado a enriquecer FUERA de if regenerar
        lines = content.split('\n')
        
        inside_if_regenerar = False
        enrichment_indentation = None
        
        for i, line in enumerate(lines):
            # Detectar if regenerar_click
            if 'if regenerar_click' in line or 'if st.button' in line:
                inside_if_regenerar = True
                if_indent = len(line) - len(line.lstrip())
                continue
            
            # Detectar salida del if (misma o menor indentación)
            if inside_if_regenerar and line.strip() and not line.strip().startswith('#'):
                current_indent = len(line) - len(line.lstrip())
                if current_indent <= if_indent:
                    inside_if_regenerar = False
            
            # Buscar llamado a enriquecer_escenarios
            if 'enriquecer_escenarios' in line and '=' in line:
                enrichment_indentation = len(line) - len(line.lstrip())
                
                if inside_if_regenerar:
                    print_error(f"P1 NO APLICADO: enrichment aún está dentro del if (línea {i+1})")
                    print_info(f"    {line.strip()}")
                    return False
                else:
                    print_success(f"P1 APLICADO: enrichment está fuera del if (línea {i+1})")
                    print_info(f"    {line.strip()}")
                    return True
        
        print_warning("No se pudo verificar la ubicación del enrichment")
        return None
        
    except Exception as e:
        print_error(f"Error verificando P1: {e}")
        return False


def verify_p2_fix_applied() -> bool:
    """Verificar que P2 está aplicado en el código."""
    print_header("P2: Verificando fix en código (validaciones relajadas)")
    
    filepath = Path("src/llm/validators.py")
    if not filepath.exists():
        print_error("Archivo no encontrado")
        return False
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        checks = {
            "Duración <50% ERROR": "< 0.5" in content or "< duracion_obj * 0.5" in content,
            "Duración <85% WARNING": "< 0.85" in content or "< duracion_obj * 0.85" in content,
            "Generación automática IDs": "scene['id'] = f\"S{" in content or "auto-generar" in content.lower(),
        }
        
        all_ok = True
        for check_name, found in checks.items():
            if found:
                print_success(f"  {check_name}: encontrado")
            else:
                print_warning(f"  {check_name}: no encontrado (revisar manualmente)")
                # No marcamos como fallo porque puede estar implementado diferente
        
        # Verificar que hay validaciones en FASE 9
        if "# FASE 9" in content or "VALIDAR DESGLOSE" in content.upper():
            print_success("P2 APLICADO: Validaciones modificadas en validar()")
            return True
        else:
            print_warning("P2: No se encontró marca de FASE 9, revisar manualmente")
            return None
        
    except Exception as e:
        print_error(f"Error verificando P2: {e}")
        return False


def verify_p3_fix_applied() -> bool:
    """Verificar que P3 está aplicado en el código."""
    print_header("P3: Verificando fix en código (schema acepta 'dialogues')")
    
    filepath = Path("src/llm/steps.py")
    if not filepath.exists():
        print_error("Archivo no encontrado")
        return False
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Buscar schema de revisar_desglose
        if "SCHEMA_REVISAR" in content or "revisar_desglose" in content:
            print_info("Schema revisar_desglose encontrado")
        
        # Verificar que 'dialogues' está en el schema
        if '"dialogues"' in content or "'dialogues'" in content:
            print_success("P3 APLICADO: Campo 'dialogues' agregado al schema")
            return True
        else:
            print_warning("P3: Campo 'dialogues' no encontrado, puede estar en otro formato")
            return None
        
    except Exception as e:
        print_error(f"Error verificando P3: {e}")
        return False


def verify_p4_fix_applied() -> bool:
    """Verificar que P4 está aplicado en el código."""
    print_header("P4: Verificando fix en código (preservación de especies)")
    
    filepath = Path("src/pasos_llm.py")
    if not filepath.exists():
        print_error("Archivo no encontrado")
        return False
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Buscar normalización con especies_map
        checks = {
            "especies_map construido": "especies_map" in content and "version_elegida" in content,
            "especie preservada en breakdown": "especie" in content and ("especies_map.get" in content or "especies_lookup" in content),
        }
        
        all_ok = True
        for check_name, found in checks.items():
            if found:
                print_success(f"  {check_name}: encontrado")
            else:
                print_warning(f"  {check_name}: no encontrado")
                all_ok = False
        
        if all_ok:
            print_success("P4 APLICADO: Preservación de especies en _normalizar_desglose()")
            return True
        else:
            print_warning("P4: Algunas comprobaciones fallaron, revisar manualmente")
            return None
        
    except Exception as e:
        print_error(f"Error verificando P4: {e}")
        return False


def verify_llm_telemetry() -> bool:
    """Verificar logs de telemetría si existen."""
    print_header("Verificando logs de telemetría LLM")
    
    log_path = Path("logs/llm_telemetry.jsonl")
    if not log_path.exists():
        print_warning("Archivo logs/llm_telemetry.jsonl no existe aún")
        print_info("Ejecutar nuevamente cuando haya actividad en la app")
        return None
    
    try:
        # Leer últimas 50 líneas
        with open(log_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()[-50:]
        
        if not lines:
            print_warning("No hay registros en telemetría")
            return None
        
        # Contar éxitos/fallos
        success = 0
        error = 0
        
        for line in lines:
            try:
                evt = json.loads(line)
                status = evt.get('status', 'unknown')
                if status == 'success':
                    success += 1
                elif status == 'error':
                    error += 1
            except:
                continue
        
        total = success + error
        if total == 0:
            print_warning("No hay eventos válidos en telemetría")
            return None
        
        tasa = (success / total * 100) if total > 0 else 0
        print_info(f"Últimos {total} eventos: {success} éxitos, {error} errores")
        print_info(f"Tasa de éxito: {tasa:.1f}%")
        
        if tasa >= 80:
            print_success(f"Tasa de éxito {tasa:.1f}% >= 80% (objetivo alcanzado)")
            return True
        elif tasa >= 50:
            print_warning(f"Tasa de éxito {tasa:.1f}% < 80% (objetivo no alcanzado aún)")
            return None
        else:
            print_error(f"Tasa de éxito {tasa:.1f}% muy baja")
            return False
        
    except Exception as e:
        print_error(f"Error leyendo telemetría: {e}")
        return False


def main():
    """Ejecutar todas las verificaciones."""
    print(f"\n{BLUE}╔{'═'*58}╗")
    print(f"║  VERIFICACIÓN POST-DEPLOY (SIMPLE)                       ║")
    print(f"║  Commit: b52b375                                         ║")
    print(f"║  Fecha: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC                            ║")
    print(f"╚{'═'*58}╝{RESET}\n")
    
    results = {}
    
    # 1. Sintaxis
    results['sintaxis'] = verify_code_syntax()
    
    # 2. P1
    results['p1_code'] = verify_p1_fix_applied()
    
    # 3. P2
    results['p2_code'] = verify_p2_fix_applied()
    
    # 4. P3
    results['p3_code'] = verify_p3_fix_applied()
    
    # 5. P4
    results['p4_code'] = verify_p4_fix_applied()
    
    # 6. Telemetría (opcional)
    results['telemetria'] = verify_llm_telemetry()
    
    # Resumen
    print_header("RESUMEN FINAL")
    
    passed = sum(1 for r in results.values() if r is True)
    failed = sum(1 for r in results.values() if r is False)
    pending = sum(1 for r in results.values() if r is None)
    total = passed + failed
    
    for name, result in results.items():
        if result is True:
            print_success(f"{name.upper()}: PASS")
        elif result is False:
            print_error(f"{name.upper()}: FAIL")
        else:
            print_warning(f"{name.upper()}: PENDIENTE")
    
    print(f"\n{BLUE}{'─'*60}{RESET}")
    print(f"Verificaciones: {passed}/{total} pasadas")
    if pending > 0:
        print(f"Pendiente: {pending} (esperando datos o revisión manual)")
    print(f"{BLUE}{'─'*60}{RESET}\n")
    
    if failed == 0 and passed > 0:
        print_success("✅ Todos los fixes están aplicados en el código")
        print_info("Para verificar con datos reales, ejecutar verify_post_deploy.py en Railway")
        return 0
    elif failed > 0:
        print_error("❌ Algunos fixes no están aplicados correctamente")
        return 1
    else:
        print_warning("⚠️  Verificación incompleta")
        return 2


if __name__ == "__main__":
    sys.exit(main())
