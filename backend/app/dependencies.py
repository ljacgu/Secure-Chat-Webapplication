from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import log_security_event
from app.core.security import verify_bearer_token
from app.db import get_db
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=True)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    token = credentials.credentials
    payload = await verify_bearer_token(token)

    oidc_sub = payload.get('sub')
    if not oidc_sub:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Token subject missing')

    email = payload.get('email')

    result = await db.execute(select(User).where(User.oidc_sub == oidc_sub))
    user = result.scalar_one_or_none()

    if not user:
        user = User(oidc_sub=oidc_sub, email=email)
        db.add(user)
        await db.flush()        # assigns user.id without committing the transaction
        await db.refresh(user)
        log_security_event('user_provisioned', user_id=user.id, oidc_sub=oidc_sub)

    request.state.current_user = user
    return user


def get_client_ip(
    request: Request,
    x_forwarded_for: str | None = Header(default=None),
) -> str:
    if x_forwarded_for:
        # Trust only the first address (the client); others may be injected
        return x_forwarded_for.split(',')[0].strip()
    if request.client:
        return request.client.host
    return 'unknown'
