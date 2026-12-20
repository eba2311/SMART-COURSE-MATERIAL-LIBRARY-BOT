from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)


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


def section_keyboard(*, profile: bool = False, courses: bool = False,
                    search: bool = False, upload: bool = False,
                    requests: bool = False, settings: bool = False,
                    notifications: bool = False) -> InlineKeyboardMarkup:
    buttons: list[list[InlineKeyboardButton]] = []
    if profile:
        buttons.append([
            InlineKeyboardButton(text="✏️ Edit Name", callback_data="profile:edit"),
            InlineKeyboardButton(text="🗑️ Remove Name", callback_data="profile:remove"),
        ])
    if courses:
        buttons.append([InlineKeyboardButton(text="📚 Open My Courses", callback_data="course:list")])
    if search:
        buttons.append([InlineKeyboardButton(text="🔎 Search Again", callback_data="search:prompt")])
    if upload:
        buttons.append([InlineKeyboardButton(text="⬆️ Start Upload", callback_data="upload:start")])
    if requests:
        buttons.append([InlineKeyboardButton(text="📝 Refresh Requests", callback_data="requests:list")])
    if settings:
        buttons.append([
            InlineKeyboardButton(text="Uploads On", callback_data="settings:notify_uploads:on"),
            InlineKeyboardButton(text="Uploads Off", callback_data="settings:notify_uploads:off"),
        ])
        buttons.append([
            InlineKeyboardButton(text="Requests On", callback_data="settings:notify_requests:on"),
            InlineKeyboardButton(text="Requests Off", callback_data="settings:notify_requests:off"),
        ])
    if notifications:
        buttons.append([InlineKeyboardButton(text="🔄 Refresh", callback_data="notifications:list")])
    buttons.append([
        InlineKeyboardButton(text="🏠 Main Menu", callback_data="menu:open"),
        InlineKeyboardButton(text="❓ Help", callback_data="menu:help"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
