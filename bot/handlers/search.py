import httpx
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.services.api import ApiClient

router = Router()


@router.message(Command("search"))
async def search(message: Message) -> None:
    query = (message.text or "").removeprefix("/search").strip()
    if len(query) < 2:
        await message.answer("Usage: /search data structures")
        return
    client = ApiClient(message.from_user.id)
    try:
        data = await client.get("/api/v1/search", params={"q": query, "limit": 10})
    except httpx.HTTPError:
        await message.answer("The library service is unavailable right now.")
        return
    finally:
        await client.close()
    lines: list[str] = []
    for item in data.get("resources", [])[:5]:
        course = item.get("course_code") or item.get("subtitle") or "Resource"
        resource_id = item.get("id")
        line = f"{item['title']} ({course})"
        if resource_id:
            line += f"\nResource ID: {resource_id}\n/download {resource_id}"
        lines.append(line)
    for item in data.get("courses", [])[:5]:
        lines.append(f"{item['title']} ({item['subtitle']})")
    await message.answer(
        (
            "🔎 <b>Search Results</b>\n\n" + "\n\n".join(lines)
            if lines
            else "🔎 <b>No results found</b>\nTry a shorter or more general search."
        ),
        parse_mode="HTML",
    )
