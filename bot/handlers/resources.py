import httpx
from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from bot.services.api import ApiClient

router = Router()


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
        f"{index}. <b>{course['code']}</b> — {course['name']}"
        for index, course in enumerate(data["relevant_courses"], start=1)
    )
    await message.answer(text, parse_mode="HTML")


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
