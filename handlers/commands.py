# -*- coding: utf-8 -*-
import asyncio
import logging
import random
import aiosqlite
from datetime import datetime, timedelta
from aiogram import Router
from aiogram import types

import state
from config import (
    OWNER_ID, OWNER_USERNAME, DB_PATH,
    WARN_LIMIT, WARN_MUTE_MINUTES, SPAM_MAX, SPAM_DELAY,
    EIGHTBALL
)
from db import (
    db_set_mute, db_clear_mute, db_add_warn, db_reset_warn,
)
from utils import get_weather, translate_text
from handlers.business import delete_cmd, send_confirm

router = Router()


def get_target(message, cid):
    if message.reply_to_message and message.reply_to_message.from_user:
        t = message.reply_to_message.from_user
        return t.id, t.full_name
    return cid, "собеседник"


async def broadcast_to_all_users(bot, text):
    sent = 0
    failed = 0
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id FROM users")
        rows = await cur.fetchall()
    for (uid,) in rows:
        try:
            await bot.send_message(uid, text)
            sent += 1
        except Exception as e:
            failed += 1
            err = str(e).lower()
            if "blocked" in err or "deactivated" in err or "chat not found" in err:
                continue
        await asyncio.sleep(0.05)
    return sent, failed


async def handle_command(bot, message: types.Message, cid, conn, owner_id, cmd, parts):
    """Обрабатывает команды. Возвращает True, если команда обработана."""

    # === .maintenance ===
    if cmd == ".maintenance":
        msg_user = message.from_user
        if not (msg_user and msg_user.id == OWNER_ID):
            await delete_cmd(bot, message)
            await send_confirm(bot, cid, "🚫 Только для владельца", conn, sec=5)
            return True
        arg = parts[1].lower() if len(parts) > 1 else ""
        await delete_cmd(bot, message)
        if arg == "on":
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("INSERT OR REPLACE INTO meta (key,value) VALUES ('maintenance','1')")
                await db.commit()
            await send_confirm(bot, cid, "🔧 <b>Тех.работы ВКЛ</b>", conn, sec=5)
            sent, failed = await broadcast_to_all_users(
                bot, "🔧 <b>Технические работы</b>\n\nБот временно недоступен.")
            await send_confirm(bot, cid, f"📢 {sent} ok | {failed} fail", conn, sec=15)
        elif arg == "off":
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("INSERT OR REPLACE INTO meta (key,value) VALUES ('maintenance','0')")
                await db.commit()
            await send_confirm(bot, cid, "✅ <b>Тех.работы ВЫКЛ</b>", conn, sec=5)
            sent, failed = await broadcast_to_all_users(
                bot, "✅ <b>Технические работы завершены</b>\n\nБот снова работает.")
            await send_confirm(bot, cid, f"📢 {sent} ok | {failed} fail", conn, sec=15)
        else:
            await send_confirm(bot, cid, "Использование: <code>.maintenance on/off</code>", conn, sec=10)
        return True

    # === .info ===
    if cmd == ".info":
        await delete_cmd(bot, message)
        t = (message.reply_to_message.from_user
             if message.reply_to_message and message.reply_to_message.from_user else None)
        if t:
            un = f"@{t.username}" if t.username else "—"
            pm = "✅" if getattr(t, "is_premium", False) else "❌"
            await send_confirm(
                bot, cid,
                f"ℹ️ <b>Данные</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 <b>{t.full_name}</b>\n"
                f"🆔 <code>{t.id}</code>\n"
                f"📛 {un}\n"
                f"⭐ {pm}\n"
                f"━━━━━━━━━━━━━━━━━━━━",
                conn, sec=15)
        else:
            try:
                t = await bot.get_chat(cid)
                un = f"@{t.username}" if getattr(t, "username", None) else "—"
                name = getattr(t, "full_name", None) or getattr(t, "first_name", "—")
                await send_confirm(
                    bot, cid,
                    f"ℹ️ <b>Данные собеседника</b>\n"
                    f"━━━━━━━━━━━━━━━━━━━━\n"
                    f"👤 <b>{name}</b>\n"
                    f"🆔 <code>{t.id}</code>\n"
                    f"📛 {un}\n"
                    f"━━━━━━━━━━━━━━━━━━━━",
                    conn, sec=15)
            except Exception as e:
                logging.error(f"info get_chat: {e}")
                await send_confirm(bot, cid, "❌ Не удалось получить данные", conn, sec=5)
        return True

    # === .weather ===
    if cmd == ".weather":
        if len(parts) < 2:
            await delete_cmd(bot, message)
            return True
        city = " ".join(parts[1:])
        await delete_cmd(bot, message)
        try:
            await bot.send_chat_action(
                chat_id=cid, action="typing", business_connection_id=conn)
        except Exception:
            pass
        r = await get_weather(city)
        await send_confirm(bot, cid, r if r else "❌ Город не найден", conn, sec=30)
        return True

    # === .translate ===
    if cmd == ".translate":
        if len(parts) < 2:
            await delete_cmd(bot, message)
            return True
        src = " ".join(parts[1:])
        await delete_cmd(bot, message)
        r = await translate_text(src, "ru")
        if r:
            tr, det = r
            await send_confirm(
                bot, cid,
                f"🌐 <b>Перевод</b> ({det} → ru):\n{tr}", conn, sec=30)
        else:
            await send_confirm(bot, cid, "❌ Не удалось", conn, sec=5)
        return True

    # === .roll ===
    if cmd == ".roll":
        await delete_cmd(bot, message)
        try:
            dice = parts[1] if len(parts) > 1 else "1d6"
            if "d" in dice.lower():
                n, m = map(int, dice.lower().split("d"))
            else:
                n, m = 1, int(dice)
        except Exception:
            n, m = 1, 6
        n = min(n, 20)
        m = min(m, 1000)
        res = [random.randint(1, m) for _ in range(n)]
        await send_confirm(bot, cid, f"🎲 <b>{', '.join(map(str, res))}</b>\nΣ {sum(res)}", conn, sec=15)
        return True

    # === .coin ===
    if cmd == ".coin":
        await delete_cmd(bot, message)
        await send_confirm(bot, cid, random.choice(["🪙 Орёл", "🪙 Решка"]), conn, sec=10)
        return True

    # === .8ball ===
    if cmd == ".8ball":
        await delete_cmd(bot, message)
        if len(parts) < 2:
            await send_confirm(bot, cid, "❓ Задай вопрос", conn, sec=5)
            return True
        q = " ".join(parts[1:])
        await send_confirm(bot, cid, f"❓ <i>{q}</i>\n\n{random.choice(EIGHTBALL)}", conn, sec=20)
        return True

    # === .mute ===
    if cmd == ".mute":
        try:
            mins = int(parts[1]) if len(parts) > 1 else 10
        except Exception:
            mins = 10
        if mins < 1:
            mins = 1
        mins = min(mins, 1440)
        tid, tname = get_target(message, cid)
        if tid == owner_id:
            await delete_cmd(bot, message)
            return True
        until = datetime.now() + timedelta(minutes=mins)
        await db_set_mute(cid, tid, until)
        await delete_cmd(bot, message)
        await send_confirm(
            bot, cid,
            f"🔇 <b>Мут</b> {mins} мин. для <b>{tname}</b> (<code>{tid}</code>)",
            conn, sec=10)
        return True

    # === .unmute ===
    if cmd == ".unmute":
        tid, tname = get_target(message, cid)
        await db_clear_mute(cid, tid)
        await delete_cmd(bot, message)
        await send_confirm(
            bot, cid,
            f"🔊 Мут снят с <b>{tname}</b> (<code>{tid}</code>)", conn, sec=10)
        return True

    # === .warn ===
    if cmd == ".warn":
        try:
            cnt = int(parts[1]) if len(parts) > 1 else 1
        except Exception:
            cnt = 1
        tid, tname = get_target(message, cid)
        if tid == owner_id:
            await delete_cmd(bot, message)
            return True
        new_count = await db_add_warn(cid, tid, cnt)
        await delete_cmd(bot, message)
        await send_confirm(
            bot, cid,
            f"⚠️ <b>Варн</b> {cnt} для <b>{tname}</b>. Всего: <b>{new_count}</b>/{WARN_LIMIT}",
            conn, sec=10)
        if new_count >= WARN_LIMIT:
            until = datetime.now() + timedelta(minutes=WARN_MUTE_MINUTES)
            await db_set_mute(cid, tid, until)
            await send_confirm(
                bot, cid,
                f"🔇 <b>Мут</b> {WARN_MUTE_MINUTES} мин. за {WARN_LIMIT} варнов",
                conn, sec=15)
            await db_reset_warn(cid, tid)
        return True

    # === .unwarn ===
    if cmd == ".unwarn":
        tid, tname = get_target(message, cid)
        await db_reset_warn(cid, tid)
        await delete_cmd(bot, message)
        await send_confirm(bot, cid, f"✅ Варны сняты с <b>{tname}</b>", conn, sec=10)
        return True

    # === .spam ===
    if cmd == ".spam":
        await delete_cmd(bot, message)
        if len(parts) < 3:
            await send_confirm(bot, cid, "Использование: <code>.spam N текст</code>", conn, sec=10)
            return True
        try:
            n = int(parts[1])
        except Exception:
            await send_confirm(bot, cid, "❌ N должно быть числом", conn, sec=5)
            return True
        if n < 1:
            return True
        if n > SPAM_MAX:
            n = SPAM_MAX
        spam_text = " ".join(parts[2:])
        await send_confirm(bot, cid, f"📨 Отправляю {n} сообщений...", conn, sec=5)
        for i in range(n):
            try:
                await bot.send_message(cid, spam_text, business_connection_id=conn)
            except Exception as e:
                logging.error(f"spam: {e}")
                break
            if i < n - 1:
                await asyncio.sleep(SPAM_DELAY)
        return True

    return False
