from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.db.models import User


DbSession = Annotated[Session, Depends(get_db)]
settings = get_settings()


def _get_or_create_local_workspace_user(db: DbSession) -> User:
    user = db.execute(select(User).where(User.openid == settings.local_workspace_openid)).scalar_one_or_none()
    if user:
        return user

    user = User(
        openid=settings.local_workspace_openid,
        nickname=settings.local_workspace_nickname,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_current_user(
    db: DbSession,
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    if authorization:
        if not authorization.startswith('Bearer '):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Missing bearer token')
        token = authorization.removeprefix('Bearer ').strip()
        user_id = decode_access_token(token)
        user = db.get(User, user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='User not found')
        return user

    if settings.local_workspace_auth_enabled and settings.app_env != 'production':
        return _get_or_create_local_workspace_user(db)

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Missing bearer token')