from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎓 My Profile"), KeyboardButton(text="📚 My Courses")],
            [KeyboardButton(text="🔎 Search"), KeyboardButton(text="⬆️ Upload")],
            [KeyboardButton(text="📝 Requests"), KeyboardButton(text="⚙️ Settings")],
            [KeyboardButton(text="🔔 Notifications"), KeyboardButton(text="❓ Help")],
        ],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Choose an option...",
    )
