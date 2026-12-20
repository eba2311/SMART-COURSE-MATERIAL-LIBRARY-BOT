from typing import Any

import httpx

from bot.config import bot_settings


class ApiClient:
    def __init__(self, telegram_id: int | None = None):
        self.base_url = bot_settings.api_base_url.rstrip("/")
        self.telegram_id = telegram_id
        self._client = httpx.AsyncClient(timeout=10.0)

    async def close(self) -> None:
        await self._client.aclose()

    def _headers(self) -> dict[str, str]:
        if self.telegram_id is None:
            return {}
        return {"X-Telegram-Id": str(self.telegram_id)}

    async def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        response = await self._client.get(
            f"{self.base_url}{path}", params=params, headers=self._headers()
        )
        response.raise_for_status()
        return response.json()

    async def post(self, path: str, json: dict[str, Any] | None = None, data: dict[str, Any] | None = None) -> Any:
        response = await self._client.post(
            f"{self.base_url}{path}", json=json, data=data, headers=self._headers()
        )
        response.raise_for_status()
        return response.json()

    async def patch(self, path: str, json: dict[str, Any] | None = None) -> Any:
        response = await self._client.patch(
            f"{self.base_url}{path}", json=json, headers=self._headers()
        )
        response.raise_for_status()
        return response.json()

    async def delete(self, path: str) -> Any:
        response = await self._client.delete(
            f"{self.base_url}{path}",
            headers=self._headers(),
        )
        response.raise_for_status()
        return response.json()

    async def upload(
        self,
        path: str,
        *,
        fields: dict[str, Any],
        filename: str,
        content: bytes,
        content_type: str,
    ) -> Any:
        response = await self._client.post(
            f"{self.base_url}{path}",
            data=fields,
            files={"file": (filename, content, content_type)},
            headers=self._headers(),
            timeout=60.0,
        )
        response.raise_for_status()
        return response.json()
