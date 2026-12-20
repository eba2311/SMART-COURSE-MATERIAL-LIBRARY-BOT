"""
pytest fixtures and test doubles for SCML bot tests.

Provides:
  - FakeMessage / FakeCallback / FakeBot  — aiogram type stubs
  - FakeApiClient  — records API calls without touching the network
  - api / state / message  — per-test fixtures
  - texts()  — helper to extract answer texts from a FakeMessage
  - http_error()  — build a fake 4xx/5xx response descriptor
"""
import os
from io import BytesIO
from typing import Any

import pytest

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "0:test_token_for_tests")
os.environ.setdefault("API_BASE_URL", "http://localhost:8000")


# ─────────────────────────────────────────────────────────────────────────────
# Aiogram stubs
# ─────────────────────────────────────────────────────────────────────────────

class FakeUser:
    def __init__(self, user_id: int = 1):
        self.id = user_id


class FakeBot:
    """Minimal Bot stub that returns fake file content on download()."""

    def __init__(self, content: bytes = b""):
        self.content = content

    async def download(self, document) -> BytesIO:
        return BytesIO(self.content)


class FakeMessage:
    """Minimal Message stub that captures answer() calls."""

    def __init__(self, text: str = "", *, user_id: int = 1, document=None, bot: FakeBot | None = None):
        self.text = text
        self.from_user = FakeUser(user_id)
        self.document = document
        self.bot = bot or FakeBot()
        self.answers: list[tuple[str, Any]] = []

    async def answer(self, text: str, reply_markup=None, **kwargs) -> None:
        self.answers.append((text, reply_markup))


class FakeCallback:
    """Minimal CallbackQuery stub."""

    def __init__(self, data: str, message: FakeMessage | None = None, *, user_id: int = 1):
        self.data = data
        self.message = message or FakeMessage()
        self.from_user = FakeUser(user_id)
        self._answered = False

    async def answer(self, text: str = "", show_alert: bool = False) -> None:
        self._answered = True


# ─────────────────────────────────────────────────────────────────────────────
# Fake API client injected via monkeypatching
# ─────────────────────────────────────────────────────────────────────────────

class _FakeHttpError(Exception):
    def __init__(self, status_code: int, body: dict):
        from unittest.mock import Mock
        resp = Mock()
        resp.status_code = status_code
        resp.json.return_value = body
        self.response = resp
        super().__init__(str(body))


def http_error(status_code: int, method: str = "GET") -> "_ResponseSpec":
    return _ResponseSpec(error_code=status_code)


class _ResponseSpec:
    """Descriptor for a canned API response (success or error)."""
    def __init__(self, body: Any = None, error_code: int | None = None):
        self.body = body
        self.error_code = error_code


class FakeApiClient:
    """Records calls and returns pre-configured responses."""

    def __init__(self, telegram_id: int | None = None):
        self.telegram_id = telegram_id
        self.get_calls: list[tuple[str, Any]] = []
        self.post_calls: list[tuple[str, Any]] = []
        self.patch_calls: list[tuple[str, Any]] = []
        self.upload_calls: list[dict] = []
        self.close_calls: int = 0
        self._responses: dict[str, Any] = {}
        self.upload_response: Any = None

    def set_get(self, path: str, response: Any) -> None:
        self._responses[f"GET:{path}"] = response

    def set_post(self, path: str, response: Any) -> None:
        self._responses[f"POST:{path}"] = response

    def _resolve(self, key: str) -> Any:
        resp = self._responses.get(key)
        if isinstance(resp, _ResponseSpec):
            if resp.error_code is not None:
                from unittest.mock import Mock

                import httpx
                mock_resp = Mock()
                mock_resp.status_code = resp.error_code
                mock_resp.json.return_value = {"error": {"message": _http_phrase(resp.error_code)}}
                raise httpx.HTTPStatusError(
                    message=_http_phrase(resp.error_code),
                    request=Mock(),
                    response=mock_resp,
                )
            return resp.body
        return resp

    async def get(self, path: str, params: dict | None = None) -> Any:
        self.get_calls.append((path, params))
        return self._resolve(f"GET:{path}") or []

    async def post(self, path: str, json: dict | None = None, data: dict | None = None) -> Any:
        self.post_calls.append((path, json or data))
        return self._resolve(f"POST:{path}") or {}

    async def patch(self, path: str, json: dict | None = None) -> Any:
        self.patch_calls.append((path, json))
        return self._resolve(f"PATCH:{path}") or {}

    async def delete(self, path: str) -> Any:
        self.post_calls.append((path, None))
        return self._resolve(f"DELETE:{path}") or {}

    async def upload(self, path: str, *, fields: dict, filename: str, content: bytes, content_type: str) -> Any:
        self.upload_calls.append({"path": path, "fields": fields, "filename": filename, "content": content, "content_type": content_type})
        if isinstance(self.upload_response, _ResponseSpec) and self.upload_response.error_code:
            from unittest.mock import Mock

            import httpx
            mock_resp = Mock()
            mock_resp.status_code = self.upload_response.error_code
            mock_resp.json.return_value = {"error": {"message": _http_phrase(self.upload_response.error_code)}}
            raise httpx.HTTPStatusError(
                message=_http_phrase(self.upload_response.error_code),
                request=Mock(),
                response=mock_resp,
            )
        return {"status": "pending", "id": "upload-1"}

    async def close(self) -> None:
        self.close_calls += 1


def _http_phrase(code: int) -> str:
    return {400: "Bad Request", 401: "Unauthorized", 403: "Forbidden",
            404: "Not Found", 409: "Conflict", 422: "Unprocessable Entity",
            500: "Internal Server Error"}.get(code, "Error")


# ─────────────────────────────────────────────────────────────────────────────
# pytest fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def patch_api_client(monkeypatch):
    """Replace ApiClient with FakeApiClient in every bot handler module."""
    import bot.handlers.notifications as notif_mod
    import bot.handlers.profile as profile_mod
    import bot.handlers.registration as reg_mod
    import bot.handlers.requests as req_mod
    import bot.handlers.resources as res_mod
    import bot.handlers.search as search_mod
    import bot.handlers.start as start_mod
    import bot.handlers.upload as upload_mod

    _shared = FakeApiClient()

    def _make(telegram_id=None):
        _shared.telegram_id = telegram_id
        return _shared

    for mod in (start_mod, reg_mod, res_mod, search_mod, upload_mod, req_mod, profile_mod, notif_mod):
        monkeypatch.setattr(mod, "ApiClient", _make)

    yield _shared

    # Reset state between tests
    _shared.get_calls.clear()
    _shared.post_calls.clear()
    _shared.patch_calls.clear()
    _shared.upload_calls.clear()
    _shared.close_calls = 0
    _shared._responses.clear()
    _shared.upload_response = None


@pytest.fixture()
def api(patch_api_client):
    return patch_api_client


@pytest.fixture()
def state():
    from aiogram.fsm.context import FSMContext
    from aiogram.fsm.storage.base import StorageKey
    from aiogram.fsm.storage.memory import MemoryStorage

    storage = MemoryStorage()
    key = StorageKey(bot_id=1, chat_id=1, user_id=1)
    return FSMContext(storage=storage, key=key)


@pytest.fixture()
def message():
    return FakeMessage(user_id=1)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers exported for use in test modules
# ─────────────────────────────────────────────────────────────────────────────

def texts(msg: FakeMessage) -> list[str]:
    """Return all text strings sent via answer() on a FakeMessage."""
    return [text for text, _ in msg.answers]
