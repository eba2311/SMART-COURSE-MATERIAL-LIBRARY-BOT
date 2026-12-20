from aiogram.fsm.state import State, StatesGroup


class UploadFlow(StatesGroup):
    waiting_course = State()
    waiting_category = State()
    waiting_title = State()
    waiting_file = State()
    waiting_attestation = State()
