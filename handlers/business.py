# -*- coding: utf-8 -*-
import logging
from datetime import datetime
from aiogram import Router, types, F

import state
from config import OWNER_ID
from db import (
    get_subscription, db_get_settings, db_touch_contact,
    db_get_mute, db_set_mute, db_add_warn, db_reset_warn,
)
from utils import (
    is_duplicate, cache_message, message_cache,
    mark_deleted_by_bot, is_deleted_by_bot,
)
from keyboards import WebAppInfo  # нет — импортируем из aiogram.types напрямую
from aiogram.types import MenuButtonWebApp, WebAppInfo
from config import WEBAPP_URL

router = Router()


# === Получить owner_id по business_connection_id ===
async def get_owner_id(bot, conn):
    if not conn:
        return None
    if conn in state.business_owners:
        return state.business_owners[conn]
    try:
        c = await bot.get_business_connection(business_connection_id=conn)
        state.business_owners[conn] = c.user.id
        return c.user.id
    except Exception as e:
        logging.error(f"get_owner_id: {e}")
        return None


# === Удаление сообщений через Business API ===
async def delete_business_msg(bot, conn, mids):
    if not isinstance(mids, list):
        mids = [mids]
    try:
        await bot.delete_business_messages(
            business_connection_id=conn, message_ids=mids)
    except Exception as e:
        logging.error(f"delete_business_msg: {e}")


async def delete_cmd(bot, message):
    if not message.business_connection_id:
        return
    try:
        mark_deleted_by_bot(message.message_id)
        await bot.delete_business_messages(
            business_connection_id=message.business_connection_id,
            message_ids=[message.message_id])
    except Exception as e:
        logging.error(f"delete_cmd: {e}")


# === Отправка сообщения в бизнес-чат с авто-удалением ===
async def send_confirm(bot, cid, text, conn=None, sec=None, kb=None):
    try:
        kw = {"chat_id": cid, "text": text}
        if conn:
            kw["business_connection_id"] = conn
        if kb:
            kw["reply_markup"] = kb
        msg = await bot.send_message(**kw)
        if sec and conn:
            import asyncio
            asyncio.create_task(_auto_delete(bot, cid, msg.message_id, conn, sec))
        return msg
    except Exception as e:
        logging.error(f"send_confirm: {e}")
        return None


async def _auto_delete(bot, cid, mid, conn, sec):
    import asyncio
    await asyncio.sleep(sec)
    try:
        mark_deleted_by_bot(mid)
        await bot.delete_business_messages(
            business_connection_id=conn, message_ids=[mid])
    except Exception as e:
        logging.error(f"auto_delete: {e}")


# === business_connection: подключение бизнес-аккаунта ===
@router.business_connection()
async def on_business_connection(conn: types.BusinessConnection, bot):
    try:
        state.business_owners[conn.id] = conn.user.id
        if conn.user.username:
            state.username_cache[conn.user.username.lower()] = conn.user.id
        state.last_conn_by_chat[conn.user.id] = conn.id
        logging.info(f"🔗 BC: {conn.id} | owner: {conn.user.id}")
        try:
            await bot.set_chat_menu_button(
                chat_id=conn.user.id,
                menu_button=MenuButtonWebApp(
                    text="⚙️ Настройки",
                    web_app=WebAppInfo(url=WEBAPP_URL)))
        except Exception as e:
            logging.error(f"menu_button: {e}")
    except Exception as e:
        logging.error(f"on_bc: {e}")


# === Удалённые сообщения ===
@router.deleted_business_messages()
async def on_deleted_messages(event: types.BusinessMessagesDeleted, bot):
    try:
        cid = event.chat.id
        conn = event.business_connection_id
        owner_id_of_conn = await get_owner_id(bot, conn)
        if not owner_id_of_conn:
            return
        settings = await db_get_settings(owner_id_of_conn)
        cached_all = message_cache.get(cid, {})
        for mid in event.message_ids:
            if is_deleted_by_bot(mid):
                continue
            data = cached_all.get(mid)
            if not data:
                continue
            author_id = data.get("from_id")
            if author_id == owner_id_of_conn or author_id == state._my_id:
                continue
            from_name = data.get("from_name", "—")
            txt_preview = (data.get("text") or "").strip()
            photo_fid = data.get("photo")
            if photo_fid and settings["notify_delete"]:
                try:
                    caption = (f"🗑 <b>Удалённое фото</b>\n"
                               f"━━━━━━━━━━━━━━━━━━━━\n"
                               f"👤 {from_name} <code>{author_id}</code>")
                    if txt_preview:
                        caption += f"\n💬 {txt_preview[:200]}"
                    caption += "\n━━━━━━━━━━━━━━━━━━━━"
                    await bot.send_photo(chat_id=owner_id_of_conn,
                                         photo=photo_fid, caption=caption)
                except Exception as e:
                    logging.error(f"del_photo: {e}")
            elif settings["notify_delete"]:
                preview = (data.get("text") or "[медиа]")[:200]
                try:
                    await bot.send_message(
                        owner_id_of_conn,
                        f"🗑 <b>Удалено</b>\n"
                        f"━━━━━━━━━━━━━━━━━━━━\n"
                        f"👤 {from_name} <code>{author_id}</code>\n"
                        f"💬 {preview}\n"
                        f"━━━━━━━━━━━━━━━━━━━━")
                except Exception as e:
                    logging.error(f"notify_delete: {e}")
    except Exception as e:
        logging.error(f"on_deleted: {e}")


