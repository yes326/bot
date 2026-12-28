# -*- coding: utf-8 -*-
import logging
import random
from datetime import datetime, timedelta
from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from config import TRIAL_DAYS, PRICES
from db import (
    get_subscription, set_subscription, has_used_trial, mark_trial_used,
)
from keyboards import main_menu, back_kb, plans_kb, pay_method_kb
from texts import (
    TEXT_MAIN_MENU, TEXT_HOWTO, TEXT_CMD_LIST, TEXT_REF, TEXT_SUB_MENU,
    TEXT_TRIAL_ACTIVATED, TEXT_TRIAL_ALREADY_USED,
)
from handlers.start import (
    send_photo_banner, check_subscription_detailed,
)
from handlers.games import (
    ttt_games, ttt_kb, ttt_w,
    RPS_WINS, RPS_EMOJI,
)

router = Router()


@router.callback_query(F.data == "back")
async def cb_back(callback: types.CallbackQuery, bot):
    try:
        await callback.message.edit_caption(
            caption=TEXT_MAIN_MENU,
            reply_markup=main_menu())
    except Exception:
        try:
            await callback.message.edit_text(
                TEXT_MAIN_MENU, reply_markup=main_menu())
        except Exception:
            await send_photo_banner(bot, callback.message.chat.id,
                                    TEXT_MAIN_MENU, kb=main_menu())
    await callback.answer()


@router.callback_query(F.data == "howto_connect")
async def cb_howto(callback: types.CallbackQuery):
    try:
        await callback.message.edit_caption(
            caption=TEXT_HOWTO, reply_markup=back_kb())
    except Exception:
        await callback.message.edit_text(TEXT_HOWTO, reply_markup=back_kb())
    await callback.answer()


@router.callback_query(F.data == "cmd_list")
async def cb_cmds(callback: types.CallbackQuery):
    try:
        await callback.message.edit_caption(
            caption=TEXT_CMD_LIST, reply_markup=back_kb())
    except Exception:
        await callback.message.edit_text(TEXT_CMD_LIST, reply_markup=back_kb())
    await callback.answer()


@router.callback_query(F.data == "sub_menu")
async def cb_sub(callback: types.CallbackQuery):
    try:
        await callback.message.edit_caption(
            caption=TEXT_SUB_MENU, reply_markup=plans_kb())
    except Exception:
        await callback.message.edit_text(TEXT_SUB_MENU, reply_markup=plans_kb())
    await callback.answer()


@router.callback_query(F.data == "ref_menu")
async def cb_ref(callback: types.CallbackQuery, bot):
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=ref_{callback.from_user.id}"
    text = TEXT_REF + f"\n<code>{link}</code>"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back")],
    ])
    try:
        await callback.message.edit_caption(caption=text, reply_markup=kb)
    except Exception:
        await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data == "check_sub")
async def cb_check_sub(callback: types.CallbackQuery, bot):
    r = await check_subscription_detailed(bot, callback.from_user.id)
    if r["ok"]:
        await callback.answer("✅ Подписка подтверждена!", show_alert=True)
        try:
            await callback.message.edit_caption(
                caption=TEXT_MAIN_MENU, reply_markup=main_menu())
        except Exception:
            try:
                await callback.message.edit_text(
                    TEXT_MAIN_MENU, reply_markup=main_menu())
            except Exception:
                pass
    else:
        await callback.answer(
            "❌ Ты всё ещё не подписан на все каналы", show_alert=True)


@router.callback_query(F.data == "trial")
async def cb_trial(callback: types.CallbackQuery):
    uid = callback.from_user.id
    if await has_used_trial(uid):
        await callback.answer(TEXT_TRIAL_ALREADY_USED, show_alert=True)
        return
    cur = await get_subscription(uid)
    if cur and cur > datetime.now():
        await callback.answer("У тебя уже есть активная подписка", show_alert=True)
        return
    await mark_trial_used(uid)
    await set_subscription(uid, datetime.now() + timedelta(days=TRIAL_DAYS))
    await callback.answer("🎁 Пробный период активирован на 7 дней!",
                          show_alert=True)


@router.callback_query(F.data.startswith("pay_"))
async def cb_pay(callback: types.CallbackQuery):
    plan_key = callback.data[len("pay_"):]
    if plan_key not in PRICES:
        await callback.answer("❌ Тариф не найден", show_alert=True)
        return
    v = PRICES[plan_key]
    text = (f"💎 <b>{v['label']}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"Выбери способ оплаты:")
    try:
        await callback.message.edit_caption(
            caption=text, reply_markup=pay_method_kb(plan_key))
    except Exception:
        try:
            await callback.message.edit_text(
                text, reply_markup=pay_method_kb(plan_key))
        except Exception as e:
            logging.error(f"pay edit: {e}")
    await callback.answer()


@router.callback_query(F.data.startswith("ttt_"))
async def cb_ttt(callback: types.CallbackQuery, bot):
    try:
        parts = callback.data.split("_")
        cid = int(parts[1])
        idx = int(parts[2])
    except Exception:
        await callback.answer("❌ Ошибка", show_alert=True)
        return
    g = ttt_games.get(cid)
    if not g:
        await callback.answer("❌ Игра не найдена", show_alert=True)
        return
    if g["board"][idx] != " ":
        await callback.answer("❌ Клетка занята", show_alert=True)
        return

    # Ход игрока (X)
    g["board"][idx] = "X"
    w = ttt_w(g["board"])
    if w:
        if w == "X":
            text = "🎉 <b>Ты победил!</b>"
        elif w == "draw":
            text = "🤝 <b>Ничья!</b>"
        else:
            text = "😢 <b>Ты проиграл!</b>"
        try:
            await callback.message.edit_text(
                f"❌⭕ <b>Крестики-нолики</b>\n{text}",
                reply_markup=ttt_kb(cid))
        except Exception:
            pass
        ttt_games.pop(cid, None)
        await callback.answer()
        return

    # Ход бота (O)
    empty = [i for i in range(9) if g["board"][i] == " "]
    if empty:
        bot_move = random.choice(empty)
        g["board"][bot_move] = "O"
        w = ttt_w(g["board"])
        if w:
            text = "😢 <b>Ты проиграл!</b>" if w == "O" else "🤝 <b>Ничья!</b>"
            try:
                await callback.message.edit_text(
                    f"❌⭕ <b>Крестики-нолики</b>\n{text}",
                    reply_markup=ttt_kb(cid))
            except Exception:
                pass
            ttt_games.pop(cid, None)
            await callback.answer()
            return

    try:
        await callback.message.edit_reply_markup(reply_markup=ttt_kb(cid))
    except Exception:
        pass
    await callback.answer()


@router.callback_query(F.data.startswith("rps_"))
async def cb_rps(callback: types.CallbackQuery):
    choice = callback.data[len("rps_"):]
    if choice not in RPS_WINS:
        await callback.answer("❌ Ошибка", show_alert=True)
        return
    bot_choice = random.choice(list(RPS_WINS.keys()))
    if choice == bot_choice:
        res = "🤝 Ничья!"
    elif RPS_WINS[choice] == bot_choice:
        res = "🎉 Ты победил!"
    else:
        res = "😢 Ты проиграл!"
    try:
        await callback.message.edit_text(
            f"✊ <b>Твой ход:</b> {RPS_EMOJI[choice]}\n"
            f"🤖 <b>Ход бота:</b> {RPS_EMOJI[bot_choice]}\n\n"
            f"{res}")
    except Exception:
        pass
    await callback.answer()
