from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from bot.keyboards.registration import (
    departments_keyboard,
    faculties_keyboard,
    semesters_keyboard,
    universities_keyboard,
    years_keyboard,
)
from bot.services.api import ApiClient
from bot.states.registration import Registration

router = Router()


@router.callback_query(F.data == "reg:cancel")
async def cancel_registration(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if callback.message:
        await callback.message.answer("Registration cancelled. Send /start to begin again.")
    await callback.answer()


@router.callback_query(Registration.waiting_faculty, F.data == "reg:back:university")
async def back_to_university(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    client = ApiClient(callback.from_user.id)
    try:
        universities = await client.get("/api/v1/universities")
    finally:
        await client.close()
    await state.set_state(Registration.waiting_university)
    await callback.message.answer("Choose your university:", reply_markup=universities_keyboard(universities))
    await callback.answer()


@router.callback_query(Registration.waiting_department, F.data == "reg:back:faculty")
async def back_to_faculty(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    data = await state.get_data()
    university_id = data.get("university_id")
    if not university_id:
        await callback.message.answer("Send /start to restart registration.")
        await state.clear()
        await callback.answer()
        return
    client = ApiClient(callback.from_user.id)
    try:
        faculties = await client.get(f"/api/v1/universities/{university_id}/faculties")
    finally:
        await client.close()
    await state.set_state(Registration.waiting_faculty)
    await callback.message.answer("Choose a faculty or college:", reply_markup=faculties_keyboard(faculties))
    await callback.answer()


@router.callback_query(Registration.waiting_year, F.data == "reg:back:department")
async def back_to_department(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    data = await state.get_data()
    faculty_id = data.get("faculty_id")
    if not faculty_id:
        await callback.message.answer("Send /start to restart registration.")
        await state.clear()
        await callback.answer()
        return
    client = ApiClient(callback.from_user.id)
    try:
        departments = await client.get(f"/api/v1/faculties/{faculty_id}/departments")
    finally:
        await client.close()
    await state.set_state(Registration.waiting_department)
    await callback.message.answer("Choose your department:", reply_markup=departments_keyboard(departments))
    await callback.answer()


@router.callback_query(Registration.waiting_semester, F.data == "reg:back:year")
async def back_to_year(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    data = await state.get_data()
    department_id = data.get("department_id")
    if not department_id:
        await callback.message.answer("Send /start to restart registration.")
        await state.clear()
        await callback.answer()
        return
    client = ApiClient(callback.from_user.id)
    try:
        years = await client.get(f"/api/v1/departments/{department_id}/years")
    finally:
        await client.close()
    await state.set_state(Registration.waiting_year)
    await callback.message.answer("Choose your academic year:", reply_markup=years_keyboard(years))
    await callback.answer()


@router.callback_query(Registration.waiting_university, F.data.startswith("reg:uni:"))
async def pick_university(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    university_id = callback.data.split(":")[-1]
    await state.update_data(university_id=university_id)
    client = ApiClient(callback.from_user.id)
    try:
        faculties = await client.get(f"/api/v1/universities/{university_id}/faculties")
    finally:
        await client.close()
    await callback.message.answer("Choose a faculty or college:", reply_markup=faculties_keyboard(faculties))
    await state.set_state(Registration.waiting_faculty)
    await callback.answer()


@router.callback_query(Registration.waiting_faculty, F.data.startswith("reg:fac:"))
async def pick_faculty(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    faculty_id = callback.data.split(":")[-1]
    await state.update_data(faculty_id=faculty_id)
    client = ApiClient(callback.from_user.id)
    try:
        departments = await client.get(f"/api/v1/faculties/{faculty_id}/departments")
    finally:
        await client.close()
    await callback.message.answer("Choose your department:", reply_markup=departments_keyboard(departments))
    await state.set_state(Registration.waiting_department)
    await callback.answer()


@router.callback_query(Registration.waiting_department, F.data.startswith("reg:dep:"))
async def pick_department(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    department_id = callback.data.split(":")[-1]
    await state.update_data(department_id=department_id)
    client = ApiClient(callback.from_user.id)
    try:
        years = await client.get(f"/api/v1/departments/{department_id}/years")
    finally:
        await client.close()
    await callback.message.answer("Choose your academic year:", reply_markup=years_keyboard(years))
    await state.set_state(Registration.waiting_year)
    await callback.answer()


@router.callback_query(Registration.waiting_year, F.data.startswith("reg:year:"))
async def pick_year(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    year_id = callback.data.split(":")[-1]
    await state.update_data(year_id=year_id)
    client = ApiClient(callback.from_user.id)
    try:
        semesters = await client.get(f"/api/v1/years/{year_id}/semesters")
    finally:
        await client.close()
    await callback.message.answer("Choose your semester:", reply_markup=semesters_keyboard(semesters))
    await state.set_state(Registration.waiting_semester)
    await callback.answer()


@router.callback_query(Registration.waiting_semester, F.data.startswith("reg:sem:"))
async def finish_registration(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    parts = callback.data.split(":")
    if len(parts) < 3:
        await callback.message.answer("That semester is no longer available. Send /start to try again.")
        await state.clear()
        await callback.answer()
        return
    semester_id = parts[-1]
    data = await state.get_data()
    academic_year_id = data.get("year_id")
    if not academic_year_id:
        await callback.message.answer("That semester is no longer available. Send /start to try again.")
        await state.clear()
        await callback.answer()
        return
    client = ApiClient(callback.from_user.id)
    try:
        result = await client.post(
            "/api/v1/students/register",
            json={
                "telegram_id": callback.from_user.id,
                "full_name": data["full_name"],
                "university_id": data["university_id"],
                "department_id": data["department_id"],
                "academic_year_id": academic_year_id,
                "semester_id": semester_id,
            },
        )
    finally:
        await client.close()
    await callback.message.answer(f"Registered. Your points: {result.get('points', 0)}")
    await state.clear()
    await callback.answer()
