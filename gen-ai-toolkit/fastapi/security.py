#
# uv pip install "python-jose[cryptography]"
#
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from jose import jwt


def create_access_token(
        data: dict,
        expires_delta: timedelta | None = None,
):
    claims = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
        claims.update({"exp": expire})
    return jwt.encode(claims, "SUPER_SECRET_KEY___NOT", algorithm="HS256")
