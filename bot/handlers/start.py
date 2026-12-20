from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.keyboards.menu import main_menu_keyboard
from bot.keyboards.registration import universities_keyboard
from bot.services.api import ApiClient
from bot.states.registration import Registration

router = Router()


@router.message(Command("menu"))
async def menu(message: Message) -> None:
    await message.answer("Main menu:", reply_markup=main_menu_keyboard())


@router.message(F.text.in_({"Profile", "Courses", "Search", "Upload", "Requests", "Settings"}))
async def menu_action(message: Message) -> None:
    command_map = {
        "Profile": "/profile",
        "Courses": "/courses",
        "Search": "/search",
        "Upload": "/upload",
        "Requests": "/requests",
        "Settings": "/settings",
    }
    label = message.text or ""
    await message.answer(
        f"Use {command_map[label]}",
        reply_markup=main_menu_keyboard(),
    )


@router.message(CommandStart())
async def start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Welcome to SCML - Smart Course Material Library.\n"
        "This registration setup will guide you through university, faculty, department, year, and semester.",
        reply_markup=main_menu_keyboard(),
    )
    await message.answer("What is your full name?")
    await state.set_state(Registration.waiting_full_name)


@router.message(Registration.waiting_full_name)
async def full_name(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 2:
        await message.answer("Please send a valid full name.")
        return
    await state.update_data(full_name=message.text.strip())
    client = ApiClient(message.from_user.id if message.from_user else None)
    try:
        universities = await client.get("/api/v1/universities")
    finally:
        await client.close()
    await message.answer("Choose your university:", reply_markup=universities_keyboard(universities))
    await state.set_state(Registration.waiting_university)
