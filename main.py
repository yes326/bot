# -*- coding: utf-8 -*-
import asyncio, logging, threading, time, random
from datetime import datetime, timedelta
from flask import Flask
from aiogram import Bot, Dispatcher, types, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

import state
from config import (
    BOT_TOKEN, PORT, TRIAL_DAYS, PRICES, OWNER_ID,
    RUB_MANAGER_LINK, RUB_MANAGER_PREFILL
)
from db import (
    init_db, get_subscription, set_subscription,
    has_used_trial, mark_trial_used,
)
from utils import cleanup_deleted_by_bot
from keyboards import (
    main_menu, back_kb, plans_kb, pay_method_kb, commands_kb,
    owner_sub_periods_kb, owner_sub_target_kb,
)
from texts import (
    TEXT_MAIN_MENU, TEXT_HOWTO, TEXT_CMD_LIST, TEXT_REF, TEXT_SUB_MENU,
    TEXT_TRIAL_ACTIVATED, TEXT_TRIAL_ALREADY_USED, COMMAND_DESCRIPTIONS,
)

flask_app = Flask(__name__, static_folder=None)
_start_time = time.time()

from webapp_api import register_routes
register_routes(flask_app)

def run_flask():
    flask_app.run(host="0.0.0.0", port=PORT, use_reloader=False)

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())

# Ожидание ID/username от владельца для выдачи подписки
owner_pending = {}  # owner_user_id -> plan_key


async def background_cleanup():
    while True:
        await asyncio.sleep(30)
        try:
            cleanup_deleted_by_bot()
        except Exception as e:
            logging.error(f"cleanup: {e}")


async def _edit_or_send(callback, text, kb):
    try:
        await callback.message.edit_caption(caption=text, reply_markup=kb)
        return
    except Exception:
        pass
    try:
        await callback.message.edit_text(text, reply_markup=kb)
        return
    except Exception:
        pass
    try:
        from handlers.start import send_photo_banner
        await send_photo_banner(bot, callback.message.chat.id, text, kb=kb)
    except Exception as e:
        logging.error(f"_edit_or_send: {e}")


@dp.callback_query(F.data == "back")
async def cb_back(callback: types.CallbackQuery):
    is_owner = callback.from_user.id == OWNER_ID
    await _edit_or_send(callback, TEXT_MAIN_MENU, main_menu(is_owner=is_owner))
    await callback.answer()


@dp.callback_query(F.data == "howto_connect")
async def cb_howto(callback: types.CallbackQuery):
    await _edit_or_send(callback, TEXT_HOWTO, back_kb())
    await callback.answer()


@dp.callback_query(F.data == "cmd_list")
async def cb_cmds(callback: types.CallbackQuery):
    is_owner = callback.from_user.id == OWNER_ID
    await _edit_or_send(
        callback,
        "📖 <b>Команды бота</b>\n━━━━━━━━━━━━━━━━━━━━\n"
        "Нажми на кнопку — увидишь описание.\n"
        "<i>Команду можно скопировать тапом по серому блоку.</i>",
        commands_kb(is_owner=is_owner))
    await callback.answer()


@dp.callback_query(F.data.startswith("cmd_info_"))
async def cb_cmd_info(callback: types.CallbackQuery):
    cmd = callback.data[len("cmd_info_"):]
    text = COMMAND_DESCRIPTIONS.get(cmd)
    if not text:
        await callback.answer("❌ Описание не найдено", show_alert=True)
        return
    await _edit_or_send(callback, text, back_kb())
    await callback.answer()


@dp.callback_query(F.data == "sub_menu")
async def cb_sub(callback: types.CallbackQuery):
    await _edit_or_send(callback, TEXT_SUB_MENU, plans_kb())
    await callback.answer()


@dp.callback_query(F.data == "ref_menu")
async def cb_ref(callback: types.CallbackQuery):
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=ref_{callback.from_user.id}"
    text = TEXT_REF + f"\n<code>{link}</code>"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back")],
    ])
    await _edit_or_send(callback, text, kb)
    await callback.answer()


