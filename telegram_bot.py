"""
Bot de Telegram para TikTok AI Kit
Usa la API REST para generar videos asíncronamente
"""
import os
import time
import json
import logging
from typing import Optional
import requests
from dotenv import load_dotenv

# Cargar variables de .env
load_dotenv()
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

# Logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


def call_api(method: str, endpoint: str, json_data: Optional[dict] = None) -> dict:
    """Llama a la API con manejo de errores."""
    url = f"{API_URL}{endpoint}"
    headers = {}  # Sin auth por ahora
    
    try:
        if method == "GET":
            response = requests.get(url, headers=headers, timeout=30)
        elif method == "POST":
            response = requests.post(url, json=json_data, headers=headers, timeout=30)
        else:
            raise ValueError(f"Método no soportado: {method}")
        
        response.raise_for_status()
        return response.json()
    
    except requests.exceptions.Timeout:
        return {"_api_error": "Timeout al comunicarse con la API"}
    except requests.exceptions.RequestException as e:
        return {"_api_error": f"Error de red: {str(e)}"}
    except Exception as e:
        return {"_api_error": f"Error inesperado: {str(e)}"}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /start - Bienvenida."""
    await update.message.reply_text(
        "🎬 TikTok AI Kit Bot\n\n"
        "Genera guiones de video TikTok con IA.\n\n"
        "Comandos:\n"
        "/generar <idea> - Generar guion\n"
        "/status <job_id> - Ver estado\n"
        "/idioma <es|en> - Cambiar idioma\n"
        "/metricas - Ver estadísticas\n"
        "/ayuda - Más información"
    )


async def generar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /generar - Crear nuevo video."""
    
    # Verificar que la API esté disponible
    if not API_URL or API_URL == "None":
        await update.message.reply_text(
            "⚠️ API no configurada\n\n"
            "El bot está en modo demo.\n"
            "Para generar videos, despliega la API primero.\n\n"
            "Ver: docs/RAILWAY_BOT_DEPLOY.md"
        )
        return
    
    if not context.args:
        await update.message.reply_text(
            "❌ Uso: `/generar <tu idea>`\n\n"
            "Ejemplo: `/generar Receta rápida de brownies`",
            parse_mode="Markdown"
        )
        return
    
    prompt = " ".join(context.args)
    
    # Obtener idioma del usuario (default: español)
    language = context.user_data.get("language", "es")
    
    # Enviar mensaje de inicio
    status_msg = await update.message.reply_text(
        "🎬 Generando tu guion de video...\n"
        "⏱️ Esto toma 15-30 segundos"
    )
    
    # Llamar a la API
    data = call_api(
        "POST",
        "/videos/generate",
        json_data={
            "mode": "nueva_historia",
            "prompt": prompt,
            "language": language,
            "duration": 30
        }
    )
    
    if "_api_error" in data:
        await status_msg.edit_text(f"❌ Error: {data['_api_error']}")
        return
    
    job_id = data.get("job_id")
    
    # Polling de estado (máximo 60 segundos)
    for attempt in range(12):  # 12 intentos x 5 seg
        time.sleep(5)
        
        result = call_api("GET", f"/videos/{job_id}")
        
        if "_api_error" in result:
            await status_msg.edit_text(f"❌ Error: {result['_api_error']}")
            return
        
        status = result.get("status")
        
        if status == "completed":
            # Extraer datos
            historia = result.get("historia", {})
            titulo = result.get("titulo_sugerido", "Sin título")
            escenas = historia.get("escenas", []) if historia else []
            duracion = sum(e.get("duracion_s", 0) for e in escenas)
            
            # Enviar resultado
            await status_msg.edit_text(
                f"✅ *¡Listo!*\n\n"
                f"🎬 *Título:* {titulo}\n"
                f"📖 *Escenas:* {len(escenas)}\n"
                f"⏱️ *Duración:* {duracion}s\n"
                f"🆔 Job ID: `{job_id}`\n\n"
                f"_Enviando JSON completo..._",
                parse_mode="Markdown"
            )
            
            # Enviar JSON como documento
            json_bytes = json.dumps(result, indent=2, ensure_ascii=False).encode()
            await update.message.reply_document(
                document=json_bytes,
                filename=f"video_{job_id[:8]}.json",
                caption=f"📄 Guion completo para: {titulo}"
            )
            
            # Botones de acción
            keyboard = [
                [
                    InlineKeyboardButton("🌍 Traducir", callback_data=f"translate_{job_id}"),
                    InlineKeyboardButton("🔄 Regenerar", callback_data=f"regenerate_{job_id}")
                ]
            ]
            await update.message.reply_text(
                "¿Qué quieres hacer?",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            return
        
        elif status == "failed":
            error_msg = result.get("error", "Error desconocido")
            await status_msg.edit_text(f"❌ *Error al generar:*\n{error_msg}", parse_mode="Markdown")
            return
        
        # Actualizar progreso
        dots = "." * (attempt % 4)
        await status_msg.edit_text(
            f"🎬 Generando{dots}\n"
            f"⏱️ {(attempt + 1) * 5}s / 60s"
        )
    
    # Timeout
    await status_msg.edit_text(
        f"⏱️ *Timeout*\n\n"
        f"El trabajo continúa en background.\n"
        f"Revisa con: `/status {job_id}`",
        parse_mode="Markdown"
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /status - Consultar estado de un trabajo."""
    if not context.args:
        await update.message.reply_text(
            "❌ Uso: `/status <job_id>`",
            parse_mode="Markdown"
        )
        return
    
    job_id = context.args[0]
    
    result = call_api("GET", f"/videos/{job_id}")
    
    if "_api_error" in result:
        await update.message.reply_text(f"❌ Error: {result['_api_error']}")
        return
    
    status_text = result.get("status")
    created_at = result.get("created_at", "")
    
    # Emojis por estado
    status_emoji = {
        "pending": "⏳",
        "processing": "⚙️",
        "completed": "✅",
        "failed": "❌"
    }
    
    emoji = status_emoji.get(status_text, "❓")
    
    msg = f"{emoji} *Estado:* {status_text}\n"
    msg += f"🕒 *Creado:* {created_at}\n"
    
    if status_text == "completed":
        titulo = result.get("titulo_sugerido", "Sin título")
        msg += f"\n🎬 *Título:* {titulo}"
    
    elif status_text == "failed":
        error = result.get("error", "")
        msg += f"\n❌ *Error:* {error}"
    
    await update.message.reply_text(msg, parse_mode="Markdown")


async def idioma(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /idioma - Cambiar idioma de generación."""
    if not context.args or context.args[0] not in ["es", "en"]:
        current = context.user_data.get("language", "es")
        await update.message.reply_text(
            f"🌍 *Idioma actual:* {current}\n\n"
            f"Uso: `/idioma <es|en>`\n"
            f"Ejemplo: `/idioma en`",
            parse_mode="Markdown"
        )
        return
    
    new_lang = context.args[0]
    context.user_data["language"] = new_lang
    
    lang_names = {"es": "Español 🇪🇸", "en": "English 🇬🇧"}
    
    await update.message.reply_text(
        f"✅ Idioma cambiado a: *{lang_names[new_lang]}*",
        parse_mode="Markdown"
    )


async def metricas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /metricas - Ver estadísticas de la API."""
    result = call_api("GET", "/metrics/overview")
    
    if "_api_error" in result:
        await update.message.reply_text(f"❌ Error: {result['_api_error']}")
        return
    
    # Extraer métricas
    total_requests = result.get("total_requests", 0)
    success_rate = result.get("success_rate", 0) * 100
    avg_duration = result.get("avg_generation_time_seconds", 0)
    cache_hits = result.get("cache_hits", 0)
    cache_misses = result.get("cache_misses", 0)
    
    cache_rate = 0
    if cache_hits + cache_misses > 0:
        cache_rate = (cache_hits / (cache_hits + cache_misses)) * 100
    
    msg = (
        "📊 *Métricas de la API*\n\n"
        f"📈 Total requests: {total_requests}\n"
        f"✅ Tasa de éxito: {success_rate:.1f}%\n"
        f"⏱️ Tiempo promedio: {avg_duration:.1f}s\n"
        f"💾 Cache hit rate: {cache_rate:.1f}%\n"
    )
    
    await update.message.reply_text(msg, parse_mode="Markdown")


async def ayuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /ayuda - Información detallada."""
    await update.message.reply_text(
        "📖 *Guía de uso*\n\n"
        "*Generar un guion:*\n"
        "`/generar Receta de brownies fácil`\n"
        "El bot te responde en 15-30s con el guion completo en JSON.\n\n"
        "*Ver estado de un trabajo:*\n"
        "`/status abc12345`\n\n"
        "*Cambiar idioma:*\n"
        "`/idioma en` (español o inglés)\n\n"
        "*Ver estadísticas:*\n"
        "`/metricas`\n\n"
        "🎬 *¿Qué es un guion?*\n"
        "Es un JSON con:\n"
        "• Historia dividida en escenas\n"
        "• Prompts para generar imágenes\n"
        "• Desglose de personajes\n"
        "• Duración y timing\n\n"
        "Luego usas ese JSON para producir el video final.",
        parse_mode="Markdown"
    )


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja callbacks de botones inline."""
    query = update.callback_query
    await query.answer()
    
    action, job_id = query.data.split("_", 1)
    
    if action == "translate":
        # Obtener el video original
        result = call_api("GET", f"/videos/{job_id}")
        
        if "error" in result or result.get("status") != "completed":
            await query.edit_message_text("❌ No se pudo obtener el video original")
            return
        
        # Determinar idioma opuesto
        original_lang = result.get("language", "es")
        new_lang = "en" if original_lang == "es" else "es"
        
        await query.edit_message_text(
            f"🌍 Traduciendo a {'inglés' if new_lang == 'en' else 'español'}...\n"
            "⏱️ Esto toma 15-30 segundos"
        )
        
        # Generar traducción
        prompt = result.get("prompt_original", "")
        
        translate_data = call_api(
            "POST",
            "/videos/generate",
            json_data={
                "mode": "nueva_historia",
                "prompt": prompt,
                "language": new_lang,
                "duration": 30
            }
        )
        
        if "_api_error" in translate_data:
            await query.edit_message_text(f"❌ Error: {translate_data['_api_error']}")
            return
        
        new_job_id = translate_data.get("job_id")
        
        # Esperar resultado
        for _ in range(12):
            time.sleep(5)
            translate_result = call_api("GET", f"/videos/{new_job_id}")
            
            if translate_result.get("status") == "completed":
                titulo = translate_result.get("titulo_sugerido", "Sin título")
                
                await query.edit_message_text(
                    f"✅ *Traducción lista*\n\n"
                    f"🎬 {titulo}\n"
                    f"🆔 `{new_job_id}`",
                    parse_mode="Markdown"
                )
                
                # Enviar JSON
                json_bytes = json.dumps(translate_result, indent=2, ensure_ascii=False).encode()
                await context.bot.send_document(
                    chat_id=query.message.chat_id,
                    document=json_bytes,
                    filename=f"traducido_{new_job_id[:8]}.json"
                )
                return
        
        await query.edit_message_text(
            f"⏱️ Timeout. Usa `/status {new_job_id}`",
            parse_mode="Markdown"
        )
    
    elif action == "regenerate":
        await query.edit_message_text(
            "🔄 Para regenerar, usa:\n"
            f"`/generar <nueva idea>`",
            parse_mode="Markdown"
        )


def main():
    """Inicia el bot."""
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
    
    # Registrar comandos
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("generar", generar))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("idioma", idioma))
    app.add_handler(CommandHandler("metricas", metricas))
    app.add_handler(CommandHandler("ayuda", ayuda))
    
    # Registrar callbacks
    app.add_handler(CallbackQueryHandler(button_callback))
    
    # Iniciar polling
    logger.info("✅ Bot iniciado. Presiona Ctrl+C para detener.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
