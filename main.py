@dp.callback_query(F.data.startswith("cmd_info_"))
async def cb_cmd_info(callback: types.CallbackQuery):
    from texts import COMMAND_DESCRIPTIONS
    cmd = callback.data[len("cmd_info_"):]
    text = COMMAND_DESCRIPTIONS.get(cmd)
    if not text:
        await callback.answer("❌ Описание не найдено", show_alert=True)
        return
    await callback.answer(text, show_alert=True)
