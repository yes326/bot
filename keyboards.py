# -*- coding: utf-8 -*-
from aiogram import types
from aiogram.types import WebAppInfo
from config import CHANNEL_LINK, CHANNEL2_LINK, WEBAPP_URL, PRICES


def main_menu(is_owner=False):
    rows = [
        [types.InlineKeyboardButton(text="📚 Как подключить", callback_data="howto_connect")],
        [types.InlineKeyboardButton(text="📖 Команды", callback_data="cmd_list")],
        [types.InlineKeyboardButton(text="💎 Подписка", callback_data="sub_menu")],
        [types.InlineKeyboardButton(text="👥 Пригласить друга", callback_data="ref_menu")],
        [types.InlineKeyboardButton(text="⚙️ Настройки", web_app=WebAppInfo(url=WEBAPP_URL))],
    ]
    if is_owner:
        rows.insert(0, [types.InlineKeyboardButton(text="👑 Выдать подписку", callback_data="owner_give_sub")])
    return types.InlineKeyboardMarkup(inline_keyboard=rows)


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


def commands_kb(is_owner=False):
    rows = [
        [types.InlineKeyboardButton(text="🔇 .mute", callback_data="cmd_info_.mute"),
         types.InlineKeyboardButton(text="🔊 .unmute", callback_data="cmd_info_.unmute")],
        [types.InlineKeyboardButton(text="⚠️ .warn", callback_data="cmd_info_.warn"),
         types.InlineKeyboardButton(text="✅ .unwarn", callback_data="cmd_info_.unwarn")],
        [types.InlineKeyboardButton(text="ℹ️ .info", callback_data="cmd_info_.info"),
         types.InlineKeyboardButton(text="🌤 .weather", callback_data="cmd_info_.weather")],
        [types.InlineKeyboardButton(text="🌐 .translate", callback_data="cmd_info_.translate"),
         types.InlineKeyboardButton(text="🎲 .roll", callback_data="cmd_info_.roll")],
        [types.InlineKeyboardButton(text="🪙 .coin", callback_data="cmd_info_.coin"),
         types.InlineKeyboardButton(text="🎱 .8ball", callback_data="cmd_info_.8ball")],
        [types.InlineKeyboardButton(text="✊ .rps", callback_data="cmd_info_.rps"),
         types.InlineKeyboardButton(text="❌ .ttt", callback_data="cmd_info_.ttt")],
        [types.InlineKeyboardButton(text="🎯 .wordle", callback_data="cmd_info_.wordle"),
         types.InlineKeyboardButton(text="📨 .spam", callback_data="cmd_info_.spam")],
        [types.InlineKeyboardButton(text="🤖 .avto", callback_data="cmd_info_.avto"),
         types.InlineKeyboardButton(text="🔁 .st", callback_data="cmd_info_.st")],
        [types.InlineKeyboardButton(text="🌐 .angl", callback_data="cmd_info_.angl")],
    ]
    if is_owner:
        rows.append([types.InlineKeyboardButton(
            text="⚙️ .maintenance", callback_data="cmd_info_.maintenance")])
    rows.append([types.InlineKeyboardButton(text="⬅️ Назад", callback_data="back")])
    return types.InlineKeyboardMarkup(inline_keyboard=rows)


# === Меню выдачи подписки (только для владельца) ===
def owner_sub_periods_kb():
    rows = []
    for k, v in PRICES.items():
        rows.append([types.InlineKeyboardButton(
            text=f"👑 {v['label']} ({v['days']} дн.)",
            callback_data=f"owner_give_{k}")])
    rows.append([types.InlineKeyboardButton(text="⬅️ Назад", callback_data="back")])
    return types.InlineKeyboardMarkup(inline_keyboard=rows)


def owner_sub_target_kb():
    """Клавиатура после выбора срока: ждём ID/@username в следующем сообщении."""
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="⬅️ Назад", callback_data="owner_give_sub")],
    ])
