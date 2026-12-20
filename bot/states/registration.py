from aiogram.fsm.state import State, StatesGroup


class Registration(StatesGroup):
    waiting_full_name = State()
    waiting_university = State()
    waiting_faculty = State()
    waiting_department = State()
    waiting_year = State()
    waiting_semester = State()
