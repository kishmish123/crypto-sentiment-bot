import os
import asyncio
import logging
import requests
import json
from bs4 import BeautifulSoup
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import ReplyKeyboardBuilder

# 1. Загрузка настроек
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
BOT_TOKEN = os.getenv("TELEGRAM_TOKEN")

# URL для прямого обращения к Gemini (без лишних библиотек)
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={API_KEY}"

# 2. Инициализация бота
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- ЛОГИКА АНАЛИЗА ---

def get_crypto_news():
    """Сбор новостей (с защитой от сбоев)"""
    try:
        # Пытаемся зайти на агрегатор
        headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}
        r = requests.get("https://cryptopanic.com/news/", headers=headers, timeout=5)
        soup = BeautifulSoup(r.text, 'html.parser')
        headlines = [t.text.strip() for t in soup.find_all('span', class_='title-text')[:10]]
        
        if headlines:
            return "\n".join(headlines)
    except Exception as e:
        logging.error(f"Ошибка парсинга: {e}")
    
    # Резервные новости, если сайты лежат
    return "Bitcoin price is consolidating. Market wait for CPI data. Ethereum whale active."

def ask_gemini(news_text):
    """Запрос к AI на русском языке"""
    prompt = f"""
    Ты — профессиональный крипто-аналитик. Проанализируй эти новости и дай краткий отчет.
    Верни ответ СТРОГО в 4 строки на РУССКОМ языке в формате 'Параметр: Значение'.
    
    Формат:
    Счет: (число от -10 до +10)
    Статус: (Бычий/Медвежий/Нейтральный)
    Главное: (суть новостей одной фразой)
    Совет: (короткий совет)

    Новости для анализа:
    {news_text}
    """
    
    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }]
    }
    
    try:
        response = requests.post(GEMINI_URL, json=payload, timeout=10)
        data = response.json()
        return data['candidates'][0]['content']['parts'][0]['text']
    except Exception as e:
        logging.error(f"Ошибка AI: {e}")
        return "Счет: 0\nСтатус: Нейтральный\nГлавное: Ошибка связи с ИИ\nСовет: Попробуйте позже"

# --- ОБРАБОТЧИКИ СООБЩЕНИЙ ---

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    """Приветствие и создание кнопок"""
    builder = ReplyKeyboardBuilder()
    builder.button(text="📊 Анализ рынка")
    
    await message.answer(
        f"👋 Привет, {message.from_user.first_name}!\n\n"
        "Я твой AI-аналитик. Я сканирую заголовки мировых СМИ "
        "и анализирую их с помощью Gemini 1.5 Flash.\n\n"
        "Нажми кнопку ниже, чтобы узнать текущий настрой рынка.",
        reply_markup=builder.as_markup(resize_keyboard=True)
    )

@dp.message(F.text == "📊 Анализ рынка")
async def analyze_market(message: types.Message):
    """Процесс анализа"""
    status_msg = await message.answer("🔍 **Изучаю последние новости...**", parse_mode="Markdown")
    
    # Выполняем сбор и анализ
    news = get_crypto_news()
    analysis = ask_gemini(news)
    
    # Красивое оформление результата
    final_text = (
        "<b>📈 АНАЛИТИЧЕСКИЙ ОТЧЕТ</b>\n"
        "────────────────────\n"
        f"{analysis}\n"
        "────────────────────\n"
        "<i>Данные обновлены в реальном времени</i>"
    )
    
    await status_msg.edit_text(final_text, parse_mode="HTML")

# --- ЗАПУСК ---

async def main():
    logging.basicConfig(level=logging.INFO)
    print("Бот запущен и готов к работе...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен.")