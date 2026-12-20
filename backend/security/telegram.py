import hashlib
import hmac
import json
from urllib.parse import parse_qs

from fastapi import Header, HTTPException

from backend.config import settings


def verify_telegram_init_data(init_data: str, bot_token: str) -> dict:
    if not init_data:
        raise HTTPException(status_code=401, detail="Missing Telegram signature")
    values = parse_qs(init_data, keep_blank_values=True)
    received_hash = values.pop("hash", [None])[0]
    if not received_hash:
        raise HTTPException(status_code=401, detail="Missing signature")
    check_string = "\n".join(
        f"{key}={values[key][0]}" for key in sorted(values)
    )
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    calculated = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated, received_hash):
        raise HTTPException(status_code=401, detail="Invalid Telegram signature")
    try:
        user = json.loads(values["user"][0])
        return {"user": user, "auth_date": values.get("auth_date", [None])[0]}
    except (KeyError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=401, detail="Invalid Telegram user") from exc


def get_verified_telegram_user(init_data: str | None = Header(default=None, alias="X-Telegram-Init-Data")):
    token = settings.telegram_bot_token
    if not token:
        raise HTTPException(status_code=500, detail="Telegram bot token is not configured")
    if not init_data:
        raise HTTPException(status_code=401, detail="Missing Telegram identity")
    data = verify_telegram_init_data(init_data, token)
    return data.get("user", data)
