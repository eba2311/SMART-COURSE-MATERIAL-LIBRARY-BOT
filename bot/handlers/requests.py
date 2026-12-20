import httpx
from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from bot.services.api import ApiClient

router = Router()


@router.callback_query(F.data.startswith("request:cancel:"))
async def cancel_request_callback(callback: CallbackQuery) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    request_id = callback.data.split(":")[-1]
    client = ApiClient(callback.from_user.id)
    try:
        item = await client.post(f"/api/v1/requests/{request_id}/cancel")
    except httpx.HTTPError:
        await callback.message.answer("Could not cancel this request.")
        await callback.answer()
        return
    finally:
        await client.close()
    await callback.message.answer(
        f"✅ Request cancelled:\n<b>{item['title']}</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📝 View Requests", callback_data="requests:list")],
            [InlineKeyboardButton(text="🏠 Main Menu", callback_data="menu:open")],
        ]),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "requests:list")
async def requests_refresh_callback(callback: CallbackQuery) -> None:
    if callback.message:
        await list_requests(callback.message)
    await callback.answer()


@router.message(Command("request"))
async def create_request(message: Message, command: CommandObject) -> None:
    args = (command.args or "").strip()
    if "|" not in args:
        await message.answer("Usage: /request <course-id>|<material title>")
        return
    course_id, title = (part.strip() for part in args.split("|", 1))
    if not course_id or len(title) < 3:
        await message.answer("Usage: /request <course-id>|<material title>")
        return
    client = ApiClient(message.from_user.id)
    try:
        item = await client.post("/api/v1/requests", json={"course_id": course_id, "title": title, "details": ""})
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {401, 403, 404}:
            await message.answer("Create your profile with /start first.")
        else:
            await message.answer("The request could not be created.")
        return
    except httpx.HTTPError:
        await message.answer("The library service is unavailable right now.")
        return
    finally:
        await client.close()
    await message.answer(f"Request created: {item['title']} [{item['status']}]\nID: {item['id']}")


@router.message(Command("cancelrequest"))
async def cancel_request(message: Message, command: CommandObject) -> None:
    request_id = (command.args or "").strip()
    if not request_id:
        await message.answer("Usage: /cancelrequest <request-id>")
        return
    client = ApiClient(message.from_user.id)
    try:
        item = await client.post(f"/api/v1/requests/{request_id}/cancel")
    except httpx.HTTPStatusError:
        await message.answer("The request could not be cancelled.")
        return
    except httpx.HTTPError:
        await message.answer("The library service is unavailable right now.")
        return
    finally:
        await client.close()
    await message.answer(f"Request cancelled: {item['title']}")


@router.message(Command("requests"))
async def list_requests(message: Message) -> None:
    client = ApiClient(message.from_user.id)
    try:
        items = await client.get("/api/v1/requests?mine=true")
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {401, 404}:
            await message.answer("Create your profile with /start first.")
        else:
            await message.answer("The library service is unavailable right now.")
        return
    except httpx.HTTPError:
        await message.answer("The library service is unavailable right now.")
        return
    finally:
        await client.close()
    if not items:
        await message.answer(
            "📝 <b>No active requests</b>\n\n"
            "You can browse courses and upload or request missing material.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="📚 My Courses", callback_data="course:list")],
                [InlineKeyboardButton(text="🏠 Main Menu", callback_data="menu:open")],
            ]),
            parse_mode="HTML",
        )
        return
    buttons: list[list[InlineKeyboardButton]] = []
    for item in items[:10]:
        status = item.get("status", "")
        await message.answer(
            f"📝 <b>{item['title']}</b>\n"
            f"Course: {item.get('course_code') or '-'}\n"
            f"Status: <b>{status}</b>\n"
            f"ID: <code>{item['id']}</code>",
            parse_mode="HTML",
        )
        if status == "open":
            buttons.append([
                InlineKeyboardButton(text="❌ Cancel Request", callback_data=f"request:cancel:{item['id']}"),
            ])
    buttons.append([
        InlineKeyboardButton(text="🔄 Refresh", callback_data="requests:list"),
        InlineKeyboardButton(text="🏠 Main Menu", callback_data="menu:open"),
    ])
    await message.answer(
        "Choose an action:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )
