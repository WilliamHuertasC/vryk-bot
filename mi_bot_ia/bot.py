import os
import logging
import asyncio
import aiohttp
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from dotenv import load_dotenv
from aiogram.filters import CommandStart, Command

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

# URL Oficial corregida con /v1beta/models/
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent?key={GEMINI_KEY}"
print(f"📌 URL CARGADA: {GEMINI_URL}")

PROMPT_SISTEMA = (
    "Eres VRYK, una entidad de inteligencia artificial avanzada, fría, directa y de élite. "
    "Tu propósito es asistir a ingenieros de software. No uses rodeos, sé conciso y técnico. "
    "Formatea siempre tu código de forma limpia usando bloques de Markdown."
)
@dp.message(Command("reset"))
async def cmd_reset(message: types.Message):
    user_id = message.from_user.id
    USUARIOS_MEMORIA[user_id] = []
    await message.reply("🗑️ **Memoria de VRYK formateada.** Listo para un nuevo hilo de trabajo.")

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    
    # Reiniciar historial del usuario
    USUARIOS_MEMORIA[user_id] = []
    
    await message.reply(
        "👁‍🗨 **NÚCLEO VRYK: OPERATIVO (VÍA API REST)**\n"
        "Historial indexado sin dependencias del sistema.\n"
        "Despliega tus consultas."
    )

@dp.message()
async def handle_vryk_brain(message: types.Message):
    user_id = message.from_user.id
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    
    if user_id not in USUARIOS_MEMORIA:
        USUARIOS_MEMORIA[user_id] = []
        
    historial = USUARIOS_MEMORIA[user_id]
    historial.append({"role": "user", "parts": [{"text": message.text}]})
    
    # Payload con instrucción de sistema integrada
    payload = {
        "system_instruction": {
            "parts": [{"text": PROMPT_SISTEMA}]
        },
        "contents": historial
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(GEMINI_URL, json=payload) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    texto_ia = data['candidates'][0]['content']['parts'][0]['text']
                    
                    historial.append({"role": "model", "parts": [{"text": texto_ia}]})
                    
                    # Se intenta responder con Markdown; si falla por formateo del texto, se envía en plano
                    try:
                        await message.reply(texto_ia, parse_mode="Markdown")
                    except Exception:
                        await message.reply(texto_ia)
                else:
                    error_text = await resp.text()
                    logging.error(f"Error de API Gemini: {error_text}")
                    await message.reply("❌ Error en la respuesta de la IA. Verifica la respuesta en los logs.")
    except Exception as e:
        logging.error(f"Fallo crítico: {e}")
        await message.reply("❌ Error de conexión de red.")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())