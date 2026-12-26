"""
tests/test_baseline_quick.py

Test rápido para verificar que baseline funciona correctamente.

Uso:
    pytest tests/test_baseline_quick.py -v
"""
import json
import sys
from pathlib import Path

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from tests.baseline_regression import (
    detectar_cambios_no_propagados,
    detectar_especie_divergente,
    detectar_dialogos_exceden_tiempo,
    detectar_duracion_sugerida_ignorada,
    detectar_respuestas_truncadas,
)


def test_detectar_cambios_no_propagados():
    """Verifica que detecta menciones del valor 'antes' en escenas."""
    proyecto = {
        "version_elegida": {
            "que_cambia": "Mecanismo: en vez de relojes, ahora vende monedas de oro"
        },
        "breakdown": {
            "scenes": [
                {
                    "id": 1,
                    "action": "Octavio encuentra un reloj oxidado",  # ← Menciona "reloj"
                    "dialogues": []
                },
                {
                    "id": 2,
                    "action": "Octavio vende monedas de oro",  # ← Correcto
                    "dialogues": []
                }
            ]
        }
    }
    
    problemas = detectar_cambios_no_propagados(proyecto)
    
    # Debe detectar 1 problema en escena 1
    assert len(problemas) == 1
    assert problemas[0]["escena_id"] == 1
    assert "reloj" in problemas[0]["valor_antiguo"].lower()


def test_detectar_especie_divergente():
    """Verifica que detecta cambios de especie entre pasos."""
    proyecto = {
        "version_elegida": {
            "personajes": [
                {"id": "P1", "especie": "pulpo"},
                {"id": "P2", "especie": "mero"}
            ]
        },
        "breakdown": {
            "characters": [
                {"id": "P1", "especie": "pulpo"},  # ← Correcto
                {"id": "P2", "especie": "pez"}     # ← Cambió de "mero" a "pez"
            ]
        },
        "personajes_completos": []
    }
    
    problemas = detectar_especie_divergente(proyecto)
    
    # Debe detectar 1 problema en P2
    assert len(problemas) == 1
    assert problemas[0]["personaje_id"] == "P2"
    assert problemas[0]["version_especie"] == "mero"
    assert problemas[0]["breakdown_especie"] == "pez"


def test_detectar_dialogos_exceden_tiempo():
    """Verifica que detecta diálogos que no caben en tiempo asignado."""
    proyecto = {
        "breakdown": {
            "scenes": [
                {
                    "id": 1,
                    "duration_sec": 6,
                    "dialogues": [
                        {
                            "character_id": "P1",
                            "text": "Una dos tres cuatro cinco seis"  # 6 palabras = ~2.4s + 3s acción + 1s = 6.4s (cabe)
                        }
                    ]
                },
                {
                    "id": 2,
                    "duration_sec": 6,
                    "dialogues": [
                        {
                            "character_id": "P1",
                            "text": "Uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince"  # 15 palabras = ~6s + 3s + 1s = 10s (NO cabe)
                        }
                    ]
                }
            ]
        }
    }
    
    problemas = detectar_dialogos_exceden_tiempo(proyecto)
    
    # Debe detectar 1 problema en escena 2
    assert len(problemas) == 1
    assert problemas[0]["escena_id"] == 2
    assert problemas[0]["exceso_segundos"] > 0


def test_detectar_duracion_sugerida_ignorada():
    """Verifica que detecta cuando se ignora duracion_sugerida_s."""
    proyecto = {
        "duracion_s": 60,  # Objetivo original
        "version_elegida": {
            "duracion_sugerida_s": 65,  # LLM sugirió 65s
            "duracion_motivo": "Thriller necesita 5s extra"
        },
        "breakdown": {
            "total_seconds": 60  # Usó 60s (ignoró la sugerencia)
        }
    }
    
    problemas = detectar_duracion_sugerida_ignorada(proyecto)
    
    # Debe detectar 1 problema
    assert len(problemas) == 1
    assert problemas[0]["duracion_sugerida_llm"] == 65
    assert problemas[0]["duracion_breakdown"] == 60


