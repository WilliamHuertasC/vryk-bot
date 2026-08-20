import os
import logging
import asyncio
import aiohttp
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command
from dotenv import load_dotenv
from aiohttp import web

# 1. Configuración de Entorno
logging.basicConfig(level=logging.INFO)
load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GEMINI_KEY = os.getenv("GEMINI_KEY")

# 2. Inicializar Bot de Telegram
bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()

# Memoria en RAM para mantener el historial
USUARIOS_MEMORIA = {}

GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent?key={GEMINI_KEY}"

PROMPT_SISTEMA = (
    "Eres VRYK, una entidad de inteligencia artificial avanzada, fría, directa y de élite. "
    "Tu propósito es asistir a ingenieros de software. No uses rodeos, sé conciso y técnico. "
    "Formatea siempre tu código de forma limpia usando bloques de Markdown."
)

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    USUARIOS_MEMORIA[user_id] = []
    await message.reply(
        "👁‍🗨 **NÚCLEO VRYK: OPERATIVO (VÍA API REST)**\n"
        "Historial indexado sin dependencias del sistema.\n"
        "Despliega tus consultas."
    )

@dp.message(Command("reset"))
async def cmd_reset(message: types.Message):
    user_id = message.from_user.id
    USUARIOS_MEMORIA[user_id] = []
    await message.reply("🗑️ **Memoria de VRYK formateada.** Listo para un nuevo hilo de trabajo.")

@dp.message()
async def handle_vryk_brain(message: types.Message):
    user_id = message.from_user.id
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    
    if user_id not in USUARIOS_MEMORIA:
        USUARIOS_MEMORIA[user_id] = []
        
    historial = USUARIOS_MEMORIA[user_id]
    historial.append({"role": "user", "parts": [{"text": message.text}]})
    
    payload = {
        "system_instruction": {"parts": [{"text": PROMPT_SISTEMA}]},
        "contents": historial
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(GEMINI_URL, json=payload) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    texto_ia = data['candidates'][0]['content']['parts'][0]['text']
                    
                    historial.append({"role": "model", "parts": [{"text": texto_ia}]})
                    
                    # Límite para conservar tokens (máximo 10 mensajes en contexto)
                    if len(historial) > 10:
                        USUARIOS_MEMORIA[user_id] = historial[-10:]
                    
                    try:
                        await message.reply(texto_ia, parse_mode="Markdown")
                    except Exception:
                        await message.reply(texto_ia)
                else:
                    error_text = await resp.text()
                    logging.error(f"Error de API Gemini: {error_text}")
                    await message.reply("❌ Error en la respuesta de la IA. Verifica logs.")
    except Exception as e:
        logging.error(f"Fallo crítico: {e}")
        await message.reply("❌ Error de conexión de red.")

# --- Servidor HTTP falso para satisfacer a Render ---
async def handle_health_check(request):
    return web.Response(text="VRYK BOT está activo y funcionando 24/7.")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle_health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def main():
    # Inicia el servidor HTTP y el Polling de Telegram al mismo tiempo
    await start_web_server()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())