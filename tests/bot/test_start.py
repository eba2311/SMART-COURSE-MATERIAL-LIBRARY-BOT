"""
Bot /start handler unit test.

Uses FakeMessage from conftest to avoid aiogram's full dispatcher machinery.
"""
import pytest

from bot.handlers.start import full_name, start
from bot.states.registration import Registration
from tests.bot.conftest import FakeMessage, texts


@pytest.mark.asyncio
async def test_start_clears_state_and_asks_for_name(state):
    await state.set_state(Registration.waiting_university)
    msg = FakeMessage("/start")
    await start(msg, state)
    assert texts(msg) == [
        (
            "Welcome to SCML - Smart Course Material Library.\n"
            "This registration setup will guide you through university, faculty, department, year, and semester."
        ),
        "What is your full name?",
    ]
    assert await state.get_state() == Registration.waiting_full_name


@pytest.mark.asyncio
async def test_start_name_too_short_is_rejected(state, api):
    await state.set_state(Registration.waiting_full_name)
    msg = FakeMessage("x")
    await full_name(msg, state)
    assert texts(msg) == ["Please send a valid full name."]
    assert api.get_calls == []


@pytest.mark.asyncio
async def test_start_name_accepted_moves_to_university(state, api):
    await state.set_state(Registration.waiting_full_name)
    api.set_get("/api/v1/universities", [
        {"id": "u1", "name": "Arba Minch University"},
        {"id": "u2", "name": "Addis Ababa University"},
    ])
    msg = FakeMessage("  Ada Lovelace  ", user_id=42)
    await full_name(msg, state)
    assert texts(msg) == ["Choose your university:"]
    assert (await state.get_data())["full_name"] == "Ada Lovelace"
    assert await state.get_state() == Registration.waiting_university
    buttons = msg.answers[0][1].inline_keyboard
    labels = [b[0].text for b in buttons]
    assert "Arba Minch University" in labels
    cbs = [b[0].callback_data for b in buttons]
    assert "reg:uni:u1" in cbs
