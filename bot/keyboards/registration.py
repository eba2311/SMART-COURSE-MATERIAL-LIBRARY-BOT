from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def universities_keyboard(universities: list[dict]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=u["name"], callback_data=f"reg:uni:{u['id']}")] for u in universities
        ] + [[InlineKeyboardButton(text="Cancel registration", callback_data="reg:cancel")]]
    )


def departments_keyboard(departments: list[dict]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=d["name"], callback_data=f"reg:dep:{d['id']}")] for d in departments
        ] + [[InlineKeyboardButton(text="Back", callback_data="reg:back:university"), InlineKeyboardButton(text="Cancel", callback_data="reg:cancel")]]
    )


def semesters_keyboard(semesters: list[dict]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=s["name"],
                    callback_data=f"reg:sem:{s['id']}",
                )
            ]
            for s in semesters
        ] + [[InlineKeyboardButton(text="Back", callback_data="reg:back:department"), InlineKeyboardButton(text="Cancel", callback_data="reg:cancel")]]
    )
