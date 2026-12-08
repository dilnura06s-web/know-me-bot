import os
import logging
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes
)

# BotFather tokenini hostingdagi BOT_TOKEN environment variable sifatida kiriting.
TOKEN = os.getenv("BOT_TOKEN")
BOT_USERNAME = os.getenv("BOT_USERNAME", "").lstrip("@")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Savollarni va variantlarni xohlaganingizcha o'zgartiring.
QUESTIONS = [
    {
        "q": "Dilnuraning tug'ilgan kuni qachon?",
        "options": ["24-iyun", "19-may", "24-mart", "3-avgust"],
        "correct": 0,
    },
    {
        "q": "Dilnuraning burji qaysi?",
        "options": ["Buzoq", "Qisqichbaqa", "Arslon", "Qo'y"],
        "correct": 1,
    },
    {
        "q": "Dilnura qaysi universitetda o'qiydi?",
        "options": [
            "Urganch davlat pedagogika instituti",
            "Toshkent davlat iqtisodiyot universiteti",
            "Jahon iqtisodiyoti va diplomatiya universiteti",
            "Toshkent davlat sharqshunoslik universiteti",
        ],
        "correct": 0,
    },
    {
        "q": "Dilnuraning yo'nalishi qaysi?",
        "options": [
            "Iqtisodiyot",
            "Xorijiy til va adabiyot (ingliz tili)",
            "Tibbiyot",
            "Huquqshunoslik",
        ],
        "correct": 1,
    },
    {
        "q": "Dilnuraning bo'yi necha santimetr?",
        "options": ["160 sm", "165 sm", "167 sm", "170 sm"],
        "correct": 2,
    },
    {
        "q": "Dilnura qaysi tilda C1 darajaga ega ekanini aytgan?",
        "options": ["Rus tili", "Nemis tili", "Turk tili", "Ingliz tili"],
        "correct": 3,
    },
    {
        "q": "Dilnura qaysi shaharda o'qish va ishlash bilan shug'ullanmoqda?",
        "options": ["Samarqand", "Toshkent", "Buxoro", "Nukus"],
        "correct": 1,
    },
    {
        "q": "Dilnura qaysi kasbga ham qiziqadi?",
        "options": ["Styuardessa", "Arxitektor", "Veterinar", "Dasturchi"],
        "correct": 0,
    },
    {
        "q": "Dilnura qaysi telefondan foydalanadi?",
        "options": [
            "iPhone 13",
            "iPhone 14 Pro",
            "iPhone 16 Pro Max",
            "Samsung Galaxy S24",
        ],
        "correct": 2,
    },
    {
        "q": "Dilnura qaysi sport turida universitetda 1-o'rin olgan?",
        "options": ["Basketbol", "Voleybol", "Tennis", "Suzish"],
        "correct": 1,
    },
]

# Har bir Telegram foydalanuvchisining holati alohida saqlanadi.
# Bepul/oddiy ishga tushirishda xotirada turadi; bot qayta ishga tushsa,
# davom etayotgan testlar yangidan boshlanadi.
user_sessions = {}


def question_keyboard(index: int):
    question = QUESTIONS[index]
    rows = [
        [InlineKeyboardButton(option, callback_data=f"answer:{index}:{option_index}")]
        for option_index, option in enumerate(question["options"])
    ]
    return InlineKeyboardMarkup(rows)


async def send_question(chat_id: int, index: int, context: ContextTypes.DEFAULT_TYPE):
    q = QUESTIONS[index]
    await context.bot.send_message(
        chat_id=chat_id,
        text=f"⭐ Savol {index + 1}/{len(QUESTIONS)}\n\n{q['q']}",
        reply_markup=question_keyboard(index),
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_sessions[user.id] = {"index": 0, "score": 0, "answered": set()}
    await update.message.reply_text(
        "💗 KNOW ME ga xush kelibsiz!\n\n"
        "Dilnura haqida 10 ta savolga javob bering.\n"
        "Har bir to'g'ri javob uchun ⭐ olasiz.\n\n"
        "Tayyormisiz? Testni boshlaymiz!"
    )
    await send_question(update.effective_chat.id, 0, context)


async def answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id

    session = user_sessions.get(user_id)
    if not session:
        await query.edit_message_text("Test sessiyasi topilmadi. /start buyrug'i bilan qayta boshlang.")
        return

    try:
        _, q_index, option_index = query.data.split(":")
        q_index, option_index = int(q_index), int(option_index)
    except (ValueError, AttributeError):
        return

    # Eski savol tugmalarini qayta bosishdan himoya.
    if q_index != session["index"] or q_index in session["answered"]:
        await query.answer("Bu savolga javob berilgansiz.", show_alert=True)
        return

    session["answered"].add(q_index)
    correct = QUESTIONS[q_index]["correct"]

    if option_index == correct:
        session["score"] += 1
        feedback = "To'g'ri! ⭐ +1 yulduz"
    else:
        correct_answer = QUESTIONS[q_index]["options"][correct]
        feedback = f"Bu safar topolmadingiz. To'g'ri javob: {correct_answer}"

    await query.edit_message_text(feedback)
    session["index"] += 1

    if session["index"] < len(QUESTIONS):
        await send_question(query.message.chat_id, session["index"], context)
    else:
        score = session["score"]
        total = len(QUESTIONS)
        percent = round(score / total * 100)
        result = (
            f"🎀 Test tugadi!\n\n"
            f"Siz {total} ta savoldan {score} tasiga to'g'ri javob berdingiz.\n"
            f"Natija: {percent}%\n"
            f"Yig'ilgan yulduzlar: {'⭐' * score if score else '—'}\n\n"
        )
        if score == 10:
            result += "🏆 Dilnurani juda yaxshi bilarkansiz!"
        elif score >= 7:
            result += "💗 Juda yaxshi natija!"
        elif score >= 4:
            result += "✨ Yomon emas, yana urinib ko'ring!"
        else:
            result += "🎀 Dilnurani yaxshiroq tanib oling va qayta urinib ko'ring!"

        buttons = [[InlineKeyboardButton("🔄 Qayta o'ynash", callback_data="restart")]]
        if BOT_USERNAME:
            share_text = "Dilnura haqida KNOW ME testini yechib ko'r! ⭐"
            share_url = f"https://t.me/{BOT_USERNAME}?start=challenge"
            buttons.append([
                InlineKeyboardButton(
                    "📤 Do'stga ulashish",
                    url=f"https://t.me/share/url?url={share_url}&text={share_text.replace(' ', '%20')}"
                )
            ])
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text=result,
            reply_markup=InlineKeyboardMarkup(buttons),
        )
        user_sessions.pop(user_id, None)


async def restart_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_sessions[query.from_user.id] = {"index": 0, "score": 0, "answered": set()}
    await query.edit_message_text("💗 Qayta boshladik!")
    await send_question(query.message.chat_id, 0, context)


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable kiritilmagan.")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(answer, pattern=r"^answer:"))
    app.add_handler(CallbackQueryHandler(restart_callback, pattern=r"^restart$"))
    app.run_polling()


if __name__ == "__main__":
    main()
