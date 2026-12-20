import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message

from bot.config import bot_settings
from bot.handlers import (
    notifications,
    profile,
    registration,
    requests,
    resources,
    search,
    settings,
    start,
    upload,
)

logging.basicConfig(level=logging.INFO)


async def main() -> None:
    if not bot_settings.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")
    bot = Bot(token=bot_settings.telegram_bot_token)
    dp = Dispatcher()
    for module in (start, registration, profile, resources, search, notifications, requests, settings, upload):
        dp.include_router(module.router)

    @dp.message(F.text)
    async def unknown_message(message: Message) -> None:
        if (message.text or "").startswith("/"):
            await message.answer(
                "❓ Unknown command.\nUse /help or choose an option from the main menu.",
                reply_markup=start.main_menu_keyboard(),
            )

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
