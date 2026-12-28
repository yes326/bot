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
