"""
Bot de Telegram para TikTok AI Kit.
Usa la API REST para generar guiones de videos.

Deploy en Railway como servicio worker.
"""
import os
import sys
import time
import json
import asyncio
from datetime import datetime
from pathlib import Path
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)
import requests

# Configurar imports compartidos
sys.path.insert(0, str(Path(__file__).parent / "src"))
from shared_imports import setup_imports
setup_imports()

# Configurar logging estructurado (Fase 4 - A3)
from logging_config import setup_logging
logger = setup_logging("bot", level=os.getenv("LOG_LEVEL", "INFO"))

# Configuración
API_URL = os.getenv("API_URL", "http://localhost:8080/api")
API_KEY = os.getenv("API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


# ---------------------------------------------------------------------------
# Helpers API
# ---------------------------------------------------------------------------

def api_request(method: str, endpoint: str, **kwargs):
    """Wrapper para requests a la API con manejo de errores."""
    headers = {"Authorization": f"Bearer {API_KEY}"}
    url = f"{API_URL}{endpoint}"
    
    try:
        if method == "GET":
            response = requests.get(url, headers=headers, timeout=30, **kwargs)
        elif method == "POST":
            response = requests.post(url, headers=headers, timeout=30, **kwargs)
        else:
            return None, f"Método {method} no soportado"
        
        if response.status_code >= 400:
            error_data = response.json()
            return None, error_data.get("message", "Error desconocido")
        
        return response.json(), None
        
    except requests.exceptions.Timeout:
        return None, "⏱️ Timeout: la API tardó demasiado"
    except requests.exceptions.ConnectionError:
        return None, "🔌 Error de conexión con la API"
    except Exception as e:
        return None, f"❌ Error: {str(e)}"


async def poll_job_status(job_id: str, max_attempts: int = 24) -> tuple:
    """
    Polling del estado de un job (5 seg x 24 = 2 min).
    
    Returns:
        (data, error) - data si completó, error si falló o timeout
    """
    for _ in range(max_attempts):
        await asyncio.sleep(5)
        
        data, error = api_request("GET", f"/videos/{job_id}")
        
        if error:
            return None, error
        
        if data["status"] == "completed":
            return data, None
        elif data["status"] == "failed":
            return None, data.get("error", "Error desconocido")
    
    return None, "⏱️ Timeout: el video tardó más de 2 minutos"


# ---------------------------------------------------------------------------
# Comandos
# ---------------------------------------------------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /start - Bienvenida."""
    user = update.effective_user
    
    logger.info(
        "command_start",
        user_id=user.id,
        username=user.username,
        first_name=user.first_name
    )
    
    await update.message.reply_text(
        f"👋 ¡Hola {user.first_name}!\n\n"
        f"🎬 Soy el bot de **TikTok AI Kit**.\n"
        f"Genero guiones virales para TikTok con IA.\n\n"
        f"**Comandos disponibles:**\n"
        f"/generar <idea> - Generar guion\n"
        f"/status <job_id> - Ver estado de un job\n"
        f"/metricas - Ver stats de la API\n"
        f"/ayuda - Más información"
    )


async def ayuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /ayuda - Instrucciones."""
    await update.message.reply_text(
        "📚 **Guía de uso**\n\n"
        "**1. Generar guion:**\n"
        "`/generar Receta rápida de brownies`\n\n"
        "El bot generará:\n"
        "• Historia con 8-12 escenas\n"
        "• Prompts para cada frame\n"
        "• Título viral\n"
        "• Duración estimada\n\n"
        "**2. Ver estado:**\n"
        "`/status abc123...`\n\n"
        "**3. Métricas:**\n"
        "`/metricas` - Stats de la API\n\n"
        "**Tiempo de generación:** 15-30 segundos\n"
        "**Idioma:** Español (por defecto)",
        parse_mode="Markdown"
    )


async def generar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /generar <prompt> - Generar guion."""
    
    user = update.effective_user
    
    if not context.args:
        logger.warning("command_generar_no_args", user_id=user.id)
        await update.message.reply_text(
            "❌ Falta el prompt.\n\n"
            "**Uso:** `/generar <tu idea>`\n"
            "**Ejemplo:** `/generar Receta de pizza napolitana`",
            parse_mode="Markdown"
        )
        return
    
    prompt = " ".join(context.args)
    
    logger.info(
        "command_generar",
        user_id=user.id,
        username=user.username,
        prompt_length=len(prompt)
    )
    
    # Validar longitud
    if len(prompt) < 10:
        logger.warning("prompt_too_short", user_id=user.id, length=len(prompt))
        await update.message.reply_text(
            "❌ El prompt es muy corto. Mínimo 10 caracteres."
        )
        return
    
    if len(prompt) > 500:
        logger.warning("prompt_too_long", user_id=user.id, length=len(prompt))
        await update.message.reply_text(
            "❌ El prompt es muy largo. Máximo 500 caracteres."
        )
        return
    
    # Enviar a la API
    msg = await update.message.reply_text(
        "🎬 Generando tu guion...\n"
        "⏱️ Esto toma 15-30 segundos"
    )
    
    data, error = api_request(
        "POST",
        "/videos/generate",
        json={
            "mode": "nueva_historia",
            "prompt": prompt,
            "language": "es",
            "duration": 30,
            "aspect_ratio": "9:16"
        }
    )
    
    if error:
        await msg.edit_text(f"❌ Error al crear job:\n{error}")
        return
    
    job_id = data["job_id"]
    
    # Polling de estado
    await msg.edit_text(
        f"✅ Job creado: `{job_id[:8]}...`\n"
        f"⏳ Esperando resultado...",
        parse_mode="Markdown"
    )
    
    result, error = await poll_job_status(job_id)
    
    if error:
        await msg.edit_text(
            f"❌ **Error:**\n{error}\n\n"
            f"Job ID: `{job_id}`\n"
            f"Usa `/status {job_id}` para revisar.",
            parse_mode="Markdown"
        )
        return
    
    # Parsear resultado
    request_data = json.loads(result.get("request_data", "{}"))
    
    # Extraer info (depende de lo que devuelva tu API)
    escenas_count = "N/A"
    titulo = request_data.get("prompt", "Sin título")
    duracion = request_data.get("duration", 30)
    
    # Mensaje de éxito
    await msg.edit_text(
        f"✅ **¡Guion generado!**\n\n"
        f"🎬 **Título:** {titulo}\n"
        f"📖 **Escenas:** {escenas_count}\n"
        f"⏱️ **Duración:** {duracion}s\n"
        f"🆔 **Job ID:** `{job_id[:8]}...`\n\n"
        f"📄 Descargando JSON...",
        parse_mode="Markdown"
    )
    
    # Enviar JSON completo
    json_content = json.dumps(result, indent=2, ensure_ascii=False)
    
    await update.message.reply_document(
        document=json_content.encode("utf-8"),
        filename=f"guion_{job_id[:8]}.json",
        caption="📦 Guion completo en JSON"
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /status <job_id> - Ver estado de un job."""
    
    if not context.args:
        await update.message.reply_text(
            "❌ Falta el Job ID.\n\n"
            "**Uso:** `/status <job_id>`",
            parse_mode="Markdown"
        )
        return
    
    job_id = context.args[0]
    
    msg = await update.message.reply_text("🔍 Consultando estado...")
    
    data, error = api_request("GET", f"/videos/{job_id}")
    
    if error:
        await msg.edit_text(f"❌ Error:\n{error}")
        return
    
    # Formatear estado
    status_emoji = {
        "pending": "⏳",
        "processing": "⚙️",
        "completed": "✅",
        "failed": "❌"
    }
    
    emoji = status_emoji.get(data["status"], "❓")
    
    await msg.edit_text(
        f"{emoji} **Estado:** {data['status']}\n\n"
        f"🆔 **Job ID:** `{job_id[:8]}...`\n"
        f"📅 **Creado:** {data['created_at']}\n"
        f"🔄 **Actualizado:** {data['updated_at']}\n\n"
        f"{'✅ **Completado:** ' + data['completed_at'] if data.get('completed_at') else ''}"
        f"{'❌ **Error:** ' + data['error'] if data.get('error') else ''}",
        parse_mode="Markdown"
    )
    
    # Si está completado, ofrecer descargar
    if data["status"] == "completed":
        keyboard = [
            [InlineKeyboardButton("📄 Descargar JSON", callback_data=f"download_{job_id}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            "¿Descargar el guion?",
            reply_markup=reply_markup
        )


async def metricas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /metricas - Ver stats de la API."""
    
    msg = await update.message.reply_text("📊 Consultando métricas...")
    
    data, error = api_request("GET", "/metrics/overview?days=7")
    
    if error:
        await msg.edit_text(f"❌ Error:\n{error}")
        return
    
    # Formatear métricas
    total = data.get("total_requests", 0)
    latency = data.get("avg_latency_ms", 0)
    success_rate = data.get("success_rate", 0) * 100
    
    providers = data.get("providers", [])
    top_provider = providers[0] if providers else {"provider": "N/A", "total_requests": 0}
    
    await msg.edit_text(
        f"📊 **Métricas (últimos 7 días)**\n\n"
        f"📈 **Total requests:** {total:,}\n"
        f"⏱️ **Latencia promedio:** {latency:.0f} ms\n"
        f"✅ **Tasa de éxito:** {success_rate:.1f}%\n\n"
        f"🔌 **Top provider:** {top_provider['provider'].title()}\n"
        f"📊 **Requests:** {top_provider.get('total_requests', 0):,}",
        parse_mode="Markdown"
    )


# ---------------------------------------------------------------------------
# Callbacks (botones inline)
# ---------------------------------------------------------------------------

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja callbacks de botones inline."""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data.startswith("download_"):
        job_id = data.replace("download_", "")
        
        # Consultar job
        result, error = api_request("GET", f"/videos/{job_id}")
        
        if error:
            await query.edit_message_text(f"❌ Error:\n{error}")
            return
        
        # Enviar JSON
        json_content = json.dumps(result, indent=2, ensure_ascii=False)
        
        await query.message.reply_document(
            document=json_content.encode("utf-8"),
            filename=f"guion_{job_id[:8]}.json",
            caption="📦 Guion completo"
        )
        
        await query.edit_message_text("✅ Guion enviado")


# ---------------------------------------------------------------------------
# Manejo de errores
# ---------------------------------------------------------------------------

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja errores globales."""
    logger.error(f"Error: {context.error}")
    
    if update and update.message:
        await update.message.reply_text(
            "❌ Ocurrió un error interno.\n"
            "Intenta de nuevo en unos segundos."
        )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    """Iniciar el bot."""
    
    if not TELEGRAM_BOT_TOKEN:
        logger.error("❌ TELEGRAM_BOT_TOKEN no configurado")
        return
    
    if not API_KEY:
        logger.error("api_key_not_configured")
        return
    
    logger.info("bot_starting", api_url=API_URL)
    
    # Crear app
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Comandos
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("ayuda", ayuda))
    app.add_handler(CommandHandler("generar", generar))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("metricas", metricas))
    
    # Callbacks
    app.add_handler(CallbackQueryHandler(button_callback))
    
    # Error handler
    app.add_error_handler(error_handler)
    
    # Iniciar polling
    logger.info("bot_polling_started")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
