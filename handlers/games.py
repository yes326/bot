# -*- coding: utf-8 -*-
import logging
import random
from aiogram import Router, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from handlers.business import delete_cmd, send_confirm

router = Router()

rps_games = {}
ttt_games = {}
wordle_games = {}

RPS_WINS = {"камень": "ножницы", "ножницы": "бумага", "бумага": "камень"}
RPS_EMOJI = {"камень": "🪨", "ножницы": "✂️", "бумага": "📄"}
RPS_KB = InlineKeyboardMarkup(inline_keyboard=[[
    InlineKeyboardButton(text="🪨 Камень", callback_data="rps_камень"),
    InlineKeyboardButton(text="✂️ Ножницы", callback_data="rps_ножницы"),
    InlineKeyboardButton(text="📄 Бумага", callback_data="rps_бумага"),
]])

WORDLE_WORDS = [
    "котлета", "собака", "молоко", "корова", "ракета",
    "музыка", "помидор", "карандаш", "телефон", "колбаса",
    "берёза", "дерево", "работа", "природа", "человек",
    "звезда", "планета", "машина", "дорога", "книга",
]


def ttt_kb(cid):
    g = ttt_games.get(cid)
    if not g:
        return None
    b = g["board"]
    rows = []
    for r in range(3):
        row = []
        for c in range(3):
            i = r * 3 + c
            row.append(InlineKeyboardButton(
                text=b[i] if b[i] != " " else "·",
                callback_data=f"ttt_{cid}_{i}"))
        rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def ttt_w(b):
    for a, c, d in [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]]:
        if b[a] != " " and b[a] == b[c] == b[d]:
            return b[a]
    return "draw" if " " not in b else None


def wordle_r(g):
    out = [
        "🎯 <b>Wordle</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        f"Слово из <b>{len(g['word'])}</b> букв. Попыток: <b>{g['tries']}</b>",
        "",
    ]
    for guess, marks in g["history"]:
        line = ""
        for i, ch in enumerate(guess):
            if marks[i] == "G":
                line += f"🟩{ch.upper()}"
            elif marks[i] == "Y":
                line += f"🟨{ch.upper()}"
            else:
                line += f"⬜{ch.upper()}"
        out.append(line)
    out += ["", "━━━━━━━━━━━━━━━━━━━━"]
    return "\n".join(out)


def wordle_m(w, g):
    marks = ["B"] * len(w)
    used = [False] * len(w)
    for i in range(len(w)):
        if g[i] == w[i]:
            marks[i] = "G"
            used[i] = True
    for i in range(len(w)):
        if marks[i] == "G":
            continue
        for j in range(len(w)):
            if not used[j] and g[i] == w[j]:
                marks[i] = "Y"
                used[j] = True
                break
    return "".join(marks)


async def handle_game_command(bot, message, cid, conn, owner_id, cmd, parts):
    """Обрабатывает игровые команды. Возвращает True, если обработано."""

    # === .rps ===
    if cmd == ".rps":
        await delete_cmd(bot, message)
        rps_games[cid] = {"created": True}
        try:
            await bot.send_message(
                cid,
                "✊ <b>Камень-Ножницы-Бумага</b>\nВыбери свой ход:",
                business_connection_id=conn,
                reply_markup=RPS_KB)
        except Exception as e:
            logging.error(f"rps: {e}")
        return True

    # === .ttt ===
    if cmd == ".ttt":
        await delete_cmd(bot, message)
        ttt_games[cid] = {"board": [" "] * 9, "turn": "X"}
        try:
            await bot.send_message(
                cid,
                "❌⭕ <b>Крестики-нолики</b>\nТвой ход — <b>X</b>:",
                business_connection_id=conn,
                reply_markup=ttt_kb(cid))
        except Exception as e:
            logging.error(f"ttt: {e}")
        return True

    # === .wordle ===
    if cmd == ".wordle":
        await delete_cmd(bot, message)
        if len(parts) > 1:
            # Попытка угадать слово
            g = wordle_games.get(cid)
            if not g:
                await send_confirm(bot, cid, "❌ Игра не начата. Напиши <code>.wordle</code>", conn, sec=10)
                return True
            guess = parts[1].lower()
            if len(guess) != len(g["word"]):
                await send_confirm(bot, cid, f"❌ Нужно {len(g['word'])} букв", conn, sec=5)
                return True
            marks = wordle_m(g["word"], guess)
            g["history"].append((guess, marks))
            g["tries"] -= 1
            if guess == g["word"]:
                await send_confirm(
                    bot, cid,
                    f"🎉 <b>Победа!</b>\nСлово: <b>{g['word'].upper()}</b>\n\n" + wordle_r(g),
                    conn, sec=30)
                wordle_games.pop(cid, None)
                return True
            if g["tries"] <= 0:
                await send_confirm(
                    bot, cid,
                    f"💀 <b>Проигрыш.</b>\nСлово было: <b>{g['word'].upper()}</b>\n\n" + wordle_r(g),
                    conn, sec=30)
                wordle_games.pop(cid, None)
                return True
            await send_confirm(bot, cid, wordle_r(g), conn, sec=60)
            return True
        # Новая игра
        word = random.choice(WORDLE_WORDS)
        wordle_games[cid] = {"word": word, "tries": 5, "history": []}
        await send_confirm(
            bot, cid,
            wordle_r(wordle_games[cid]) + "\n\n<i>Пиши: .wordle слово</i>",
            conn, sec=60)
        return True

    return False
