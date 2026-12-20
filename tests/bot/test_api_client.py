"""Unit tests for the bot's API client using unittest.mock."""
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from bot.services.api import ApiClient


@pytest.mark.asyncio
async def test_get_adds_telegram_header():
    """X-Telegram-Id header is sent with the Telegram user's ID."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = [{"id": "u1", "name": "Test Uni"}]
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        client = ApiClient(telegram_id=12345)
        result = await client.get("/api/v1/universities")
        await client.close()

    mock_get.assert_called_once()
    call_kwargs = mock_get.call_args
    headers = call_kwargs.kwargs.get("headers", {})
    assert headers.get("X-Telegram-Id") == "12345"
    assert isinstance(result, list)


@pytest.mark.asyncio
async def test_get_no_telegram_id_no_header():
    """When telegram_id is None, no X-Telegram-Id header is sent."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = []
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        client = ApiClient(telegram_id=None)
        await client.get("/api/v1/universities")
        await client.close()

    headers = mock_get.call_args.kwargs.get("headers", {})
    assert "X-Telegram-Id" not in headers


@pytest.mark.asyncio
async def test_post_raises_on_4xx():
    """HTTP 4xx responses propagate as HTTPStatusError."""
    mock_response = MagicMock()
    mock_response.status_code = 422
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "422", request=MagicMock(), response=mock_response
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        client = ApiClient(telegram_id=1)
        with pytest.raises(httpx.HTTPStatusError):
            await client.post("/api/v1/students/register", json={})
        await client.close()


@pytest.mark.asyncio
async def test_patch_sends_json_body():
    """PATCH method sends the correct JSON body."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"notify_uploads": False}
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient.patch", new_callable=AsyncMock) as mock_patch:
        mock_patch.return_value = mock_response
        client = ApiClient(telegram_id=42)
        result = await client.patch("/api/v1/students/me", json={"notify_uploads": False})
        await client.close()

    mock_patch.assert_called_once()
    call_kwargs = mock_patch.call_args
    assert call_kwargs.kwargs.get("json") == {"notify_uploads": False}
    assert result == {"notify_uploads": False}


@pytest.mark.asyncio
async def test_close_is_idempotent():
    """close() can be called multiple times without error."""
    client = ApiClient(telegram_id=1)
    await client.close()
    await client.close()  # second call should not raise
