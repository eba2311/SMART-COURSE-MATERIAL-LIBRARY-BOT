"""Bot settings handler — lets users adjust their notification preferences."""
import httpx
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.keyboards.menu import section_keyboard
from bot.services.api import ApiClient

router = Router()


@router.callback_query(F.data.startswith("settings:"))
async def settings_toggle_callback(callback: CallbackQuery) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    parts = callback.data.split(":")
    if len(parts) != 3:
        await callback.answer()
        return
    field = parts[1]
    enabled = parts[2] == "on"
    client = ApiClient(callback.from_user.id)
    try:
        await client.patch("/api/v1/students/me", json={field: enabled})
    except httpx.HTTPError:
        await callback.message.answer("Could not update settings.")
    else:
        await callback.message.answer(
            f"{'✅' if enabled else '❌'} {field.replace('notify_', '').replace('_', ' ').title()} notifications turned {'on' if enabled else 'off'}."
        )
    finally:
        await client.close()
    await callback.answer()


@router.message(Command("settings"))
async def settings_menu(message: Message) -> None:
    """Show current notification preferences."""
    client = ApiClient(message.from_user.id if message.from_user else None)
    try:
        data = await client.get("/api/v1/students/me")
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

    prefs = {
        "notify_uploads": data.get("notify_uploads", True),
        "notify_requests": data.get("notify_requests", True),
        "notify_moderation": data.get("notify_moderation", True),
    }
    text = (
        "Your notification settings:\n"
        f"  Uploads:    {'✅ on' if prefs['notify_uploads'] else '❌ off'}\n"
        f"  Requests:   {'✅ on' if prefs['notify_requests'] else '❌ off'}\n"
        f"  Moderation: {'✅ on' if prefs['notify_moderation'] else '❌ off'}\n\n"
        "To toggle, use:\n"
        "  /notify_uploads on|off\n"
        "  /notify_requests on|off\n"
        "  /notify_moderation on|off"
    )
    await message.answer(text, reply_markup=section_keyboard(settings=True))


@router.message(Command("notify_uploads", "notify_requests", "notify_moderation"))
async def toggle_notification(message: Message) -> None:
    """Toggle a notification preference: /notify_uploads on|off"""
    if not message.text or not message.from_user:
        return
    parts = message.text.strip().split()
    command = parts[0].lstrip("/")
    value_str = parts[1].lower() if len(parts) > 1 else ""
    if value_str not in {"on", "off"}:
        await message.answer(f"Usage: /{command} on  or  /{command} off")
        return

    field = command  # e.g. "notify_uploads"
    enabled = value_str == "on"

    client = ApiClient(message.from_user.id)
    try:
        await client.patch("/api/v1/students/me", json={field: enabled})
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {401, 404}:
            await message.answer("Create your profile with /start first.")
            return
        await message.answer("Could not update preference.")
        return
    except httpx.HTTPError:
        await message.answer("The library service is unavailable right now.")
        return
    finally:
        await client.close()

    label = command.replace("notify_", "").replace("_", " ")
    await message.answer(f"{'✅' if enabled else '❌'} {label.title()} notifications turned {'on' if enabled else 'off'}.")
