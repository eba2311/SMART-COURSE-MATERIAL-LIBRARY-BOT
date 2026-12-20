import httpx
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.keyboards.upload import (
    attestation_keyboard,
    categories_keyboard,
    courses_keyboard,
)
from bot.services.api import ApiClient
from bot.states.upload import UploadFlow

router = Router()


@router.callback_query(F.data == "upload:start")
async def upload_start_callback(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.message:
        await start_upload(callback.message, state)
    await callback.answer()


@router.message(Command("upload"))
async def start_upload(message: Message, state: FSMContext) -> None:
    client = ApiClient(message.from_user.id)
    try:
        data = await client.get("/api/v1/students/me/dashboard")
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {401, 404}:
            await message.answer("Create your profile with /start first.")
        else:
            await message.answer("The library service is unavailable right now.")
        return
    except httpx.HTTPError:
        await message.answer("The library service is unavailable right now.")
        return
    finally:
        await client.close()
    courses = data["relevant_courses"]
    if not courses:
        await message.answer("No courses are available for your semester yet.")
        return
    await state.set_state(UploadFlow.waiting_course)
    await message.answer("Choose the course:", reply_markup=courses_keyboard(courses))


@router.callback_query(UploadFlow.waiting_course, F.data.startswith("up:course:"))
async def pick_course(callback: CallbackQuery, state: FSMContext) -> None:
    course_id = callback.data.split(":")[-1]
    await state.update_data(course_id=course_id)
    client = ApiClient(callback.from_user.id)
    try:
        course = await client.get(f"/api/v1/courses/{course_id}")
        categories = await client.get(f"/api/v1/universities/{course['university_id']}/categories")
    finally:
        await client.close()
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    await callback.message.answer("Choose a category:", reply_markup=categories_keyboard(categories))
    await state.set_state(UploadFlow.waiting_category)
    await callback.answer()


@router.callback_query(UploadFlow.waiting_category, F.data.startswith("up:category:"))
async def pick_category(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(category_id=callback.data.split(":")[-1])
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    await callback.message.answer("Send the material title:")
    await state.set_state(UploadFlow.waiting_title)
    await callback.answer()


@router.message(UploadFlow.waiting_title)
async def get_title(message: Message, state: FSMContext) -> None:
    title = (message.text or "").strip()
    if len(title) < 3:
        await message.answer("Use a title with at least 3 characters.")
        return
    await state.update_data(title=title)
    await message.answer(
        "Confirm that you own this material or may legally share it:",
        reply_markup=attestation_keyboard(),
    )
    await state.set_state(UploadFlow.waiting_attestation)


@router.callback_query(UploadFlow.waiting_attestation, F.data.startswith("up:attest:"))
async def get_attestation(callback: CallbackQuery, state: FSMContext) -> None:
    confirmed = callback.data.endswith(":yes")
    if not confirmed:
        await state.clear()
        if callback.message:
            await callback.message.answer("Upload cancelled.")
        await callback.answer()
        return
    await state.update_data(copyright_attestation=True)
    if not callback.message:
        await callback.answer("Message unavailable", show_alert=True)
        return
    await callback.message.answer("Send the file as a document:")
    await state.set_state(UploadFlow.waiting_file)
    await callback.answer()


@router.message(UploadFlow.waiting_file)
async def get_file(message: Message, state: FSMContext) -> None:
    if not message.document:
        await message.answer("Send the material as a document.")
        return
    data = await state.get_data()
    client = ApiClient(message.from_user.id)
    try:
        remote = await message.bot.download(message.document)
        content = remote.read()
        result = await client.upload(
            "/api/v1/uploads",
            fields={
                "course_id": data["course_id"],
                "category_id": data["category_id"],
                "title": data["title"],
                "description": "",
                "topic": "",
                "copyright_attestation": "true",
            },
            filename=message.document.file_name or "material.bin",
            content=content,
            content_type=message.document.mime_type or "application/octet-stream",
        )
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code < 500:
            await message.answer(exc.response.json().get("error", {}).get("message", "Upload was rejected."))
        else:
            await message.answer("The library service is unavailable right now.")
        return
    except httpx.HTTPError:
        await message.answer("The library service is unavailable right now.")
        return
    finally:
        await client.close()
    await state.clear()
    await message.answer(f"Upload received for review. Status: {result.get('status', 'pending')}")
