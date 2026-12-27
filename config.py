# -*- coding: utf-8 -*-
import os

# === Токены и ID ===
BOT_TOKEN = os.environ.get("BOT_TOKEN")
OWNER_ID = 8502858396
OWNER_USERNAME = "ysorn"  # оставляем для совместимости, но проверки — по OWNER_ID

# === Каналы обязательной подписки ===
CHANNEL_ID = -1004412177691
CHANNEL_LINK = "https://t.me/+MV9rTn9A6L1hNGNi"
CHANNEL2_ID = -1004352527456
CHANNEL2_LINK = "https://t.me/+c4vcjrWNlltmODg6"

# === Оплата ===
# RUB — редирект в ЛС к @bkknaz
RUB_MANAGER_USERNAME = "bkknaz"
RUB_MANAGER_LINK = f"https://t.me/{RUB_MANAGER_USERNAME}"
RUB_MANAGER_PREFILL = "Привет, хочу купить подписку за рубли"

PRICES = {
    "1month":  {"rub": 100,  "stars": 65,  "days": 30,  "label": "1 месяц"},
    "6months": {"rub": 599,  "stars": 390, "days": 180, "label": "6 месяцев"},
    "1year":   {"rub": 1199, "stars": 780, "days": 365, "label": "1 год"},
}

# === Триал ===
TRIAL_DAYS = 7

# === Модерация ===
WARN_LIMIT = 5
WARN_MUTE_MINUTES = 60

# === Render / WebApp ===
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://bot-7ifx.onrender.com").rstrip("/")
WEBAPP_URL = f"{RENDER_URL}/webapp"
PORT = int(os.environ.get("PORT", 10000))

# === БД ===
DB_PATH = os.environ.get("DB_PATH", "bot.db")

# === Прочее ===
CACHE_LIMIT = 200
DEDUP_WINDOW = 5
DELETED_BY_BOT_TTL = 10
SPAM_MAX = 20
SPAM_DELAY = 0.3
