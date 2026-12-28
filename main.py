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
