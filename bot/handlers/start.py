from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.keyboards.registration import universities_keyboard
from bot.services.api import ApiClient
from bot.states.registration import Registration

router = Router()


@router.message(CommandStart())
async def start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Welcome to SCML. What is your full name?")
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
