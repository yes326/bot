@dp.callback_query(F.data == "cmd_list")
async def cb_cmds(callback: types.CallbackQuery):
    from config import OWNER_ID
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
