import httpx
from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from bot.services.api import ApiClient

router = Router()


class ProfileName(StatesGroup):
    waiting_name = State()


@router.message(Command("editname"))
async def edit_name(message: Message, state: FSMContext) -> None:
    await state.set_state(ProfileName.waiting_name)
    await message.answer("Send the new student name:")


@router.message(ProfileName.waiting_name)
async def save_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if len(name) < 2:
        await message.answer("Please enter at least 2 characters.")
        return
    client = ApiClient(message.from_user.id)
    try:
        await client.patch("/api/v1/students/me", json={"full_name": name})
    except httpx.HTTPError:
        await message.answer("Could not update the name.")
        return
    finally:
        await client.close()
    await state.clear()
    await message.answer(f"Name updated to: {name}")


@router.message(Command("removename"))
async def remove_name(message: Message) -> None:
    client = ApiClient(message.from_user.id)
    try:
        await client.delete("/api/v1/students/me/name")
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {401, 404}:
            await message.answer("Create your profile with /start first.")
        else:
            await message.answer("Could not remove the name.")
        return
    except httpx.HTTPError:
        await message.answer("Could not remove the name.")
        return
    finally:
        await client.close()
    await message.answer("Student name removed.")


@router.message(Command("profile"))
async def profile(message: Message) -> None:
    client = ApiClient(message.from_user.id)
    try:
        data = await client.get("/api/v1/students/me/dashboard")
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
    p = data["profile"]
    await message.answer(
        "🎓 <b>Your Student Profile</b>\n\n"
        f"👤 <b>Name:</b> {p.get('full_name') or 'Not set'}\n"
        f"🏫 <b>University:</b> {p.get('university_name') or '-'}\n"
        f"🏛️ <b>Department:</b> {p.get('department_name') or '-'}\n"
        f"⭐ <b>Points:</b> {p.get('points', 0)}\n"
        f"📚 <b>Relevant courses:</b> {len(data['relevant_courses'])}",
        parse_mode="HTML",
    )
