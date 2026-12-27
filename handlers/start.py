# -*- coding: utf-8 -*-
import logging
from datetime import datetime, timedelta
from aiogram import Router, types, F
from aiogram.filters import Command

import state
from config import (
    OWNER_ID, CHANNEL_ID, CHANNEL2_ID, CHANNEL_LINK, CHANNEL2_LINK,
    TRIAL_DAYS
)
from db import (
    register_user, get_total_users, get_last_users,
    get_subscription, set_subscription, count_active_subs, count_trials,
    has_used_trial, mark_trial_used, add_referral,
    db_find_contact_by_username,
)
from keyboards import main_menu, subscribe_kb
from texts import TEXT_MAIN_MENU

router = Router()


# === Проверка подписки на каналы ===
async def check_subscription_detailed(bot, uid):
    """Проверяет подписку на оба канала. Возвращает {ch1, ch2, ok}."""
    ok1 = False
    ok2 = False
    try:
        m1 = await bot.get_chat_member(CHANNEL_ID, uid)
        ok1 = m1.status not in ("left", "kicked")
    except Exception as e:
        logging.error(f"sub ch1: {e}")
    try:
        m2 = await bot.get_chat_member(CHANNEL2_ID, uid)
        ok2 = m2.status not in ("left", "kicked")
    except Exception as e:
        logging.error(f"sub ch2: {e}")
    return {"ch1": ok1, "ch2": ok2, "ok": ok1 and ok2}


async def check_subscription(bot, uid):
    r = await check_subscription_detailed(bot, uid)
    return r["ok"]


async def notify_not_subscribed(bot, uid, source_chat_id=None):
    r = await check_subscription_detailed(bot, uid)
    if r["ok"]:
        return True
    lines = ["⚠️ <b>Нужна подписка на каналы!</b>", "━━━━━━━━━━━━━━━━━━━━"]
    kb_rows = []
    if not r["ch1"]:
        lines += ["❌ Ты <b>не подписан</b> на <b>канал 1</b>:", f"👉 {CHANNEL_LINK}", ""]
        kb_rows.append([types.InlineKeyboardButton(
            text="📢 Подписаться на канал 1", url=CHANNEL_LINK)])
    if not r["ch2"]:
        lines += ["❌ Ты <b>не подписан</b> на <b>канал 2</b>:", f"👉 {CHANNEL2_LINK}", ""]
        kb_rows.append([types.InlineKeyboardButton(
            text="📢 Подписаться на канал 2", url=CHANNEL2_LINK)])
    lines += ["━━━━━━━━━━━━━━━━━━━━", "<i>Подпишись и попробуй снова.</i>"]
    kb_rows.append([types.InlineKeyboardButton(text="✅ Проверить", callback_data="check_sub")])
    kb = types.InlineKeyboardMarkup(inline_keyboard=kb_rows)
    try:
        await bot.send_message(uid, "\n".join(lines), reply_markup=kb)
    except Exception as e:
        logging.error(f"notify DM: {e}")
        if source_chat_id:
            try:
                await bot.send_message(source_chat_id,
                                       "⚠️ <b>Нужна подписка на каналы!</b>",
                                       reply_markup=kb)
            except Exception as e2:
                logging.error(f"notify chat: {e2}")
    return False


async def send_photo_banner(bot, cid, caption, kb=None, pm="HTML"):
    """Отправляет баннер (если есть) или текст."""
    import os
    for path in ("angel.jpg", "IMG_20260918_155302_695.jpg"):
        if os.path.exists(path):
            try:
                kw = {"chat_id": cid, "photo": types.FSInputFile(path),
                      "caption": caption, "parse_mode": pm}
                if kb:
                    kw["reply_markup"] = kb
                return await bot.send_photo(**kw)
            except Exception as e:
                logging.error(f"send_photo_banner: {e}")
                break
    kw = {"chat_id": cid, "text": caption, "parse_mode": pm}
    if kb:
        kw["reply_markup"] = kb
    return await bot.send_message(**kw)