@dp.callback_query(F.data == "check_sub")
async def cb_check_sub(callback: types.CallbackQuery):
    from handlers.start import check_subscription_detailed
    r = await check_subscription_detailed(bot, callback.from_user.id)
    if r["ok"]:
        await callback.answer("✅ Подписка подтверждена!", show_alert=True)
        is_owner = callback.from_user.id == OWNER_ID
        await _edit_or_send(callback, TEXT_MAIN_MENU, main_menu(is_owner=is_owner))
    else:
        await callback.answer("❌ Ты всё ещё не подписан на все каналы", show_alert=True)


@dp.callback_query(F.data == "trial")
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
    await callback.answer("🎁 Пробный период активирован на 7 дней!", show_alert=True)


@dp.callback_query(F.data.startswith("pay_"))
async def cb_pay(callback: types.CallbackQuery):
    plan_key = callback.data[len("pay_"):]
    if plan_key not in PRICES:
        await callback.answer("❌ Тариф не найден", show_alert=True)
        return
    v = PRICES[plan_key]
    text = f"💎 <b>{v['label']}</b>\n━━━━━━━━━━━━━━━━━━━━\nВыбери способ оплаты:"
    await _edit_or_send(callback, text, pay_method_kb(plan_key))
    await callback.answer()


@dp.callback_query(F.data.startswith("stars_"))
async def cb_stars(callback: types.CallbackQuery):
    from aiogram.types import LabeledPrice
    plan_key = callback.data[len("stars_"):]
    v = PRICES.get(plan_key)
    if not v:
        await callback.answer("❌ Тариф не найден", show_alert=True)
        return
    uid = callback.from_user.id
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


@dp.callback_query(F.data.startswith("rub_"))
async def cb_rub(callback: types.CallbackQuery):
    plan_key = callback.data[len("rub_"):]
    v = PRICES.get(plan_key)
    if not v:
        await callback.answer("❌ Тариф не найден", show_alert=True)
        return
    url = f"{RUB_MANAGER_LINK}?text={RUB_MANAGER_PREFILL}"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Написать менеджеру", url=url)],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="sub_menu")],
    ])
    text = (f"💳 <b>Оплата за рубли</b>\n━━━━━━━━━━━━━━━━━━━━\n"
            f"Тариф: <b>{v['label']}</b>\nСумма: <b>{v['rub']}₽</b>\n\n"
            f"Нажми кнопку ниже — откроется чат с менеджером.")
    await _edit_or_send(callback, text, kb)
    await callback.answer()


# === Владелец: выдача подписки ===
@dp.callback_query(F.data == "owner_give_sub")
async def cb_owner_give_sub(callback: types.CallbackQuery):
    if callback.from_user.id != OWNER_ID:
        await callback.answer("🚫 Только для владельца", show_alert=True)
        return
    await _edit_or_send(
        callback,
        "👑 <b>Выдать подписку</b>\n━━━━━━━━━━━━━━━━━━━━\n"
        "Выбери срок подписки:",
        owner_sub_periods_kb())
    await callback.answer()


@dp.callback_query(F.data.startswith("owner_give_") & (F.data != "owner_give_sub"))
async def cb_owner_give_period(callback: types.CallbackQuery):
    if callback.from_user.id != OWNER_ID:
        await callback.answer("🚫 Только для владельца", show_alert=True)
        return
    plan_key = callback.data[len("owner_give_"):]
    if plan_key not in PRICES:
        await callback.answer("❌ Тариф не найден", show_alert=True)
        return
    owner_pending[callback.from_user.id] = plan_key
    v = PRICES[plan_key]
    await _edit_or_send(
        callback,
        f"👑 <b>Выдача подписки:</b> {v['label']}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"Отправь в чат <b>ID</b> или <b>@username</b> получателя.\n"
        f"<i>Например: <code>123456789</code> или <code>@user</code></i>",
        owner_sub_target_kb())
    await callback.answer()


