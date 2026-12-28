# -*- coding: utf-8 -*-
import asyncio
import logging
from datetime import datetime, timedelta
from aiogram import Router, types
from aiogram.types import MenuButtonWebApp, WebAppInfo

import state
from config import WEBAPP_URL, WARN_MUTE_MINUTES, OWNER_ID
from db import (
    db_get_settings, db_touch_contact, db_get_mute,
    db_get_mode, db_set_mode,
    db_set_mute, db_get_warn_target, db_inc_warn_progress,
    db_clear_warn_progress, db_add_history,
)
from utils import (
    is_duplicate, cache_message, message_cache,
    mark_deleted_by_bot, is_deleted_by_bot, translate_text,
)

router = Router()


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


async def delete_cmd(bot, message):
    try:
        mark_deleted_by_bot(message.message_id)
        if message.business_connection_id:
            await bot.delete_business_messages(
                business_connection_id=message.business_connection_id,
                message_ids=[message.message_id])
        else:
            await bot.delete_message(message.chat.id, message.message_id)
    except Exception as e:
        logging.error(f"delete_cmd: {e}")


async def send_confirm(bot, cid, text, conn=None, sec=None, kb=None):
    try:
        kw = {"chat_id": cid, "text": text}
        if conn:
            kw["business_connection_id"] = conn
        if kb:
            kw["reply_markup"] = kb
        return await bot.send_message(**kw)
    except Exception as e:
        logging.error(f"send_confirm: {e}")
        return None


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

            try:
                await db_add_history(
                    owner_id_of_conn, cid, mid, author_id or 0, from_name,
                    "delete", data.get("text") or "", "")
            except Exception as e:
                logging.error(f"history del: {e}")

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
        from_name = message.from_user.full_name if message.from_user else "—"
        old_text = (old.get("text") if old else None) or "—"
        new_text = message.text or message.caption or "[медиа]"

        try:
            await db_add_history(
                owner_id_of_conn, cid, message.message_id, author_id or 0,
                from_name, "edit", old_text[:500], new_text[:500])
        except Exception as e:
            logging.error(f"history edit: {e}")

        if not settings["notify_edit"]:
            return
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

        if message.from_user and is_duplicate(cid, message.from_user.id, text):
            return

        cache_message(message)

        if message.from_user:
            state.last_conn_by_chat[message.from_user.id] = conn
            if message.from_user.username:
                state.username_cache[message.from_user.username.lower()] = message.from_user.id

        _lt = text.strip().lower()
        logging.info(
            f"DEBUG: from={message.from_user.id if message.from_user else None}, "
            f"owner_conn={owner_id_of_conn}, OWNER={OWNER_ID}, "
            f"is_business={bool(conn)}, text_lower={_lt[:30]!r}"
        )

        # === МЕНЮ: /start, /start@bot, .start, .menu, меню ===
        is_menu_cmd = (
            _lt.startswith("/start") or
            _lt.startswith(".start") or
            _lt.startswith("!start") or
            _lt.startswith(".menu") or
            _lt == "меню"
        )
        if is_menu_cmd:
            from keyboards import main_menu
            from texts import TEXT_MAIN_MENU
            try:
                await delete_cmd(bot, message)
                logging.info("🗑 delete_cmd OK")
            except Exception as e:
                logging.error(f"delete_cmd FAIL: {e}")

            is_owner = bool(message.from_user and message.from_user.id == OWNER_ID)
            kb = main_menu(is_owner=is_owner)
            logging.info(f"👑 is_owner={is_owner}, kb_rows={len(kb.inline_keyboard)}")

            sent = False
            if conn:
                try:
                    await bot.send_message(
                        cid, TEXT_MAIN_MENU,
                        business_connection_id=conn,
                        reply_markup=kb)
                    sent = True
                    logging.info("✅ MENU sent via business")
                except Exception as e:
                    logging.error(f"send via business FAIL: {e}")
            if not sent:
                try:
                    await bot.send_message(cid, TEXT_MAIN_MENU, reply_markup=kb)
                    logging.info("✅ MENU sent plain")
                except Exception as e:
                    logging.error(f"send plain FAIL: {e}")
            return

        is_incoming = message.from_user and message.from_user.id != owner_id_of_conn
        is_from_owner = message.from_user and (
            message.from_user.id == owner_id_of_conn or
            message.from_user.id == OWNER_ID or
            message.from_user.id == state._my_id
        )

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

        if is_incoming:
            target, current = await db_get_warn_target(cid, message.from_user.id)
            if target > 0:
                target, current = await db_inc_warn_progress(cid, message.from_user.id)
                if current >= target:
                    until = datetime.now() + timedelta(minutes=WARN_MUTE_MINUTES)
                    await db_set_mute(cid, message.from_user.id, until)
                    await db_clear_warn_progress(cid, message.from_user.id)
                    try:
                        await bot.send_message(
                            cid,
                            f"🔇 <b>Мут</b> {WARN_MUTE_MINUTES} мин. "
                            f"<b>{message.from_user.full_name}</b> — "
                            f"достигнуто {target}/{target} предупреждений.",
                            business_connection_id=conn)
                    except Exception as e:
                        logging.error(f"warn_mute: {e}")
                else:
                    try:
                        await bot.send_message(
                            cid,
                            f"⚠️ <b>{current}/{target}</b> — "
                            f"<b>{message.from_user.full_name}</b>",
                            business_connection_id=conn)
                    except Exception as e:
                        logging.error(f"warn_progress: {e}")

        if is_incoming:
            mode = await db_get_mode(cid)

            if mode.get("st_enabled") and (message.text or message.caption):
                try:
                    await bot.send_message(
                        cid,
                        message.text or message.caption,
                        business_connection_id=conn)
                except Exception as e:
                    logging.error(f"st repeat: {e}")

            if mode.get("angl_enabled") and (message.text or "").strip():
                try:
                    r = await translate_text(message.text, "en")
                    if r:
                        tr, det = r
                        if det != "en":
                            await bot.send_message(
                                cid,
                                f"🌐 <b>EN:</b> {tr}",
                                business_connection_id=conn)
                except Exception as e:
                    logging.error(f"angl: {e}")

            if mode.get("avto_enabled") and mode.get("avto_text"):
                last = mode.get("avto_last_at") or ""
                can_send = True
                if last:
                    try:
                        if datetime.now() - datetime.fromisoformat(last) < timedelta(minutes=30):
                            can_send = False
                    except Exception:
                        pass
                if can_send:
                    try:
                        await bot.send_message(
                            cid,
                            mode["avto_text"],
                            business_connection_id=conn)
                        await db_set_mode(cid, avto_last_at=datetime.now().isoformat())
                    except Exception as e:
                        logging.error(f"avto: {e}")

        if not is_from_owner:
            return

        settings = await db_get_settings(owner_id_of_conn)
        prefix = settings.get("cmd_prefix") or "."
        if not text.startswith(prefix):
            return

        parts = text.split()
        cmd = parts[0].lower()
        if prefix != "." and cmd.startswith(prefix):
            cmd = "." + cmd[len(prefix):]
            parts[0] = cmd

        logging.info(f"⚙️ business cmd: {cmd} parts={parts[1:3]}")

        from handlers.commands import handle_command
        from handlers.games import handle_game_command

        if await handle_game_command(bot, message, cid, conn, owner_id_of_conn, cmd, parts):
            return
        if await handle_command(bot, message, cid, conn, owner_id_of_conn, cmd, parts):
            return

    except Exception as e:
        logging.error(f"business_msg: {e}")
