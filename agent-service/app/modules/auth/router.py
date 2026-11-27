from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.infra.database import get_session
from app.modules.auth.exceptions import InvalidRefreshToken
from app.modules.auth.schemas import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
)
from app.modules.auth.security import REFRESH_TOKEN, decode_token
from app.modules.auth.service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["认证"])

REFRESH_COOKIE = "refresh_token"
COOKIE_PATH = "/api/v1/auth"


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=token,
        max_age=settings.auth.refresh_token_expire_days * 24 * 3600,
        httponly=True,
        samesite="lax",
        path=COOKIE_PATH,
    )


### 注册：成功后直接返回 access token，并下发 refresh cookie
@router.post("/register", response_model=TokenResponse)
async def register(
    payload: RegisterRequest,
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> TokenResponse:
    token, refresh_token = await AuthService(session).register(payload)
    _set_refresh_cookie(response, refresh_token)
    return token


### 登录：username 支持用户名或邮箱
@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest, ##以供token使用的
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> TokenResponse:
    token, refresh_token = await AuthService(session).login(payload)
    _set_refresh_cookie(response, refresh_token)
    return token


### 刷新 access token（使用 HttpOnly 的 refresh cookie）
@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> TokenResponse:
    refresh_token = request.cookies.get(REFRESH_COOKIE)
    if not refresh_token:
        raise InvalidRefreshToken

    user_id = decode_token(refresh_token, REFRESH_TOKEN)
    if user_id is None:
        raise InvalidRefreshToken

    token, new_refresh_token = await AuthService(session).refresh(user_id)
    _set_refresh_cookie(response, new_refresh_token)
    return token


### 退出登录：清掉 refresh cookie（access token 由前端丢弃）
@router.post("/logout")
async def logout(response: Response) -> dict[str, bool]:
    response.delete_cookie(REFRESH_COOKIE, path=COOKIE_PATH)
    return {"ok": True}
