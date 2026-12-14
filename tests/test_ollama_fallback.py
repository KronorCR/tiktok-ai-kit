"""
test_ollama_fallback.py -- Fase A: verifica que is_available() y el fallback
automático de Ollama funcionan sin necesitar Ollama instalado.

Escenarios cubiertos:
  T1 - is_available() devuelve False si ollama.list() lanza excepción
  T2 - is_available() devuelve True si ollama.list() responde
  T3 - is_available() cachea el resultado y no hace ping de nuevo dentro de TTL
  T4 - reset_disponibilidad() fuerza re-comprobación
  T5 - llamar() lanza SupervisorError ERR_OLLAMA_UNREACHABLE si no hay Ollama
  T6 - enriquecer_escenarios_ollama() devuelve base si Ollama no está disponible
  T7 - enriquecer_escenarios_ollama() no llama a Ollama si no está disponible
"""
from __future__ import annotations

import json
import sys
import unittest
from unittest.mock import MagicMock, patch

# ---------------------------------------------------------------------------
# Usamos el ollama real del venv -- no sustituimos en sys.modules.
# Los tests parchean atributos puntuales con unittest.mock.patch.
# ---------------------------------------------------------------------------
sys.path.insert(0, "C:\\ProyectoTikTok\\src")

import ollama as _ollama_mod          # el módulo real del venv
import ollama_client                   # noqa: E402
from supervisor import SupervisorError  # noqa: E402

# Importar el cliente real (usa los módulos reales del venv)
import ollama_client  # noqa: E402
from supervisor import SupervisorError  # noqa: E402

# ---------------------------------------------------------------------------

class TestIsAvailable(unittest.TestCase):

    def setUp(self):
        """Resetea el cache antes de cada test."""
        ollama_client.reset_disponibilidad()

    # T1 - ping falla -> False
    def test_T1_devuelve_false_si_ollama_lanza_excepcion(self):
        with patch.object(_ollama_mod, "list", side_effect=ConnectionRefusedError("no server")):
            resultado = ollama_client.is_available(timeout_s=0.5)
        self.assertFalse(resultado)

    # T2 - ping ok -> True
    def test_T2_devuelve_true_si_ollama_responde(self):
        with patch.object(_ollama_mod, "list", return_value=[]):
            resultado = ollama_client.is_available(timeout_s=1.0)
        self.assertTrue(resultado)

    # T3 - cachea resultado dentro del TTL
    def test_T3_cachea_resultado_dentro_del_TTL(self):
        call_count = {"n": 0}
        def _list_ok():
            call_count["n"] += 1
            return []
        with patch.object(_ollama_mod, "list", side_effect=_list_ok):
            ollama_client.is_available(timeout_s=1.0)
            ollama_client.is_available(timeout_s=1.0)
            ollama_client.is_available(timeout_s=1.0)
        # Debe haberse llamado solo una vez, el resto son cache
        self.assertEqual(call_count["n"], 1)

    # T4 - reset fuerza re-comprobación
    def test_T4_reset_fuerza_nueva_comprobacion(self):
        call_count = {"n": 0}
        def _list_ok():
            call_count["n"] += 1
            return []
        with patch.object(_ollama_mod, "list", side_effect=_list_ok):
            ollama_client.is_available(timeout_s=1.0)
            ollama_client.reset_disponibilidad()
            ollama_client.is_available(timeout_s=1.0)
        self.assertEqual(call_count["n"], 2)


class TestLlamarFallback(unittest.TestCase):

    def setUp(self):
        ollama_client.reset_disponibilidad()

    # T5 - llamar() lanza ERR_OLLAMA_UNREACHABLE si Ollama no disponible
    def test_T5_llamar_lanza_error_si_ollama_no_disponible(self):
        with patch.object(_ollama_mod, "list", side_effect=ConnectionRefusedError("no server")):
            with self.assertRaises(SupervisorError) as ctx:
                ollama_client.llamar(
                    [{"role": "user", "content": "hola"}],
                    etiqueta="test",
                )
        self.assertEqual(ctx.exception.code, "ERR_OLLAMA_UNREACHABLE")