# === Редактирование сообщений ===
@router.edited_business_message()
async def on_edited_business_msg(message: types.Message, bot):
    try:
        conn = message.business_connection_id
        if not conn:
            return
        owner_id_of_conn = await get_owner_id(bot, conn)
        if not owner_id_of_conn:
            return
        author_id = message.from_user.id if message.from_user else None
        if author_id == owner_id_of_conn or author_id == state._my_id:
            cache_message(message)
            return
        old = None
        cid = message.chat.id
        if cid in message_cache and message.message_id in message_cache[cid]:
            old = message_cache[cid][message.message_id]
        cache_message(message)
        settings = await db_get_settings(owner_id_of_conn)
        if not settings["notify_edit"]:
            return
        from_name = message.from_user.full_name if message.from_user else "—"
        old_text = (old.get("text") if old else None) or "—"
        new_text = message.text or message.caption or "[медиа]"
        try:
            await bot.send_message(
                owner_id_of_conn,
                f"✏️ <b>Изменено</b>\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 {from_name} <code>{author_id}</code>\n"
                f"📝 Было: {old_text[:300]}\n"
                f"🆕 Стало: {new_text[:300]}\n"
                f"━━━━━━━━━━━━━━━━━━━━")
        except Exception as e:
            logging.error(f"notify_edit: {e}")
    except Exception as e:
        logging.error(f"on_edit: {e}")


# === Основной хендлер бизнес-сообщений ===
@router.business_message()
async def business_msg(message: types.Message, bot):
    try:
        text = message.text or ""
        cid = message.chat.id
        conn = message.business_connection_id
        owner_id_of_conn = await get_owner_id(bot, conn)
        if not owner_id_of_conn:
            return
        logging.info(f"📩 business_msg: cid={cid} text={(text or '[медиа]')[:40]!r}")

        # Дедупликация
        if message.from_user and is_duplicate(cid, message.from_user.id, text):
            return

        cache_message(message)

        if message.from_user:
            state.last_conn_by_chat[message.from_user.id] = conn
            if message.from_user.username:
                state.username_cache[message.from_user.username.lower()] = message.from_user.id

        is_incoming = message.from_user and message.from_user.id != owner_id_of_conn
        is_from_owner = message.from_user and message.from_user.id == owner_id_of_conn

        # Входящее: настройки excluded + контакты
        if is_incoming:
            settings = await db_get_settings(owner_id_of_conn)
            if str(message.from_user.id) in [str(x) for x in settings["excluded_chats"]]:
                return
            try:
                await db_touch_contact(
                    owner_id_of_conn,
                    message.from_user.id,
                    message.from_user.username or "",
                    message.from_user.full_name or "")
            except Exception as e:
                logging.error(f"touch: {e}")

        # Входящее: проверка мута
        if is_incoming:
            muted_until = await db_get_mute(cid, message.from_user.id)
            if muted_until and datetime.now() < muted_until:
                try:
                    mark_deleted_by_bot(message.message_id)
                    await bot.delete_business_messages(
                        business_connection_id=conn,
                        message_ids=[message.message_id])
                except Exception as e:
                    logging.error(f"mute del: {e}")
                return

        # Только от владельца — команды
        if not is_from_owner:
            return

        # Проверка подписки владельца на каналы
        from handlers.start import check_subscription_detailed, notify_not_subscribed
        sub = await check_subscription_detailed(bot, owner_id_of_conn)
        if not sub["ok"]:
            await delete_cmd(bot, message)
            await notify_not_subscribed(bot, owner_id_of_conn, source_chat_id=cid)
            return

        # Префикс
        settings = await db_get_settings(owner_id_of_conn)
        prefix = settings.get("cmd_prefix") or "."
        if not text.startswith(prefix):
            return

        # Нормализация команды к формату ".cmd"
        parts = text.split()
        cmd = parts[0].lower()
        if prefix != "." and cmd.startswith(prefix):
            cmd = "." + cmd[len(prefix):]
            parts[0] = cmd

        # === Команды ===
        # Импортируем обработчики из commands и games (чтобы не раздувать этот файл)
        from handlers.commands import handle_command
        from handlers.games import handle_game_command

        if await handle_game_command(bot, message, cid, conn, owner_id_of_conn, cmd, parts):
            return

        if await handle_command(bot, message, cid, conn, owner_id_of_conn, cmd, parts):
            return

    except Exception as e:
        logging.error(f"business_msg: {e}")
