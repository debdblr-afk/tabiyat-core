from __future__ import annotations

import secrets

from fastapi import Request

from app.config import get_settings
from app.errors import unauthorized


async def require_api_key(request: Request) -> None:
    supplied = request.headers.get("X-Api-Key", "")
    expected = get_settings().internal_api_key
    if not supplied or not secrets.compare_digest(supplied, expected):
        raise unauthorized()
