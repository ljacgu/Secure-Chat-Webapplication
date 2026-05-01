import asyncio
import time
from typing import Any

import httpx
from fastapi import HTTPException, status
from jose import jwt
from jose.exceptions import JWTError

from app.config import get_settings
from app.core.logging import log_security_event

settings = get_settings()

_jwks_cache: dict[str, Any] | None = None
_jwks_fetched_at: float = 0.0
_jwks_lock = asyncio.Lock()

# Refresh JWKS every 15 minutes so key rotations are picked up automatically
JWKS_CACHE_TTL = 900


async def get_jwks() -> dict[str, Any]:
    global _jwks_cache, _jwks_fetched_at

    now = time.monotonic()
    if _jwks_cache is not None and (now - _jwks_fetched_at) < JWKS_CACHE_TTL:
        return _jwks_cache

    async with _jwks_lock:
        # Re-check inside the lock (double-checked locking)
        now = time.monotonic()
        if _jwks_cache is not None and (now - _jwks_fetched_at) < JWKS_CACHE_TTL:
            return _jwks_cache

        if not settings.oidc_jwks_url:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='OIDC_JWKS_URL not configured',
            )

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(settings.oidc_jwks_url)
            response.raise_for_status()
            _jwks_cache = response.json()
            _jwks_fetched_at = time.monotonic()
            log_security_event('jwks_refreshed', severity='info')
            return _jwks_cache


async def verify_bearer_token(token: str) -> dict[str, Any]:
    # Development bypass — never enabled in production
    if settings.allow_dev_auth and token == settings.dev_bearer_token:
        return {
            'sub': 'dev-user-1',
            'email': 'dev@example.com',
            'preferred_username': 'dev-user',
            'scope': 'openid profile email',
        }

    try:
        headers = jwt.get_unverified_header(token)
        jwks = await get_jwks()
        key = next((k for k in jwks.get('keys', []) if k.get('kid') == headers.get('kid')), None)
        if not key:
            log_security_event('jwks_key_not_found', severity='warning', kid=headers.get('kid'))
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Signing key not found')

        payload = jwt.decode(
            token,
            key,
            algorithms=[settings.oidc_algorithms],
            audience=settings.oidc_audience or None,
            issuer=settings.oidc_issuer or None,
        )
        return payload
    except JWTError as exc:
        log_security_event('invalid_token', severity='warning', reason=str(exc))
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid token') from exc
