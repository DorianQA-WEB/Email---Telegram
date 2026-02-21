"""
Telegram Bot, который принимает текстовый файл .txt от пользователя
и отправляет его содержимое обратно в чат (или в заданный приватный чат).
Использует библиотеку aiogram.
"""

import asyncio
import os
import tempfile
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message
from pyexpat.errors import messages

# ===== НАСТРОЙКИ =====
BOT_TOKEN = "8030333166:AAGP7qSf-pP0KylnWlyUxMV-4kUemWhESGU"  # замените на токен вашего бота
# Если нужно отправлять содержимое в конкретный приватный чат (например, канал или группу),
# укажите его ID здесь (целое число со знаком, для каналов с минусом).
# Если оставить None, бот отправит туда же, откуда пришел файл.
TARGET_CHAT_ID = 00000  # например, -1001234567890
# =====================

async def main():
    #load_dotenv()
    bot = Bot(token=BOT_TOKEN)
    dp.startup.register(startup)
    dp.shutdown.register(shutdown)
    await dp.start_polling(bot)

dp = Dispatcher()

async def startup(dispatcher: Dispatcher):
    print("Бот запущен...")

async def shutdown(dispatcher: Dispatcher):
    print("Отключение бота...")


@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.reply(
        "Привет! Я бот для пересылки текстовых файлов.\n"
        "Отправь мне файл с расширением .txt, и я отправлю его содержимое "
        + ("в указанный чат." if TARGET_CHAT_ID else "обратно тебе.")
    )

@dp.message(lambda msg: msg.document)
async def handle_document(message: Message):
    doc = message.document

    # Проверяем, что это текстовый файл (по расширению или MIME-типу)
    if not (doc.file_name.endswith('.txt') or doc.mime_type == 'text/plain'):
        await message.reply("Пожалуйста, отправьте файл с расширением .txt")
        return

    await message.reply("Файл получен, читаю содержимое...")

    try:
        # Скачиваем файл во временную директорию
        file = await message.bot.get_file(doc.file_id)
        with tempfile.NamedTemporaryFile(mode='w+', encoding='utf-8', suffix='.txt', delete=False) as tmp:
            file_path = tmp.name
        await message.bot.download_file(file.file_path, file_path)

        # Читаем содержимое
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Удаляем временный файл
        os.unlink(file_path)

        if not content.strip():
            await message.reply("Файл пуст.")
            return

        # Определяем целевой чат
        chat_id = TARGET_CHAT_ID if TARGET_CHAT_ID else message.chat.id

        # Разбиваем на части, если сообщение слишком длинное (лимит Telegram ~4096 символов)
        max_len = 4000
        parts = [content[i:i+max_len] for i in range(0, len(content), max_len)]
        for part in parts:
            await message.bot.send_message(chat_id=chat_id, text=part)

        # Уведомляем отправителя, если отправляли не в тот же чат
        if TARGET_CHAT_ID:
            await message.reply("Содержимое файла отправлено.")

    except Exception as e:
        await message.reply(f"Произошла ошибка: {e}")


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот выключен")