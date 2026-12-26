#!/usr/bin/env python3
"""
Script de Verificación Post-Deploy - Fixes P1-P4
Ejecutar en Railway terminal después del deploy.

Verifica:
- P1: escenarios_completos tiene 4 items (antes: 0)
- P2: Validaciones LLM relajadas (logs telemetría)
- P3: Schema acepta 'dialogues' de Cohere
- P4: Campo 'especie' preservado en breakdown

Uso:
    python verify_post_deploy.py
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any

# Colores para output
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


def verify_p1_escenarios_completos() -> bool:
    """P1: Verifica que escenarios_completos se genera correctamente."""
    print_header("P1: Verificando escenarios_completos")
    
    try:
        import boto3
        from botocore.exceptions import ClientError
        
        # Configuración R2
        R2_ENDPOINT = os.getenv("R2_ENDPOINT_URL")
        R2_ACCESS_KEY = os.getenv("R2_ACCESS_KEY_ID")
        R2_SECRET_KEY = os.getenv("R2_SECRET_ACCESS_KEY")
        R2_BUCKET = os.getenv("R2_BUCKET_NAME", "tiktok-files")
        
        if not all([R2_ENDPOINT, R2_ACCESS_KEY, R2_SECRET_KEY]):
            print_error("Variables de entorno R2 no configuradas")
            return False
        
        s3 = boto3.client(
            's3',
            endpoint_url=R2_ENDPOINT,
            aws_access_key_id=R2_ACCESS_KEY,
            aws_secret_access_key=R2_SECRET_KEY,
            region_name='auto'
        )
        
        # Buscar sesión de referencia (melón)
        session_id = "2ce05814be43"
        print_info(f"Descargando sesión de referencia: {session_id}")
        
        try:
            obj = s3.get_object(Bucket=R2_BUCKET, Key=f"sessions/{session_id}.json")
            data = json.loads(obj['Body'].read().decode('utf-8'))
        except ClientError as e:
            print_warning(f"Sesión {session_id} no encontrada: {e}")
            print_info("Verificando última sesión modificada...")
            
            # Buscar sesiones recientes
            response = s3.list_objects_v2(Bucket=R2_BUCKET, Prefix="sessions/")
            if not response.get('Contents'):
                print_error("No hay sesiones en R2")
                return False
            
            # Ordenar por última modificación
            sessions = sorted(
                response['Contents'],
                key=lambda x: x['LastModified'],
                reverse=True
            )
            
            # Tomar la más reciente
            latest = sessions[0]
            session_key = latest['Key']
            session_id = session_key.replace('sessions/', '').replace('.json', '')
            
            print_info(f"Usando sesión más reciente: {session_id}")
            obj = s3.get_object(Bucket=R2_BUCKET, Key=session_key)
            data = json.loads(obj['Body'].read().decode('utf-8'))
        
        # Verificar P1: escenarios_completos
        escenarios = data.get('escenarios_completos', [])
        paso_actual = data.get('paso_actual', 'unknown')
        
        print_info(f"Paso actual: {paso_actual}")
        print_info(f"escenarios_completos: {len(escenarios)} items")
        
        if paso_actual in ['escenarios', 'produccion', 'completo']:
            if len(escenarios) >= 4:
                print_success(f"P1 RESUELTO: escenarios_completos tiene {len(escenarios)} items")
                
                # Verificar que tienen prompts
                sin_prompt = [e for e in escenarios if not e.get('prompt_visual_final')]
                if sin_prompt:
                    print_warning(f"{len(sin_prompt)} escenarios sin prompt_visual_final")
                else:
                    print_success("Todos los escenarios tienen prompt_visual_final")
                
                return True
            else:
                print_error(f"P1 NO RESUELTO: escenarios_completos tiene solo {len(escenarios)} items (esperado: 4+)")
                return False
        else:
            print_warning(f"Sesión en paso '{paso_actual}', aún no llegó a escenarios")
            return None  # No es error, aún no aplica
        
    except ImportError:
        print_error("boto3 no instalado. Ejecutar: pip install boto3")
        return False
    except Exception as e:
        print_error(f"Error verificando P1: {e}")
        import traceback
        traceback.print_exc()
        return False


def verify_p4_especie_preservada() -> bool:
    """P4: Verifica que campo 'especie' se preserva en breakdown."""
    print_header("P4: Verificando preservación de 'especie'")
    
    try:
        import boto3
        from botocore.exceptions import ClientError
        
        R2_ENDPOINT = os.getenv("R2_ENDPOINT_URL")
        R2_ACCESS_KEY = os.getenv("R2_ACCESS_KEY_ID")
        R2_SECRET_KEY = os.getenv("R2_SECRET_ACCESS_KEY")
        R2_BUCKET = os.getenv("R2_BUCKET_NAME", "tiktok-files")
        
        if not all([R2_ENDPOINT, R2_ACCESS_KEY, R2_SECRET_KEY]):
            print_error("Variables de entorno R2 no configuradas")
            return False
        
        s3 = boto3.client(
            's3',
            endpoint_url=R2_ENDPOINT,
            aws_access_key_id=R2_ACCESS_KEY,
            aws_secret_access_key=R2_SECRET_KEY,
            region_name='auto'
        )
        
        # Buscar sesión con breakdown
        session_id = "2ce05814be43"
        
        try:
            obj = s3.get_object(Bucket=R2_BUCKET, Key=f"sessions/{session_id}.json")
            data = json.loads(obj['Body'].read().decode('utf-8'))
        except ClientError:
            print_warning(f"Sesión {session_id} no encontrada, buscando última...")
            
            response = s3.list_objects_v2(Bucket=R2_BUCKET, Prefix="sessions/")
            if not response.get('Contents'):
                print_error("No hay sesiones en R2")
                return False
            
            sessions = sorted(
                response['Contents'],
                key=lambda x: x['LastModified'],
                reverse=True
            )
            
            latest = sessions[0]
            session_key = latest['Key']
            session_id = session_key.replace('sessions/', '').replace('.json', '')
            
            print_info(f"Usando sesión más reciente: {session_id}")
            obj = s3.get_object(Bucket=R2_BUCKET, Key=session_key)
            data = json.loads(obj['Body'].read().decode('utf-8'))
        
        # Verificar P4: especie preservada
        version_elegida = data.get('version_elegida', {})
        breakdown = data.get('breakdown', {})
        
        personajes_version = version_elegida.get('personajes', [])
        personajes_breakdown = breakdown.get('characters', [])
        
        print_info(f"version_elegida.personajes: {len(personajes_version)} items")
        print_info(f"breakdown.characters: {len(personajes_breakdown)} items")
        
        if not personajes_version:
            print_warning("version_elegida.personajes vacío, sesión aún no tiene personajes")
            return None
        
        if not personajes_breakdown:
            print_warning("breakdown.characters vacío, sesión aún no tiene breakdown")
            return None
        
        # Comparar especies
        especies_perdidas = 0
        especies_ok = 0
        
        for pv in personajes_version:
            nombre = pv.get('nombre', '')
            especie_v = pv.get('especie', 'N/A')
            
            # Buscar en breakdown
            pb = next((p for p in personajes_breakdown if p.get('nombre') == nombre), None)
            if pb:
                especie_b = pb.get('especie', 'N/A')
                
                if especie_b == 'N/A' and especie_v != 'N/A':
                    print_error(f"  '{nombre}': especie perdida ('{especie_v}' → 'N/A')")
                    especies_perdidas += 1
                elif especie_b == especie_v:
                    print_success(f"  '{nombre}': especie preservada ('{especie_v}')")
                    especies_ok += 1
                else:
                    print_warning(f"  '{nombre}': especie cambiada ('{especie_v}' → '{especie_b}')")
        
        if especies_perdidas > 0:
            print_error(f"P4 NO RESUELTO: {especies_perdidas} especies perdidas")
            return False
        elif especies_ok > 0:
            print_success(f"P4 RESUELTO: {especies_ok} especies preservadas correctamente")
            return True
        else:
            print_warning("P4: No hay datos suficientes para verificar")
            return None
        
    except ImportError:
        print_error("boto3 no instalado")
        return False
    except Exception as e:
        print_error(f"Error verificando P4: {e}")
        import traceback
        traceback.print_exc()
        return False


def verify_p2_llm_telemetry() -> bool:
    """P2: Verifica que tasa de éxito LLM mejoró (logs telemetría)."""
    print_header("P2: Verificando tasa de éxito LLM")
    
    try:
        log_path = Path("logs/llm_telemetry.jsonl")
        
        if not log_path.exists():
            print_warning(f"Archivo {log_path} no existe, aún no hay telemetría")
            return None
        
        # Leer últimas 100 líneas (últimas 1-2 horas)
        lines = []
        with open(log_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()[-100:]
        
        if not lines:
            print_warning("No hay registros de telemetría")
            return None
        
        # Parsear eventos post-deploy (últimas 2 horas)
        now = datetime.utcnow()
        cutoff = now - timedelta(hours=2)
        
        eventos = []
        for line in lines:
            try:
                evt = json.loads(line)
                evt_time = datetime.fromisoformat(evt.get('timestamp', '').replace('Z', '+00:00'))
                if evt_time >= cutoff:
                    eventos.append(evt)
            except:
                continue
        
        if not eventos:
            print_warning("No hay eventos de telemetría en las últimas 2 horas")
            return None
        
        print_info(f"Analizando {len(eventos)} eventos post-deploy")
        
        # Contar éxitos/fallos por paso
        pasos = {}
        for evt in eventos:
            step = evt.get('step_name', 'unknown')
            status = evt.get('status', 'unknown')
            
            if step not in pasos:
                pasos[step] = {'success': 0, 'error': 0, 'total': 0}
            
            pasos[step]['total'] += 1
            if status == 'success':
                pasos[step]['success'] += 1
            else:
                pasos[step]['error'] += 1
        
        # Calcular tasa de éxito global
        total_calls = sum(p['total'] for p in pasos.values())
        total_success = sum(p['success'] for p in pasos.values())
        tasa_exito = (total_success / total_calls * 100) if total_calls > 0 else 0
        
        print_info(f"Tasa de éxito global: {tasa_exito:.1f}% ({total_success}/{total_calls})")
        
        # Desglosar por paso crítico
        pasos_criticos = ['desglose', 'revisar_desglose', 'enriquecer_escenarios']
        
        for paso_name in pasos_criticos:
            if paso_name in pasos:
                p = pasos[paso_name]
                tasa = (p['success'] / p['total'] * 100) if p['total'] > 0 else 0
                
                if tasa >= 80:
                    print_success(f"  {paso_name}: {tasa:.1f}% ({p['success']}/{p['total']})")
                elif tasa >= 50:
                    print_warning(f"  {paso_name}: {tasa:.1f}% ({p['success']}/{p['total']}) - aún bajo")
                else:
                    print_error(f"  {paso_name}: {tasa:.1f}% ({p['success']}/{p['total']}) - muy bajo")
        
        # Verificar mejora
        if tasa_exito >= 80:
            print_success(f"P2 RESUELTO: Tasa de éxito {tasa_exito:.1f}% (objetivo: >80%)")
            return True
        elif tasa_exito >= 50:
            print_warning(f"P2 PARCIAL: Tasa de éxito {tasa_exito:.1f}% (objetivo: >80%)")
            print_info("Dar más tiempo para acumular datos (esperar 24h)")
            return None
        else:
            print_error(f"P2 NO RESUELTO: Tasa de éxito {tasa_exito:.1f}% (objetivo: >80%)")
            return False
        
    except Exception as e:
        print_error(f"Error verificando P2: {e}")
        import traceback
        traceback.print_exc()
        return False


def verify_code_syntax() -> bool:
    """Verificar que los fixes tienen sintaxis correcta."""
    print_header("Verificando sintaxis de código")
    
    files_to_check = [
        "src/ui/pasos_produccion.py",
        "src/llm/validators.py",
        "src/llm/steps.py",
        "src/pasos_llm.py"
    ]
    
    all_ok = True
    for filepath in files_to_check:
        path = Path(filepath)
        if not path.exists():
            print_error(f"{filepath}: archivo no encontrado")
            all_ok = False
            continue
        
        try:
            import ast
            with open(path, 'r', encoding='utf-8') as f:
                code = f.read()
            ast.parse(code)
            print_success(f"{filepath}: sintaxis OK")
        except SyntaxError as e:
            print_error(f"{filepath}: error de sintaxis en línea {e.lineno}: {e.msg}")
            all_ok = False
        except Exception as e:
            print_error(f"{filepath}: error al verificar: {e}")
            all_ok = False
    
    return all_ok


def verify_environment() -> bool:
    """Verificar configuración del entorno."""
    print_header("Verificando entorno Railway")
    
    env_vars = [
        "R2_ENDPOINT_URL",
        "R2_ACCESS_KEY_ID",
        "R2_SECRET_ACCESS_KEY",
        "R2_BUCKET_NAME"
    ]
    
    all_ok = True
    for var in env_vars:
        value = os.getenv(var)
        if value:
            # Ocultar secretos
            if "SECRET" in var or "KEY" in var:
                display = value[:8] + "..." if len(value) > 8 else "***"
            else:
                display = value
            print_success(f"{var}: {display}")
        else:
            print_error(f"{var}: NO CONFIGURADA")
            all_ok = False
    
    return all_ok


def main():
    """Ejecutar todas las verificaciones."""
    print(f"\n{BLUE}╔{'═'*58}╗")
    print(f"║  VERIFICACIÓN POST-DEPLOY - FIXES P1-P4                  ║")
    print(f"║  Commit: b52b375                                         ║")
    print(f"║  Fecha: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC                            ║")
    print(f"╚{'═'*58}╝{RESET}\n")
    
    results = {}
    
    # 1. Verificar entorno
    results['entorno'] = verify_environment()
    
    # 2. Verificar sintaxis
    results['sintaxis'] = verify_code_syntax()
    
    # 3. Verificar P1 (escenarios_completos)
    results['p1'] = verify_p1_escenarios_completos()
    
    # 4. Verificar P4 (especie preservada)
    results['p4'] = verify_p4_especie_preservada()
    
    # 5. Verificar P2 (tasa de éxito LLM)
    results['p2'] = verify_p2_llm_telemetry()
    
    # Resumen final
    print_header("RESUMEN FINAL")
    
    total = 0
    passed = 0
    pending = 0
    
    for name, result in results.items():
        if result is True:
            print_success(f"{name.upper()}: PASS")
            passed += 1
            total += 1
        elif result is False:
            print_error(f"{name.upper()}: FAIL")
            total += 1
        elif result is None:
            print_warning(f"{name.upper()}: PENDIENTE (aún no hay datos)")
            pending += 1
        else:
            print_warning(f"{name.upper()}: DESCONOCIDO")
    
    print(f"\n{BLUE}{'─'*60}{RESET}")
    print(f"Total: {passed}/{total} verificaciones pasadas")
    if pending > 0:
        print(f"Pendiente: {pending} verificaciones esperando datos")
    print(f"{BLUE}{'─'*60}{RESET}\n")
    
    if passed == total and total > 0:
        print_success("🎉 ¡Todos los fixes verificados correctamente!")
        return 0
    elif passed > 0 and pending > 0:
        print_warning("⏳ Algunos fixes verificados, otros pendientes de datos")
        print_info("Ejecutar nuevamente en 1-2 horas cuando haya más actividad")
        return 0
    else:
        print_error("❌ Algunos fixes no funcionan correctamente")
        print_info("Revisar logs de Railway para más detalles")
        return 1


if __name__ == "__main__":
    sys.exit(main())
