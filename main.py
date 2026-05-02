import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
BTC_WALLET = os.getenv("BTC_WALLET")
CENTRAL_CHANNEL_ID = int(os.getenv("CENTRAL_CHANNEL_ID"))

CHANNEL_NAMES = {
    "channel_1": "Первый канал",
    "channel_2": "Второй канал",
    "channel_3": "Третий канал",
    "channel_4": "Четвёртый канал",
    "channel_5": "Пятый канал",
    "channel_6": "Шестой канал",
}

user_source = {}

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

def get_main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✍️ Написать админу", callback_data="write_to_admin")],
        [InlineKeyboardButton(text="💸 Задонатить Bitcoin", callback_data="donate")]
    ])

@dp.message(Command("start"))
async def send_welcome(message: types.Message):
    args = message.text.split()
    payload = args[1] if len(args) > 1 else None
    if payload and payload in CHANNEL_NAMES:
        user_source[message.from_user.id] = payload
        channel_display_name = CHANNEL_NAMES[payload]
        await message.answer(
            f"👋 Привет! Ты перешёл из канала **{channel_display_name}**.\nВыбери действие:",
            reply_markup=get_main_keyboard(),
            parse_mode="Markdown"
        )
    else:
        user_source[message.from_user.id] = "неизвестный канал"
        await message.answer(
            "👋 Привет! Я бот для связи с администратором.\nВыбери действие:",
            reply_markup=get_main_keyboard()
        )

@dp.callback_query(F.data == "write_to_admin")
async def process_write_to_admin(callback_query: types.CallbackQuery):
    await bot.answer_callback_query(callback_query.id, text="Напишите ваше сообщение.")
    await bot.send_message(callback_query.from_user.id, "📨 Напишите ваше сообщение администратору. Оно будет доставлено в канал.")

@dp.callback_query(F.data == "donate")
async def process_donate(callback_query: types.CallbackQuery):
    await bot.answer_callback_query(callback_query.id, text="Спасибо за поддержку!")
    await bot.send_message(callback_query.from_user.id, f"🙏 Спасибо!\n\nBitcoin адрес:\n`{BTC_WALLET}`", parse_mode="Markdown")

@dp.message()
async def forward_user_message(message: types.Message):
    if message.text and message.text.startswith('/'):
        return
    user_id = message.from_user.id
    source_key = user_source.get(user_id, "неизвестный канал")
    channel_name = CHANNEL_NAMES.get(source_key, source_key)
    username = f"@{message.from_user.username}" if message.from_user.username else "нет username"

    if message.text:
        text = f"📨 **Новое сообщение от** {username} (ID: {user_id})\n📢 **Источник:** {channel_name}\n💬 {message.text}"
        await bot.send_message(CENTRAL_CHANNEL_ID, text, parse_mode="Markdown")
    elif message.photo or message.video or message.document:
        caption = f"📨 **Новое сообщение от** {username} (ID: {user_id})\n📢 **Источник:** {channel_name}"
        await message.copy_to(CENTRAL_CHANNEL_ID, caption=caption, parse_mode="Markdown")
    else:
        await bot.send_message(CENTRAL_CHANNEL_ID, f"⚠️ Сообщение от {username} (ID: {user_id}) из {channel_name}, но тип не поддерживается.")
    await message.reply("✅ Ваше сообщение отправлено администратору!")

async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())