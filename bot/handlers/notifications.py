import httpx
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.keyboards.menu import section_keyboard
from bot.services.api import ApiClient

router = Router()


@router.callback_query(F.data == "notifications:list")
async def notifications_refresh_callback(callback: CallbackQuery) -> None:
    if callback.message:
        await notifications(callback.message)
    await callback.answer()


@router.message(Command("notifications"))
async def notifications(message: Message) -> None:
    client = ApiClient(message.from_user.id)
    try:
        items = await client.get("/api/v1/notifications")
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {401, 404}:
            await message.answer("Create your profile with /start first.")
            return
        await message.answer("The library service is unavailable right now.")
        return
    except httpx.HTTPError:
        await message.answer("The library service is unavailable right now.")
        return
    finally:
        await client.close()
    if not items:
        await message.answer("🔔 <b>No notifications yet.</b>", reply_markup=section_keyboard(notifications=True), parse_mode="HTML")
        return
    for item in items[:5]:
        await message.answer(f"{item['title']}\n{item['body']}")
