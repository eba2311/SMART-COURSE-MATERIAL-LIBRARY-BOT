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


def course_keyboard(courses: list[dict]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=f"{course['code']} — {course['name']}", callback_data=f"course:view:{course['id']}")]
        for course in courses
    ]
    buttons.append([InlineKeyboardButton(text="Main Menu", callback_data="menu:open")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


async def render_course_dashboard(bot_message: Message, course_id: str) -> None:
    client = ApiClient(bot_message.from_user.id)
    try:
        data = await client.get(f"/api/v1/courses/{course_id}/dashboard")
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            await bot_message.answer("❌ Course not found.")
        else:
            await bot_message.answer("The library service is unavailable right now.")
        return
    except httpx.HTTPError:
        await bot_message.answer("The library service is unavailable right now.")
        return
    finally:
        await client.close()

    course = data["course"]
    text = f"📘 <b>{course['code']} — {course['name']}</b>\n\n"
    buttons: list[list[InlineKeyboardButton]] = []
    for category in data["categories"]:
        resources = category["resources"]
        if not resources:
            continue
        text += f"<b>{category['name']}</b>\n"
        for resource in resources[:5]:
            text += f"• {resource['title']}\n"
            buttons.append([
                InlineKeyboardButton(
                    text=f"⬇️ {resource['title'][:35]}",
                    callback_data=f"resource:download:{resource['id']}",
                )
            ])
        text += "\n"
    if not buttons:
        text += "No published materials yet."
    buttons.append([InlineKeyboardButton(text="⬅️ My Courses", callback_data="course:list")])
    await bot_message.answer(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons), parse_mode="HTML")


@router.callback_query(F.data.startswith("course:view:"))
async def course_view(callback: CallbackQuery) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    await render_course_dashboard(callback.message, callback.data.split(":")[-1])
    await callback.answer()


@router.callback_query(F.data == "course:list")
async def course_list_callback(callback: CallbackQuery) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    await courses(callback.message)
    await callback.answer()


@router.callback_query(F.data.startswith("resource:download:"))
async def resource_download_callback(callback: CallbackQuery) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    resource_id = callback.data.split(":")[-1]
    client = ApiClient(callback.from_user.id)
    try:
        data = await client.post(f"/api/v1/resources/{resource_id}/access")
    except httpx.HTTPStatusError:
        await callback.message.answer("Create your profile with /start or the resource is unavailable.")
        await callback.answer()
        return
    except httpx.HTTPError:
        await callback.message.answer("The library service is unavailable right now.")
        await callback.answer()
        return
    finally:
        await client.close()
    await callback.message.answer(
        f"⬇️ <b>{data['filename']}</b>\n{data['download_url']}",
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(Command("download"))
async def download_resource(message: Message, command: CommandObject) -> None:
    resource_id = (command.args or "").strip()
    if not resource_id:
        await message.answer("Usage: /download <resource-id>")
        return
    client = ApiClient(message.from_user.id)
    try:
        data = await client.post(f"/api/v1/resources/{resource_id}/access")
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {401, 403, 404}:
            await message.answer("Create your profile with /start first or the resource was not found.")
        else:
            await message.answer("The library service is unavailable right now.")
        return
    except httpx.HTTPError:
        await message.answer("The library service is unavailable right now.")
        return
    finally:
        await client.close()
    await message.answer(f"{data['filename']}\n{data['download_url']}")


@router.message(Command("courses"))
async def courses(message: Message) -> None:
    client = ApiClient(message.from_user.id)
    try:
        data = await client.get("/api/v1/students/me/dashboard")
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
    if not data["relevant_courses"]:
        await message.answer("No courses found for your semester yet.")
        return
    text = "📚 <b>Your Courses</b>\n\n" + "\n".join(
        f"{index}. <b>{course['code']}</b> — {course['name']}\nID: <code>{course['id']}</code>"
        for index, course in enumerate(data["relevant_courses"], start=1)
    )
    await message.answer(
        text,
        reply_markup=course_keyboard(data["relevant_courses"]),
        parse_mode="HTML",
    )


@router.message(Command("course"))
async def course_dashboard(message: Message, command: CommandObject) -> None:
    course_id = (command.args or "").strip()
    if not course_id:
        await message.answer("Usage: /course <course-id>")
        return
    client = ApiClient(message.from_user.id)
    try:
        data = await client.get(f"/api/v1/courses/{course_id}/dashboard")
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            await message.answer("Course not found.")
        else:
            await message.answer("The library service is unavailable right now.")
        return
    except httpx.HTTPError:
        await message.answer("The library service is unavailable right now.")
        return
    finally:
        await client.close()
    course = data["course"]
    text = f"{course['code']} {course['name']}\n"
    for category in data["categories"]:
        if category["resources"]:
            names = "\n".join(f"  • {r['title']}" for r in category["resources"][:5])
            text += f"\n{category['name']}:\n{names}\n"
    await message.answer(text or "No published materials yet.")
