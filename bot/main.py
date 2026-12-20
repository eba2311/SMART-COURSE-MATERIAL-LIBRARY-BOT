import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.types import BotCommand, Message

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
    await bot.set_my_commands([
        BotCommand(command="start", description="Start or restart registration"),
        BotCommand(command="menu", description="Open the main menu"),
        BotCommand(command="profile", description="View your profile"),
        BotCommand(command="courses", description="View your courses"),
        BotCommand(command="search", description="Search course materials"),
        BotCommand(command="upload", description="Upload a resource"),
        BotCommand(command="requests", description="View your requests"),
        BotCommand(command="notifications", description="View notifications"),
        BotCommand(command="settings", description="Notification settings"),
        BotCommand(command="help", description="How to use SCML"),
    ])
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
