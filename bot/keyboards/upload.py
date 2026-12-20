from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def courses_keyboard(courses: list[dict]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"{c['code']} {c['name']}", callback_data=f"up:course:{c['id']}")]
            for c in courses
        ]
    )


def categories_keyboard(categories: list[dict]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=c["name"], callback_data=f"up:category:{c['id']}")]
            for c in categories
        ]
    )


def attestation_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="I have the right to share this", callback_data="up:attest:yes")],
            [InlineKeyboardButton(text="Cancel", callback_data="up:attest:no")],
        ]
    )