@dp.message(F.from_user.id == OWNER_ID, F.chat.type == "private")
async def owner_give_target(message: types.Message, bot):
    """Ловит ID/@username от владельца после выбора срока подписки."""
    if message.from_user.id not in owner_pending:
        return
    plan_key = owner_pending.pop(message.from_user.id)
    v = PRICES.get(plan_key)
    if not v:
        await message.answer("❌ Тариф не найден")
        return

    raw = (message.text or "").strip()
    target_uid = None
    target_name = raw

    if raw.startswith("@") or raw.lstrip("-").isdigit():
        # Пытаемся через get_chat
        try:
            chat = await bot.get_chat(raw)
            target_uid = chat.id
            target_name = chat.username or chat.full_name or str(chat.id)
        except Exception as e:
            logging.error(f"owner_give get_chat: {e}")
            await message.answer(
                "❌ Не удалось найти пользователя.\n"
                "Убедись, что он писал боту / состоит в контактах.")
            return
    else:
        await message.answer("❌ Отправь ID (число) или @username")
        return

    if not target_uid:
        await message.answer("❌ Не удалось определить ID")
        return

    now = datetime.now()
    cur = await get_subscription(target_uid)
    base = max(cur, now) if cur and cur > now else now
    until = base + timedelta(days=v["days"])
    await set_subscription(target_uid, until)

    await message.answer(
        f"✅ <b>Подписка выдана!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 Получатель: <b>{target_name}</b> (<code>{target_uid}</code>)\n"
        f"💎 Тариф: <b>{v['label']}</b>\n"
        f"📅 Активна до: <b>{until.strftime('%d.%m.%Y %H:%M')}</b>")

    # Уведомим получателя
    try:
        await bot.send_message(
            target_uid,
            f"🎉 <b>Вам выдана подписка!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"💎 Тариф: <b>{v['label']}</b>\n"
            f"📅 Активна до: <b>{until.strftime('%d.%m.%Y %H:%M')}</b>")
    except Exception as e:
        logging.error(f"owner_give notify: {e}")


@dp.callback_query(F.data.startswith("ttt_"))
async def cb_ttt(callback: types.CallbackQuery):
    from handlers.games import ttt_games, ttt_kb, ttt_w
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

    g["board"][idx] = "X"
    w = ttt_w(g["board"])
    if w:
        text = "🎉 <b>Ты победил!</b>" if w == "X" else ("🤝 <b>Ничья!</b>" if w == "draw" else "😢 <b>Ты проиграл!</b>")
        try:
            await callback.message.edit_text(f"❌⭕ <b>Крестики-нолики</b>\n{text}", reply_markup=ttt_kb(cid))
        except Exception:
            pass
        ttt_games.pop(cid, None)
        await callback.answer()
        return

    empty = [i for i in range(9) if g["board"][i] == " "]
    if empty:
        bot_move = random.choice(empty)
        g["board"][bot_move] = "O"
        w = ttt_w(g["board"])
        if w:
            text = "😢 <b>Ты проиграл!</b>" if w == "O" else "🤝 <b>Ничья!</b>"
            try:
                await callback.message.edit_text(f"❌⭕ <b>Крестики-нолики</b>\n{text}", reply_markup=ttt_kb(cid))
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


@dp.callback_query(F.data.startswith("rps_"))
async def cb_rps(callback: types.CallbackQuery):
    from handlers.games import RPS_WINS, RPS_EMOJI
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
            f"🤖 <b>Ход бота:</b> {RPS_EMOJI[bot_choice]}\n\n{res}")
    except Exception:
        pass
    await callback.answer()


@dp.pre_checkout_query()
async def pre_checkout(query):
    await query.answer(ok=True)


@dp.message(F.successful_payment)
async def successful_payment(message: types.Message):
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
        await message.answer(
            f"✅ <b>Оплата получена!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"Тариф: <b>{v['label']}</b>\n"
            f"Подписка активна до: <b>{(base + timedelta(days=v['days'])).strftime('%d.%m.%Y')}</b>")
    except Exception as e:
        logging.error(f"successful_payment: {e}")


async def main():
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s [%(levelname)s] %(message)s")

    await init_db()

    me = await bot.get_me()
    state._my_id = me.id
    logging.info(f"🤖 Бот запущен: @{me.username} (id={me.id})")

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        logging.info("🧹 Webhook сброшен")
    except Exception as e:
        logging.error(f"delete_webhook: {e}")

    threading.Thread(target=run_flask, daemon=True).start()
    asyncio.create_task(background_cleanup())

    from handlers import start as h_start
    from handlers import business as h_business
    from handlers import commands as h_commands
    from handlers import games as h_games

    dp.include_router(h_start.router)
    dp.include_router(h_business.router)
    dp.include_router(h_commands.router)
    dp.include_router(h_games.router)

    logging.info("✅ Роутеры подключены, старт polling...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
