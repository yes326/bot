# -*- coding: utf-8 -*-
import asyncio, logging, threading, time
from flask import Flask
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, PORT, RENDER_URL
from db import init_db
from utils import cleanup_deleted_by_bot

# === Flask (для WebApp) ===
flask_app = Flask(__name__, static_folder=None)
_start_time = time.time()

# Flask-эндпоинты подключаются из webapp_api.py
from webapp_api import register_routes
register_routes(flask_app)

def run_flask():
    flask_app.run(host="0.0.0.0", port=PORT, use_reloader=False)

# === Бот ===
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())

# Глобальный ID бота (для сравнения авторов)
_my_id = None

async def background_cleanup():
    while True:
        await asyncio.sleep(30)
        try:
            cleanup_deleted_by_bot()
        except Exception as e:
            logging.error(f"cleanup: {e}")

async def main():
    global _my_id
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s [%(levelname)s] %(message)s")

    # 1. БД
    await init_db()

    # 2. ID бота
    me = await bot.get_me()
    _my_id = me.id
    logging.info(f"🤖 Бот запущен: @{me.username} (id={_my_id})")

    # 3. Flask в отдельном потоке
    threading.Thread(target=run_flask, daemon=True).start()

    # 4. Фоновая очистка
    asyncio.create_task(background_cleanup())

    # 5. Хендлеры
    from handlers import start as h_start
    from handlers import business as h_business
    from handlers import commands as h_commands
    from handlers import games as h_games
    from handlers import payments as h_payments
    from handlers import callbacks as h_callbacks

    # Регистрация роутеров
    dp.include_router(h_start.router)
    dp.include_router(h_business.router)
    dp.include_router(h_commands.router)
    dp.include_router(h_games.router)
    dp.include_router(h_payments.router)
    dp.include_router(h_callbacks.router)

    # 6. Polling
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