# === /start ===
@router.message(F.text == "/start")
async def start_cmd(message: types.Message, bot):
    uid = message.from_user.id
    await register_user(uid, message.from_user.username, message.from_user.full_name)
    total = await get_total_users()
    logging.info(f"👤 /start от {uid} | всего: {total}")

    # Реферальная ссылка: /start ref_123
    args = message.text.split()
    if len(args) > 1 and args[1].startswith("ref_"):
        try:
            rid = int(args[1][4:])
            if rid != uid:
                is_new = await add_referral(rid, uid)
                if is_new:
                    now = datetime.now()
                    cur = await get_subscription(rid)
                    base = max(cur, now) if cur and cur > now else now
                    await set_subscription(rid, base + timedelta(days=3))
                    try:
                        await bot.send_message(rid, "🎉 Друг пришёл! +3 дня.")
                    except Exception:
                        pass
        except ValueError:
            pass

    # Проверка подписки
    if not await check_subscription(bot, uid):
        await message.answer(
            "⚠️ <b>Нужна подписка на оба канала!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Подпишись и нажми «✅ Проверить».",
            reply_markup=subscribe_kb())
        return

    # Триал (если не использован и нет активной подписки)
    if not await has_used_trial(uid):
        cur = await get_subscription(uid)
        if not cur or cur < datetime.now():
            await mark_trial_used(uid)
            await set_subscription(uid, datetime.now() + timedelta(days=TRIAL_DAYS))
            await message.answer(
                "🎁 <b>Пробный период активирован!</b>\n\n"
                "Вам доступно <b>7 дней</b> бесплатного использования.")

    await send_photo_banner(bot, message.chat.id, TEXT_MAIN_MENU, kb=main_menu())


# === /stats (owner) ===
@router.message(F.text == "/stats", F.from_user.id == OWNER_ID)
async def stats_cmd(message: types.Message):
    total = await get_total_users()
    with_sub = await count_active_subs()
    trials = await count_trials()
    last = await get_last_users(10)
    text = (f"📊 <b>Статистика</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"👥 Всего: <b>{total}</b>\n"
            f"✅ Активных: <b>{with_sub}</b>\n"
            f"🎁 Триалов: <b>{trials}</b>\n\n"
            f"<b>Последние:</b>\n")
    for row in last:
        name = row["first_name"] or row["username"] or "—"
        un = f"@{row['username']}" if row["username"] else ""
        text += f"• {name} {un} (<code>{row['user_id']}</code>)\n"
    await message.answer(text)


# === /who (owner) ===
@router.message(F.chat.type == "private", F.text.startswith("/who"), F.from_user.id == OWNER_ID)
async def who_cmd(message: types.Message, bot):
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("📖 <code>/who @username</code>\n<code>/who 123456789</code>")
        return
    query = parts[1].strip()
    rows = await db_find_contact_by_username(query)
    if not rows:
        await message.answer(f"❌ Не найдено: <code>{query}</code>")
        return
    for row in rows:
        peer_username = f"@{row['peer_username']}" if row["peer_username"] else "—"
        try:
            owner = await bot.get_chat(row["owner_id"])
            owner_str = f"@{owner.username}" if owner.username else owner.full_name
        except Exception:
            owner_str = f"id {row['owner_id']}"
        try:
            fs = datetime.fromisoformat(row["first_seen"]).strftime("%d.%m.%Y %H:%M")
        except Exception:
            fs = "—"
        try:
            ls = datetime.fromisoformat(row["last_seen"]).strftime("%d.%m.%Y %H:%M")
        except Exception:
            ls = "—"
        await message.answer(
            f"👤 <b>{peer_username}</b>\n"
            f"📛 {row['peer_name'] or '—'}\n"
            f"🆔 <code>{row['peer_id']}</code>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"🔗 Ведёт переписку с: {owner_str} (<code>{row['owner_id']}</code>)\n"
            f"🕐 Первое: {fs}\n"
            f"🕐 Последнее: {ls}\n"
            f"📊 Сообщений: {row['msg_count']}")
