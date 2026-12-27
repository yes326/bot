# -*- coding: utf-8 -*-
from aiogram import types
from aiogram.types import WebAppInfo
from config import CHANNEL_LINK, CHANNEL2_LINK, WEBAPP_URL, PRICES

def main_menu():
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="📚 Как подключить", callback_data="howto_connect")],
        [types.InlineKeyboardButton(text="📖 Команды", callback_data="cmd_list")],
        [types.InlineKeyboardButton(text="💎 Подписка", callback_data="sub_menu")],
        [types.InlineKeyboardButton(text="👥 Пригласить друга", callback_data="ref_menu")],
        [types.InlineKeyboardButton(text="⚙️ Настройки", web_app=WebAppInfo(url=WEBAPP_URL))],
    ])

def back_kb():
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="⬅️ Назад", callback_data="back")]
    ])

def subscribe_kb():
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="📢 Подписаться на канал 1", url=CHANNEL_LINK)],
        [types.InlineKeyboardButton(text="📢 Подписаться на канал 2", url=CHANNEL2_LINK)],
        [types.InlineKeyboardButton(text="✅ Проверить", callback_data="check_sub")],
    ])

def plans_kb():
    rows = []
    for k, v in PRICES.items():
        rows.append([types.InlineKeyboardButton(
            text=f"💎 {v['label']} — {v['stars']}⭐ / {v['rub']}₽",
            callback_data=f"pay_{k}")])
    rows.append([types.InlineKeyboardButton(text="🎁 Пробный период", callback_data="trial")])
    rows.append([types.InlineKeyboardButton(text="⬅️ Назад", callback_data="back")])
    return types.InlineKeyboardMarkup(inline_keyboard=rows)

def pay_method_kb(plan_key):
    """Клавиатура выбора способа оплаты (Stars / RUB)."""
    v = PRICES[plan_key]
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(
            text=f"⭐ Оплатить {v['stars']} Stars",
            callback_data=f"stars_{plan_key}")],
        [types.InlineKeyboardButton(
            text=f"💳 Оплатить {v['rub']}₽ (через менеджера)",
            callback_data=f"rub_{plan_key}")],
        [types.InlineKeyboardButton(text="⬅️ Назад", callback_data="sub_menu")],
    ])

def ttt_kb(cid):
    from handlers.games import ttt_games
    g = ttt_games.get(cid)
    if not g:
        return None
    b = g["board"]
    rows = []
    for r in range(3):
        row = []
        for c in range(3):
            i = r * 3 + c
            row.append(types.InlineKeyboardButton(
                text=b[i] if b[i] != " " else "·",
                callback_data=f"ttt_{i}"))
        rows.append(row)
    return types.InlineKeyboardMarkup(inline_keyboard=rows)