class TestEnriquecerEscenariosOllamaFallback(unittest.TestCase):
    """
    Verifica que enriquecer_escenarios_ollama devuelve los escenarios base
    sin modificar cuando Ollama no está disponible.
    Importamos pasos_llm aquí dentro para que el stub de ollama ya esté en sys.modules.
    """

    def setUp(self):
        ollama_client.reset_disponibilidad()

    def _escenarios_base(self):
        return [
            {"id": "E1", "descripcion": "Palacio de Zarina"},
            {"id": "E2", "descripcion": "El bosque de pitahaya"},
        ]

    def _importar_pasos_llm(self):
        """Importa pasos_llm con el venv completo."""
        import importlib
        if "pasos_llm" in sys.modules:
            return sys.modules["pasos_llm"]
        return importlib.import_module("pasos_llm")

    # T6 - devuelve escenarios base intactos cuando Ollama no está disponible
    def test_T6_devuelve_base_si_ollama_no_disponible(self):
        base = self._escenarios_base()
        pl = self._importar_pasos_llm()

        # Parchamos _ollama_disponible en el módulo y el orquestador
        with patch.object(pl, "_ollama_disponible", return_value=False):
            # Forzamos que el orquestador también falle para llegar al fallback final
            with patch.dict("sys.modules", {"llm.orchestrator": None}):
                resultado = pl.enriquecer_escenarios_ollama(
                    base, estilo_data=None, chat_fn=None
                )

        self.assertEqual(len(resultado), 2)
        ids = {e["id"] for e in resultado}
        self.assertIn("E1", ids)
        self.assertIn("E2", ids)

    # T7 - no llama a ollama.chat cuando Ollama no está disponible
    def test_T7_no_llama_a_ollama_cuando_no_disponible(self):
        base = self._escenarios_base()
        pl = self._importar_pasos_llm()

        with patch.object(pl, "_ollama_disponible", return_value=False):
            with patch("ollama.chat") as mock_chat:
                with patch.dict("sys.modules", {"llm.orchestrator": None}):
                    pl.enriquecer_escenarios_ollama(base, estilo_data=None, chat_fn=None)
                mock_chat.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestFaseBGroqFallback(unittest.TestCase):
    """
    Fase B: cuando el orquestador falla Y Ollama no está disponible,
    las funciones usan _llamar_groq directo en lugar de _ollama_chat_con_timeout.
    B1 - generar_desglose_ollama llama a _llamar_groq, no a _ollama_chat_con_timeout
    B2 - revisar_desglose_ollama llama a _llamar_groq, no a _ollama_chat_con_timeout
    B3 - generar_personajes_ollama llama a _llamar_groq, no a _ollama_chat_con_timeout
    """

    def setUp(self):
        ollama_client.reset_disponibilidad()

    def _proyecto_minimo(self):
        return {
            "session_id": "test_b",
            "modo": "nueva_historia",
            "version_elegida": {"titulo": "Test", "sinopsis": "Una historia", "personajes": []},
            "estilo_data": {"nombre": "Fruta Disney", "style_prompt": "3D frutal"},
            "idioma": "es-419",
            "breakdown": {"characters": [{"id": "P1", "nombre": "Fresa", "rol": "protagonista", "rasgo": "heroica", "edad_aparente": "joven"}]},
            "duracion_s": 60,
        }

    def _desglose_minimo_json(self):
        return json.dumps({
            "characters": [{"id": "P1", "nombre": "Fresa", "rol": "protagonista", "rasgo": "heroica"}],
            "hooks": [{"id": "H1", "texto": "¿Lo lograrás?", "categoria": "pregunta", "duracion_s": 3}],
            "scenes": [{"id": "S1", "descripcion": "Intro", "personajes": ["P1"], "encuadre": "plano general", "duracion_s": 6, "dialogo": ""}],
            "has_cta": False,
            "total_seconds": 9,
        })

    # B1 - generar_desglose_ollama: orquestador falla + Ollama no disponible -> _llamar_groq
    def test_B1_orquestador_falla_lanza_runtime_error(self):
        """Si el orquestador falla, generar_desglose_ollama lanza RuntimeError legible (sin Groq)."""
        import pasos_llm as pl
        proyecto = self._proyecto_minimo()
        with patch.object(pl, "_ollama_disponible", return_value=False), \
             patch("llm.orchestrator.call", side_effect=RuntimeError("orq falla")), \
             patch.object(pl, "_llamar_groq", side_effect=AssertionError("Groq no debe llamarse")) as mock_groq:
            with self.assertRaises(RuntimeError) as ctx:
                pl.generar_desglose_ollama(proyecto, chat_fn=None)
        self.assertIn("El desglose no pudo generarse", str(ctx.exception))
        mock_groq.assert_not_called()

    # B2 - revisar_desglose_ollama: orquestador falla + Ollama no disponible -> _llamar_groq
    def test_B2_revisar_desglose_aplica_parches_del_orquestador(self):
        """Sin chat_fn, la revisión usa el orquestador y aplica los parches que devuelve."""
        import pasos_llm as pl
        proyecto = self._proyecto_minimo()
        breakdown = json.loads(self._desglose_minimo_json())
        escena0 = (breakdown.get("scenes") or [{}])[0]
        sid0 = str(escena0.get("id"))
        parches = {"cambios": [{"scene_id": sid0, "campo": "titulo", "valor": "Nuevo título"}]}

        class _Resp:
            parsed_json = parches

        with patch("llm.orchestrator.call", return_value=_Resp()) as mock_call, \
             patch.object(pl, "_llamar_groq", side_effect=AssertionError("Groq directo no debe usarse")) as mock_groq, \
             patch.object(_ollama_mod, "chat") as mock_ollama_chat:
            resultado = pl.revisar_desglose_ollama(breakdown, "Cambia el título", proyecto, chat_fn=None)
        mock_call.assert_called_once()
        mock_groq.assert_not_called()
        mock_ollama_chat.assert_not_called()
        self.assertIn("scenes", resultado)
        # El parche sobrevive a la normalización: primera escena con nuevo título.
        primera = resultado["scenes"][0]
        self.assertEqual(primera.get("titulo"), "Nuevo título")
        self.assertEqual(str(primera.get("id")), "1")

    # B3 - generar_personajes_ollama: orquestador falla + Ollama no disponible -> _llamar_groq
    def test_B3_generar_personajes_usa_groq_sin_ollama(self):
        import pasos_llm as pl
        proyecto = self._proyecto_minimo()
        personajes_json = json.dumps({
            "personajes": [{"id": "P1", "nombre": "Fresa", "rol": "protagonista", "rasgo_visual": "roja brillante", "apariencia": "pequeña fresa 3D", "vestuario": "capa roja", "expresiones": "alegre", "ancla_consistencia": "cuerpo esférico rojo, ojos grandes verdes", "reglas_continuidad": ["color rojo siempre"], "prompt_visual_final": "fresa 3D alegre"}],
            "nota_coherencia_grupal": "todos frutas 3D",
        })
        with patch.object(pl, "_ollama_disponible", return_value=False), \
             patch("llm.orchestrator.call", side_effect=RuntimeError("orq falla")), \
             patch.object(pl, "_llamar_groq", return_value=personajes_json) as mock_groq, \
             patch.object(_ollama_mod, "chat") as mock_ollama_chat:
            fichas, nota = pl.generar_personajes_ollama(proyecto, chat_fn=None)
        mock_groq.assert_called_once()
        mock_ollama_chat.assert_not_called()
        self.assertGreater(len(fichas), 0)
        self.assertIsInstance(nota, str)
