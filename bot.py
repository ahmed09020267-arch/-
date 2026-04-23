import os
import uuid
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, MessageHandler, filters, CommandHandler, CallbackQueryHandler, ContextTypes
import google.generativeai as genai
from gtts import gTTS

GENAI_API_KEY = os.getenv("GENAI_API_KEY")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

genai.configure(api_key=GENAI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

def gen_number(country):
    prefixes = {
        "sudani": ["091", "012", "096"],
        "egypt": ["010", "011", "012", "015"],
        "saudi": ["050", "053", "054", "055", "056", "058", "059"],
        "germany": ["0151", "0152", "0157", "0160", "0170", "0171"],
        "yemen": ["070", "071", "073", "077", "078"]
    }
    prefix = random.choice(prefixes[country])
    if country == "germany":
        return f"+49 {prefix}{random.randint(1000000, 9999999)}"
    else:
        return f"{prefix}{random.randint(1000000, 9999999)}"

def gen_otp():
    return f"{random.randint(100000, 999999)}"

def main_menu():
    keyboard = [
        [InlineKeyboardButton("🇸🇩 السودان", callback_data='sudani'),
         InlineKeyboardButton("🇪🇬 مصر", callback_data='egypt')],
        [InlineKeyboardButton("🇸🇦 السعودية", callback_data='saudi'),
         InlineKeyboardButton("🇩🇪 ألمانيا", callback_data='germany')],
        [InlineKeyboardButton("🇾🇪 اليمن", callback_data='yemen')],
    ]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً بيك 👋\nأنا بوت AI + أرقام وهمية\n\n"
        "1. رسل أي سؤال عشان أرد عليك بالذكاء الاصطناعي\n"
        "2. أرسل /numbers عشان تولد أرقام وهمية\n"
        "3. اكتب 'صوت' مع سؤالك عشان أرد بصوت"
    )

async def numbers_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "اختر الدولة لتوليد رقم وهمي + OTP:",
        reply_markup=main_menu()
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    country = query.data
    number = gen_number(country)
    otp = gen_otp()
    country_names = {
        "sudani": "السودان 🇸🇩", "egypt": "مصر 🇪🇬", "saudi": "السعودية 🇸🇦",
        "germany": "ألمانيا 🇩🇪", "yemen": "اليمن 🇾🇪"
    }
    await query.edit_message_text(
        f"**{country_names[country]}**\n\n"
        f"📱 الرقم: `{number}`\n"
        f"🔑 كود OTP: `{otp}`\n\n"
        f"_أرقام وهمية للتجربة فقط_",
        parse_mode='Markdown',
        reply_markup=main_menu()
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text or update.message.text.startswith('/'):
        return
    user_text = update.message.text
    chat_id = update.message.chat_id
    msg = await update.message.reply_text("جاري التفكير... ⏳")
    try:
        response = model.generate_content(user_text)
        bot_reply = response.text if response and getattr(response, "text", None) else "ما قدرت أرد 😅"
        if "صوت" in user_text:
            file = f"voice_{uuid.uuid4().hex}.mp3"
            clean = bot_reply[:200].replace("*", "").replace("#", "")
            tts = gTTS(text=clean, lang='ar')
            tts.save(file)
            with open(file, 'rb') as audio:
                await context.bot.send_voice(chat_id=chat_id, voice=audio)
            os.remove(file)
        await msg.edit_text(bot_reply)
    except Exception as e:
        await msg.edit_text(f"❌ خطأ: {str(e)[:100]}")

def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("numbers", numbers_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Bot started ✅")
    app.run_polling()

if __name__ == "__main__":
    main()
