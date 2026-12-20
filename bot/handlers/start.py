from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.handlers import notifications as notifications_handler
from bot.handlers import profile as profile_handler
from bot.handlers import requests as requests_handler
from bot.handlers import resources as resources_handler
from bot.handlers import settings as settings_handler
from bot.handlers import upload as upload_handler
from bot.handlers.search import SearchFlow
from bot.keyboards.menu import main_menu_keyboard
from bot.keyboards.registration import universities_keyboard
from bot.services.api import ApiClient
from bot.states.registration import Registration

router = Router()


@router.callback_query(F.data == "menu:open")
async def menu_open_callback(callback: CallbackQuery) -> None:
    if callback.message:
        await callback.message.answer(
            "📚 <b>SCML Main Menu</b>\nChoose what you want to do:",
            reply_markup=main_menu_keyboard(),
            parse_mode="HTML",
        )
    await callback.answer()


@router.callback_query(F.data == "menu:help")
async def menu_help_callback(callback: CallbackQuery) -> None:
    if callback.message:
        await help_menu(callback.message)
    await callback.answer()


@router.message(Command("menu"))
async def menu(message: Message) -> None:
    await message.answer(
        "📚 <b>SCML Main Menu</b>\nChoose what you want to do below:",
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML",
    )


@router.message(Command("help"))
async def help_menu(message: Message) -> None:
    await message.answer(
        "❓ <b>How to use SCML</b>\n\n"
        "🎓 <b>Profile</b> — view or edit your student profile\n"
        "📚 <b>Courses</b> — view courses for your semester\n"
        "🔎 <b>Search</b> — send <code>/search topic</code>\n"
        "⬆️ <b>Upload</b> — submit a PDF, PPT, exam, or other approved material\n"
        "📝 <b>Requests</b> — view or create missing-material requests\n"
        "🔔 <b>Notifications</b> — view approval and moderation updates\n"
        "⚙️ <b>Settings</b> — control notification preferences\n\n"
        "Name: <code>/editname New Name</code>\n"
        "Remove name: <code>/removename</code>\n"
        "Download: <code>/download RESOURCE_ID</code>\n"
        "Restart registration: <code>/start</code>",
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML",
    )


@router.message(F.text.in_({
    "🎓 My Profile",
    "📚 My Courses",
    "🔎 Search",
    "⬆️ Upload",
    "📝 Requests",
    "⚙️ Settings",
    "🔔 Notifications",
    "❓ Help",
    "My Profile",
    "Courses",
    "Search",
    "Upload",
    "Requests",
    "Settings",
    "Notifications",
    "Help",
}))
async def menu_action(message: Message, state: FSMContext) -> None:
    label = (message.text or "").strip()
    if label in {"🎓 My Profile", "My Profile"}:
        await profile_handler.profile(message)
    elif label in {"📚 My Courses", "Courses"}:
        await resources_handler.courses(message)
    elif label in {"🔎 Search", "Search"}:
        await state.set_state(SearchFlow.waiting_query)
        await message.answer(
            "🔎 <b>What would you like to find?</b>\n"
            "Send a course name, resource title, or topic.",
            reply_markup=main_menu_keyboard(),
            parse_mode="HTML",
        )
    elif label in {"⬆️ Upload", "Upload"}:
        await upload_handler.start_upload(message, state)
    elif label in {"📝 Requests", "Requests"}:
        await requests_handler.list_requests(message)
    elif label in {"⚙️ Settings", "Settings"}:
        await settings_handler.settings_menu(message)
    elif label in {"🔔 Notifications", "Notifications"}:
        await notifications_handler.notifications(message)
    elif label in {"❓ Help", "Help"}:
        await help_menu(message)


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
