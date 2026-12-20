from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Profile"), KeyboardButton(text="Courses")],
            [KeyboardButton(text="Search"), KeyboardButton(text="Upload")],
            [KeyboardButton(text="Requests"), KeyboardButton(text="Settings")],
        ],
        resize_keyboard=True,
    )
