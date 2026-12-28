async def send_confirm(bot, cid, text, conn=None, sec=None, kb=None):
    """
    Отправляет сообщение в бизнес-чат.
    sec — оставлен для совместимости, но НЕ используется (сообщение не удаляется).
    """
    try:
        kw = {"chat_id": cid, "text": text}
        if conn:
            kw["business_connection_id"] = conn
        if kb:
            kw["reply_markup"] = kb
        msg = await bot.send_message(**kw)
        return msg
    except Exception as e:
        logging.error(f"send_confirm: {e}")
        return None
