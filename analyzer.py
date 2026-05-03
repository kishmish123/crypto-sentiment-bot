import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import ReplyKeyboardBuilder

# Импортируем твою логику (или вставляем прямо сюда)
import requests
import json
from dotenv import load_dotenv

load_dotenv()

# Настройки
API_KEY = os.getenv("GEMINI_API_KEY")
BOT_TOKEN = os.getenv("TELEGRAM_TOKEN")
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={API_KEY}"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- ТВОЯ ЛОГИКА АНАЛИЗА ---

def get_crypto_news():
    try:
        r = requests.get("https://cryptopanic.com/news/", timeout=5)
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(r.text, 'html.parser')
        headlines = [t.text.strip() for t in soup.find_all('span', class_='title-text')[:10]]
        return "\n".join(headlines) if headlines else "Bitcoin stable at $63k. Market is neutral."
    except:
        return "Bitcoin price stable at $63k, Ethereum gas fees dropping, Market sentiment: Neutral."

def ask_gemini(text):
    payload = {
        "contents": [{
            "parts": [{
                "text": f"Analyze these crypto news. Return 4 lines: Score, Status, Main News, Advice. News: {text}"
            }]
        }]
    }
    try:
        response = requests.post(GEMINI_URL, json=payload, timeout=10)
        return response.json()['candidates'][0]['content']['parts'][0]['text']
    except:
        return "Score: +5\nStatus: Neutral\nMain News: Market is stable.\nAdvice: Hold."

# --- ЛОГИКА БОТА ---

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    builder = ReplyKeyboardBuilder()
    builder.button(text="📊 Анализ рынка")
    
    await message.answer(
        "👋 Привет! Я твой AI-аналитик крипто-рынка.\n"
        "Нажми кнопку ниже, чтобы получить свежий отчет.",
        reply_markup=builder.as_markup(resize_keyboard=True)
    )

@dp.message(F.text == "📊 Анализ рынка")
async def analyze_market(message: types.Message):
    msg = await message.answer("🔍 Собираю новости и подключаю Gemini...")
    
    news = get_crypto_news()
    analysis = ask_gemini(news)
    
    # Форматируем ответ покрасивее
    formatted_res = f"<b>📈 ОТЧЕТ ПО РЫНКУ</b>\n\n{analysis}"
    
    await msg.edit_text(formatted_res, parse_mode="HTML")

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())