"""
Bot de Telegram con soporte para Webhooks (más eficiente que polling)
Para producción en Railway con dominio público
"""
import os
import logging
from typing import Optional
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# Configuración
API_URL = os.getenv("API_URL", "https://tiktok-ai-kit.railway.app/api")
API_KEY = os.getenv("API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# Webhook config (Railway proporciona estos valores)
WEBHOOK_URL = os.getenv("WEBHOOK_URL")  # https://telegram-bot-xxx.railway.app
WEBHOOK_PORT = int(os.getenv("PORT", 8080))  # Railway asigna PORT automáticamente
WEBHOOK_PATH = "/webhook"

# Logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


# ============================================================================
# NOTA: Las funciones de comandos son IDÉNTICAS a telegram_bot.py
# (generar, status, idioma, metricas, etc.)
# Las importo desde el módulo original para no duplicar código
# ============================================================================

try:
    from telegram_bot import (
        call_api,
        start,
        generar,
        status,
        idioma,
        metricas,
        ayuda,
        button_callback
    )
    logger.info("✅ Funciones importadas desde telegram_bot.py")
except ImportError:
    logger.error("❌ No se pudo importar telegram_bot.py")
    logger.error("   Asegúrate de que telegram_bot.py esté en el mismo directorio")
    raise


async def webhook_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /webhook - Info sobre el webhook configurado."""
    if not WEBHOOK_URL:
        await update.message.reply_text(
            "⚠️ *Webhook no configurado*\n\n"
            "Estoy corriendo en modo polling.\n"
            "Para webhooks, configura `WEBHOOK_URL` en Railway.",
            parse_mode="Markdown"
        )
        return
    
    # Obtener info del webhook desde Telegram
    bot_info = await context.bot.get_webhook_info()
    
    msg = (
        "🌐 *Webhook Activo*\n\n"
        f"URL: `{bot_info.url}`\n"
        f"Pending updates: {bot_info.pending_update_count}\n"
        f"Max connections: {bot_info.max_connections}\n"
    )
    
    if bot_info.last_error_date:
        msg += f"\n⚠️ Último error: {bot_info.last_error_message}"
    
    await update.message.reply_text(msg, parse_mode="Markdown")


def main():
    """Inicia el bot en modo webhook o polling según configuración."""
    if not TELEGRAM_BOT_TOKEN:
        logger.error("❌ TELEGRAM_BOT_TOKEN no está configurado")
        return
    
    if not API_KEY:
        logger.error("❌ API_KEY no está configurado")
        return
    
    logger.info(f"🚀 Iniciando bot...")
    logger.info(f"📡 API URL: {API_URL}")
    
    # Crear aplicación
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Registrar comandos (mismos que polling)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("generar", generar))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("idioma", idioma))
    app.add_handler(CommandHandler("metricas", metricas))
    app.add_handler(CommandHandler("ayuda", ayuda))
    app.add_handler(CommandHandler("webhook", webhook_info))
    
    # Registrar callbacks
    app.add_handler(CallbackQueryHandler(button_callback))
    
    # Decidir modo según configuración
    if WEBHOOK_URL:
        # Modo Webhook (producción)
        logger.info("🌐 Modo: WEBHOOK")
        logger.info(f"   URL: {WEBHOOK_URL}{WEBHOOK_PATH}")
        logger.info(f"   Puerto: {WEBHOOK_PORT}")
        
        app.run_webhook(
            listen="0.0.0.0",
            port=WEBHOOK_PORT,
            url_path=WEBHOOK_PATH,
            webhook_url=f"{WEBHOOK_URL}{WEBHOOK_PATH}",
            # Railway no necesita certificado (ya tiene HTTPS)
        )
    else:
        # Modo Polling (desarrollo)
        logger.info("🔄 Modo: POLLING")
        logger.info("   (Para webhooks, configura WEBHOOK_URL)")
        
        app.run_polling(allowed_updates=Update.ALL_TYPES)
    
    logger.info("✅ Bot iniciado. Presiona Ctrl+C para detener.")


if __name__ == "__main__":
    main()
