from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def universities_keyboard(universities: list[dict]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=u["name"], callback_data=f"reg:uni:{u['id']}")]
        for u in universities
    ]
    buttons.append([InlineKeyboardButton(text="Cancel registration", callback_data="reg:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def faculties_keyboard(faculties: list[dict]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=f["name"], callback_data=f"reg:fac:{f['id']}")]
        for f in faculties
    ]
    buttons.append([
        InlineKeyboardButton(text="Back", callback_data="reg:back:university"),
        InlineKeyboardButton(text="Cancel", callback_data="reg:cancel"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def departments_keyboard(departments: list[dict]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=d["name"], callback_data=f"reg:dep:{d['id']}")]
        for d in departments
    ]
    buttons.append([
        InlineKeyboardButton(text="Back", callback_data="reg:back:faculty"),
        InlineKeyboardButton(text="Cancel", callback_data="reg:cancel"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def years_keyboard(years: list[dict]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(
            text=year.get("label") or f"Year {year.get('level', '')}".strip(),
            callback_data=f"reg:year:{year['id']}",
        )]
        for year in years
    ]
    buttons.append([
        InlineKeyboardButton(text="Back", callback_data="reg:back:department"),
        InlineKeyboardButton(text="Cancel", callback_data="reg:cancel"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def semesters_keyboard(semesters: list[dict]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=s["name"], callback_data=f"reg:sem:{s['id']}")]
        for s in semesters
    ]
    buttons.append([
        InlineKeyboardButton(text="Back", callback_data="reg:back:year"),
        InlineKeyboardButton(text="Cancel", callback_data="reg:cancel"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
