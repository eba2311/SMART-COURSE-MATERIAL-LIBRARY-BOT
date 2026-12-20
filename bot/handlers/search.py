import httpx
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from bot.keyboards.menu import main_menu_keyboard
from bot.services.api import ApiClient

router = Router()


class SearchFlow(StatesGroup):
    waiting_query = State()


@router.callback_query(F.data == "search:prompt")
async def search_prompt_callback(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SearchFlow.waiting_query)
    if callback.message:
        await callback.message.answer(
            "🔎 <b>What would you like to find?</b>\nSend a course name, resource title, or topic.",
            reply_markup=main_menu_keyboard(),
            parse_mode="HTML",
        )
    await callback.answer()


@router.message(Command("search"))
async def search(message: Message) -> None:
    query = (message.text or "").removeprefix("/search").strip()
    if len(query) >= 2:
        await run_search(message, query)
        return
    buttons = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔎 Search Again", callback_data="search:prompt")],
        [InlineKeyboardButton(text="🏠 Main Menu", callback_data="menu:open")],
    ])
    await message.answer(
        "🔎 <b>What would you like to find?</b>\n"
        "Send a course name, resource title, or topic.",
        reply_markup=buttons,
        parse_mode="HTML",
    )


@router.message(SearchFlow.waiting_query)
async def prompted_search(message: Message, state: FSMContext) -> None:
    query = (message.text or "").strip()
    await state.clear()
    if len(query) < 2:
        await message.answer("Please enter at least 2 characters.")
        return
    await run_search(message, query)


async def run_search(message: Message, query: str) -> None:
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
