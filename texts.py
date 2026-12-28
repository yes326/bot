# -*- coding: utf-8 -*-
from config import CHANNEL_LINK, CHANNEL2_LINK

TEXT_MAIN_MENU = (
    "🏠 <b>Главное меню</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "🛡 <b>AntiSpam Defender</b> — защита от спама в бизнес-чатах Telegram.\n\n"
    "Подключите бота к своему аккаунту и управляйте командами прямо в переписке."
)

TEXT_HOWTO = (
    "📚 <b>Как подключить бота</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n\n"
    "1️⃣ Открой <b>Настройки</b> Telegram\n"
    "2️⃣ Перейди в раздел <b>Аккаунт</b>\n"
    "3️⃣ Нажми <b>Автоматизация чатов</b>\n"
    "4️⃣ Выбери <b>Чат-боты</b>\n"
    "5️⃣ Введи <code>@AntiSpam_Defender_bot</code>\n"
    "6️⃣ Нажми <b>Добавить</b>\n"
    "7️⃣ Включи разрешение <b>Reply to messages</b>\n\n"
    "<i>Готово!</i>"
)

TEXT_CMD_LIST = (
    "📖 <b>Команды бота</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n\n"
    "<b>🛡 Модерация</b>\n"
    "<code>.mute N</code>, <code>.unmute</code>, <code>.warn N</code>, <code>.unwarn</code>\n\n"
    "<b>🛠 Утилиты</b>\n"
    "<code>.info</code>, <code>.weather</code>, <code>.translate</code>, "
    "<code>.roll</code>, <code>.coin</code>, <code>.8ball</code>\n\n"
    "<b>🎮 Развлечения</b>\n"
    "<code>.rps</code>, <code>.ttt</code>, <code>.wordle</code>\n\n"
    "<b>💬 Спам</b>\n"
    "<code>.spam N текст</code>\n\n"
    "<b>🤖 Авторежимы</b>\n"
    "<code>.avto текст / off</code>, <code>.st / .st off</code>, "
    "<code>.angl / .angl off</code>\n\n"
    "<b>⚙️ Владелец</b>\n"
    "<code>.maintenance on/off</code>"
)

TEXT_REF = (
    "👥 <b>Пригласить друга</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "За каждого друга — <b>+3 дня</b>!\n\n"
    "Ваша ссылка:\n"
)

TEXT_SUB_MENU = (
    "💎 <b>Подписка</b>\n"
    "━━━━━━━━━━━━━━━━━━━━\n"
    "Выбери подходящий тариф:"
)

TEXT_TRIAL_ACTIVATED = "🎁 <b>Пробный период активирован!</b>\n\nВам доступно <b>7 дней</b> бесплатного использования."
TEXT_TRIAL_ALREADY_USED = "🎁 Пробный период уже был использован ранее."

COMMAND_DESCRIPTIONS = {
    ".mute": "🔇 <b>.mute N</b>\n\nЗамутить собеседника на N минут (по умолчанию 10).\nВо время мута все его сообщения автоматически удаляются.\n\nПример: <code>.mute 30</code>",
    ".unmute": "🔊 <b>.unmute</b>\n\nСнять мут с собеседника.\n\nПример: <code>.unmute</code>",
    ".warn": "⚠️ <b>.warn N</b>\n\nВыдать N предупреждений (по умолчанию 1).\nПри достижении 5 варнов — авто-мут на 60 минут.\n\nПример: <code>.warn 2</code>",
    ".unwarn": "✅ <b>.unwarn</b>\n\nСбросить все предупреждения с собеседника.\n\nПример: <code>.unwarn</code>",
    ".info": "ℹ️ <b>.info</b>\n\nПоказать информацию о собеседнике или о том, кому отвечаешь.\n\nПример: <code>.info</code>",
    ".weather": "🌤 <b>.weather город</b>\n\nПоказать погоду в указанном городе.\n\nПример: <code>.weather Москва</code>",
    ".translate": "🌐 <b>.translate текст</b>\n\nПеревести текст на русский язык.\n\nПример: <code>.translate hello world</code>",
    ".roll": "🎲 <b>.roll NdM</b>\n\nБросить кубики. N — количество, M — граней.\n\nПример: <code>.roll 2d6</code>",
    ".coin": "🪙 <b>.coin</b>\n\nПодбросить монетку.\n\nПример: <code>.coin</code>",
    ".8ball": "🎱 <b>.8ball вопрос</b>\n\nМагический шар ответит на твой вопрос.\n\nПример: <code>.8ball Будет ли удача?</code>",
    ".rps": "✊ <b>.rps</b>\n\nИгра «Камень-Ножницы-Бумага».\n\nПример: <code>.rps</code>",
    ".ttt": "❌⭕ <b>.ttt</b>\n\nКрестики-нолики против бота.\n\nПример: <code>.ttt</code>",
    ".wordle": "🎯 <b>.wordle</b>\n\nИгра Wordle — угадай слово из 5 букв за 5 попыток.\nНачать: <code>.wordle</code>\nУгадать: <code>.wordle слово</code>",
    ".spam": "📨 <b>.spam N текст</b>\n\nОтправить текст N раз подряд (макс. 20).\n\nПример: <code>.spam 5 Привет</code>",
    ".avto": "🤖 <b>.avto текст</b>\n\nАвтоответ: раз в 30 минут бот отправит этот текст на входящее.\nОтключить: <code>.avto off</code>\n\nПример: <code>.avto Я сейчас занят</code>",
    ".st": "🔁 <b>.st</b>\n\nРежим повтора — бот копирует слова собеседника.\nОтключить: <code>.st off</code>\n\nПример: <code>.st</code>",
    ".angl": "🌐 <b>.angl</b>\n\nАвтоперевод входящих сообщений на английский.\nОтключить: <code>.angl off</code>\n\nПример: <code>.angl</code>",
    ".maintenance": "🔧 <b>.maintenance on/off</b>\n\nВключить/выключить режим тех.работ (только владелец).\nВо время тех.работ бот рассылает уведомление всем пользователям.\n\nПример: <code>.maintenance on</code>",
}
