# -*- coding: utf-8 -*-
import os

BOT_TOKEN = os.environ.get("BOT_TOKEN")

# Владелец (ты)
OWNER_ID = 694052357
OWNER_USERNAME = "vkknaz"

# Каналы обязательной подписки
CHANNEL_ID = -1004412177691
CHANNEL_LINK = "https://t.me/+BPZgvxvpPWwxM2Vi"
CHANNEL2_ID = -1004352527456
CHANNEL2_LINK = "https://t.me/+jSWgnLjRpaM0NTVi"

# Менеджер по рублям
RUB_MANAGER_USERNAME = "vkknaz"
RUB_MANAGER_LINK = f"https://t.me/{RUB_MANAGER_USERNAME}"
RUB_MANAGER_PREFILL = "Привет, хочу купить подписку за рубли"

PRICES = {
    "1month":  {"rub": 100,  "stars": 65,  "days": 30,  "label": "1 месяц"},
    "6months": {"rub": 599,  "stars": 390, "days": 180, "label": "6 месяцев"},
    "1year":   {"rub": 1199, "stars": 780, "days": 365, "label": "1 год"},
}

TRIAL_DAYS = 7
WARN_LIMIT = 5
WARN_MUTE_MINUTES = 60

RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://bot-7ifx.onrender.com").rstrip("/")
WEBAPP_URL = f"{RENDER_URL}/webapp"
PORT = int(os.environ.get("PORT", 10000))

DB_PATH = os.environ.get("DB_PATH", "bot.db")

CACHE_LIMIT = 200
DEDUP_WINDOW = 5
DELETED_BY_BOT_TTL = 10
SPAM_MAX = 20
SPAM_DELAY = 0.05

WCODES = {
    0: "☀️ Ясно", 1: "🌤 Преимущественно ясно", 2: "⛅ Переменная облачность",
    3: "☁️ Пасмурно", 45: "🌫 Туман", 48: "🌫 Туман с инеем",
    51: "🌦 Морось слабая", 53: "🌦 Морось", 55: "🌧 Морось сильная",
    61: "🌧 Дождь слабый", 63: "🌧 Дождь", 65: "🌧 Дождь сильный",
    71: "🌨 Снег слабый", 73: "🌨 Снег", 75: "❄️ Снег сильный",
    77: "🌨 Снежные зёрна", 80: "🌦 Ливень слабый", 81: "🌧 Ливень",
    82: "⛈ Ливень сильный", 85: "🌨 Снегопад", 86: "❄️ Снегопад сильный",
    95: "⛈ Гроза", 96: "⛈ Гроза с градом", 99: "⛈ Гроза с сильным градом",
}

EIGHTBALL = [
    "🎱 Да, определенно.", "🎱 Без сомнений.", "🎱 Всё говорит о том, что да.",
    "🎱 Скорее всего, да.", "🎱 Знаки говорят — да.", "🎱 Пока не ясно, попробуй ещё.",
    "🎱 Спроси позже.", "🎱 Лучше не говорить сейчас.", "🎱 Не могу предсказать.",
    "🎱 Сконцентрируйся и спроси снова.", "🎱 Не рассчитывай на это.",
    "🎱 Мой ответ — нет.", "🎱 По моим данным — нет.", "🎱 Весьма сомнительно.",
]

TYPE_STYLES = {
    "bold": ("<b>", "</b>"), "italic": ("<i>", "</i>"),
    "underline": ("<u>", "</u>"), "strike": ("<s>", "</s>"),
    "code": ("<code>", "</code>"), "quote": ("<blockquote>", "</blockquote>"),
    "spoiler": ("<tg-spoiler>", "</tg-spoiler>"),
}
