def commands_kb():
    """Клавиатура со всеми командами — кнопки с callback_data cmd_info_<cmd>."""
    rows = [
        [types.InlineKeyboardButton(text="🔇 .mute", callback_data="cmd_info_.mute"),
         types.InlineKeyboardButton(text="🔊 .unmute", callback_data="cmd_info_.unmute")],
        [types.InlineKeyboardButton(text="⚠️ .warn", callback_data="cmd_info_.warn"),
         types.InlineKeyboardButton(text="✅ .unwarn", callback_data="cmd_info_.unwarn")],
        [types.InlineKeyboardButton(text="ℹ️ .info", callback_data="cmd_info_.info"),
         types.InlineKeyboardButton(text="🌤 .weather", callback_data="cmd_info_.weather")],
        [types.InlineKeyboardButton(text="🌐 .translate", callback_data="cmd_info_.translate"),
         types.InlineKeyboardButton(text="🎲 .roll", callback_data="cmd_info_.roll")],
        [types.InlineKeyboardButton(text="🪙 .coin", callback_data="cmd_info_.coin"),
         types.InlineKeyboardButton(text="🎱 .8ball", callback_data="cmd_info_.8ball")],
        [types.InlineKeyboardButton(text="✊ .rps", callback_data="cmd_info_.rps"),
         types.InlineKeyboardButton(text="❌ .ttt", callback_data="cmd_info_.ttt")],
        [types.InlineKeyboardButton(text="🎯 .wordle", callback_data="cmd_info_.wordle"),
         types.InlineKeyboardButton(text="📨 .spam", callback_data="cmd_info_.spam")],
        [types.InlineKeyboardButton(text="🤖 .avto", callback_data="cmd_info_.avto"),
         types.InlineKeyboardButton(text="🔁 .st", callback_data="cmd_info_.st")],
        [types.InlineKeyboardButton(text="🌐 .angl", callback_data="cmd_info_.angl"),
         types.InlineKeyboardButton(text="⚙️ .maintenance", callback_data="cmd_info_.maintenance")],
        [types.InlineKeyboardButton(text="⬅️ Назад", callback_data="back")],
    ]
    return types.InlineKeyboardMarkup(inline_keyboard=rows)