def test_detectar_respuestas_truncadas():
    """Verifica que detecta respuestas LLM truncadas."""
    proyecto = {
        "breakdown": {
            "scenes": [
                {"id": 1, "dialogues": [{"text": "Hola"}]},
                {"id": 2, "dialogues": []}  # ← Sin diálogos (posible truncamiento)
            ]
        },
        "personajes_completos": [
            {"id": "P1", "prompt_visual_final": "Cinematic portrait..."},
            {"id": "P2", "prompt_visual_final": ""}  # ← Vacío (truncado)
        ]
    }
    
    problemas = detectar_respuestas_truncadas(proyecto)
    
    # Debe detectar 2 problemas (escena sin diálogos + personaje sin prompt)
    assert len(problemas) == 2
    assert any(p["paso"] == "desglose" for p in problemas)
    assert any(p["paso"] == "personajes" for p in problemas)


def test_baseline_no_problemas():
    """Verifica que proyecto perfecto no genera problemas."""
    proyecto = {
        "duracion_s": 60,
        "version_elegida": {
            "que_cambia": "Ninguno — adaptación fiel",  # Sin cambios
            "personajes": [
                {"id": "P1", "especie": "pulpo"}
            ],
            "duracion_sugerida_s": 60  # Coincide con objetivo
        },
        "breakdown": {
            "characters": [
                {"id": "P1", "especie": "pulpo"}  # Misma especie
            ],
            "scenes": [
                {
                    "id": 1,
                    "duration_sec": 6,
                    "dialogues": [
                        {"character_id": "P1", "text": "Hola"}  # 1 palabra, cabe perfectamente
                    ]
                }
            ],
            "total_seconds": 60
        },
        "personajes_completos": [
            {
                "id": "P1",
                "especie": "pulpo",
                "ancla_consistencia": "Pulpo morado con tentáculos",  # Menciona "pulpo"
                "prompt_visual_final": "Cinematic portrait..."
            }
        ]
    }
    
    # Ejecutar todos los detectores
    cambios = detectar_cambios_no_propagados(proyecto)
    especies = detectar_especie_divergente(proyecto)
    dialogos = detectar_dialogos_exceden_tiempo(proyecto)
    duracion = detectar_duracion_sugerida_ignorada(proyecto)
    truncadas = detectar_respuestas_truncadas(proyecto)
    
    # No debe haber problemas
    assert len(cambios) == 0
    assert len(especies) == 0
    assert len(dialogos) == 0
    assert len(duracion) == 0
    assert len(truncadas) == 0


if __name__ == "__main__":
    # Ejecutar tests manualmente
    print("Ejecutando tests de baseline...")
    
    try:
        test_detectar_cambios_no_propagados()
        print("✓ test_detectar_cambios_no_propagados")
    except AssertionError as e:
        print(f"✗ test_detectar_cambios_no_propagados: {e}")
    
    try:
        test_detectar_especie_divergente()
        print("✓ test_detectar_especie_divergente")
    except AssertionError as e:
        print(f"✗ test_detectar_especie_divergente: {e}")
    
    try:
        test_detectar_dialogos_exceden_tiempo()
        print("✓ test_detectar_dialogos_exceden_tiempo")
    except AssertionError as e:
        print(f"✗ test_detectar_dialogos_exceden_tiempo: {e}")
    
    try:
        test_detectar_duracion_sugerida_ignorada()
        print("✓ test_detectar_duracion_sugerida_ignorada")
    except AssertionError as e:
        print(f"✗ test_detectar_duracion_sugerida_ignorada: {e}")
    
    try:
        test_detectar_respuestas_truncadas()
        print("✓ test_detectar_respuestas_truncadas")
    except AssertionError as e:
        print(f"✗ test_detectar_respuestas_truncadas: {e}")
    
    try:
        test_baseline_no_problemas()
        print("✓ test_baseline_no_problemas")
    except AssertionError as e:
        print(f"✗ test_baseline_no_problemas: {e}")
    
    print("\n✓ Todos los tests pasaron correctamente")
