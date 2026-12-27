# -*- coding: utf-8 -*-
import logging
from datetime import datetime, timedelta
from aiogram import Router, types, F
from aiogram.types import LabeledPrice, PreCheckoutQuery

import state
from config import PRICES, RUB_MANAGER_LINK, RUB_MANAGER_PREFILL
from db import set_subscription, get_subscription

router = Router()

pending_payments = {}


@router.callback_query(F.data.startswith("stars_"))
async def cb_stars(callback: types.CallbackQuery, bot):
    plan_key = callback.data[len("stars_"):]
    v = PRICES.get(plan_key)
    if not v:
        await callback.answer("❌ Тариф не найден", show_alert=True)
        return
    uid = callback.from_user.id
    pending_payments[uid] = plan_key
    try:
        await bot.send_invoice(
            chat_id=callback.message.chat.id,
            title=f"Подписка: {v['label']}",
            description=f"AntiSpam Defender — {v['label']}",
            payload=f"sub_{plan_key}_{uid}",
            provider_token="",
            currency="XTR",
            prices=[LabeledPrice(label=v["label"], amount=v["stars"])],
        )
    except Exception as e:
        logging.error(f"send_invoice: {e}")
        await callback.answer("❌ Ошибка создания счёта", show_alert=True)
        return
    await callback.answer()


@router.callback_query(F.data.startswith("rub_"))
async def cb_rub(callback: types.CallbackQuery):
    plan_key = callback.data[len("rub_"):]
    v = PRICES.get(plan_key)
    if not v:
        await callback.answer("❌ Тариф не найден", show_alert=True)
        return
    url = f"{RUB_MANAGER_LINK}?text={RUB_MANAGER_PREFILL}"
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Написать менеджеру", url=url)],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="sub_menu")],
    ])
    try:
        await callback.message.edit_text(
            f"💳 <b>Оплата за рубли</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"Тариф: <b>{v['label']}</b>\n"
            f"Сумма: <b>{v['rub']}₽</b>\n\n"
            f"Нажми кнопку ниже — откроется чат с менеджером, "
            f"сообщение подставится автоматически.",
            reply_markup=kb)
    except Exception as e:
        logging.error(f"rub edit: {e}")
    await callback.answer()


@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery):
    await query.answer(ok=True)


@router.message(F.successful_payment)
async def successful_payment(message: types.Message, bot):
    payload = message.successful_payment.invoice_payload
    try:
        _, plan_key, uid_str = payload.split("_")
        uid = int(uid_str)
        v = PRICES.get(plan_key)
        if not v:
            return
        now = datetime.now()
        cur = await get_subscription(uid)
        base = max(cur, now) if cur and cur > now else now
        await set_subscription(uid, base + timedelta(days=v["days"]))
        pending_payments.pop(uid, None)
        await message.answer(
            f"✅ <b>Оплата получена!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"Тариф: <b>{v['label']}</b>\n"
            f"Подписка активна до: <b>{(base + timedelta(days=v['days'])).strftime('%d.%m.%Y')}</b>")
    except Exception as e:
        logging.error(f"successful_payment: {e}")
