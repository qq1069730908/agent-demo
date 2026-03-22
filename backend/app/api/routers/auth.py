import hashlib

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DbSession
from app.core.security import create_access_token
from app.db.models import User
from app.schemas.auth import TokenResponse, UserInfo, WechatLoginRequest


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/wechat/login", response_model=TokenResponse)
def wechat_login(payload: WechatLoginRequest, db: DbSession) -> TokenResponse:
    openid = f"wx_{hashlib.sha1(payload.code.encode('utf-8')).hexdigest()[:20]}"
    user = db.execute(select(User).where(User.openid == openid)).scalar_one_or_none()
    if not user:
        user = User(openid=openid, nickname=payload.nickname or "美妆商家", avatar_url=payload.avatar_url)
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        if payload.nickname:
            user.nickname = payload.nickname
        if payload.avatar_url:
            user.avatar_url = payload.avatar_url
        db.commit()
        db.refresh(user)

    token = create_access_token(user.id)
    return TokenResponse(access_token=token, user=UserInfo.model_validate(user))
