from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

####这是什么？？？

###采取双token机制，access_token和refresh_token


###访问令牌
ACCESS_TOKEN = "access"
###刷新令牌
###仅用于当 Access Token 过期时，前端悄悄发给后端，用来换取一个新的 Access Token，从而让用户不用频繁重新登录。
REFRESH_TOKEN = "refresh"

_hasher = PasswordHash.recommended()




###密码安全处理，密码绝不明文存数据库


###1.将前端的明文密码转为一串乱码（哈希）存入数据库
def hash_password(password: str) -> str:
    """argon2id 哈希，数据库里只存哈希"""
    return _hasher.hash(password)

###2.用户登录时，将用户输入的密码与数据库中的乱码进行比对
def verify_password(password: str, password_hash: str) -> bool:
    """校验密码；哈希格式不对时返回 False，而不是抛异常"""
    try:
        return _hasher.verify(password, password_hash)
    except Exception:  # noqa: BLE001
        return False


def _create_token(user_id: int, token_type: str, expires_delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),            #用户id
        "type": token_type,             #token类型（令牌，刷新）
        "iat": now,                     #签发时间
        "exp": now + expires_delta,     #过期时间
    }
    ##利用 jwt.encode 把用户ID、类型、时间等信息，用服务器私有的密钥（jwt_secret）进行加密签名。
    return jwt.encode(
        payload,
        settings.auth.jwt_secret,
        algorithm=settings.auth.jwt_algorithm,
    )

###用户登录调用这个方法发给前端
def create_access_token(user_id: int) -> str:
    return _create_token(
        user_id,
        ACCESS_TOKEN,
        timedelta(minutes=settings.auth.access_token_expire_minutes),
    )

###用户登录调用这个方法发给前端
def create_refresh_token(user_id: int) -> str:
    return _create_token(
        user_id,
        REFRESH_TOKEN,
        timedelta(days=settings.auth.refresh_token_expire_days),
    )

###解码token
def decode_token(token: str, expected_type: str) -> int | None:
    """校验签名、过期时间和 token 类型，返回 user_id"""
    try:
        payload = jwt.decode(
            token,
            settings.auth.jwt_secret,
            algorithms=[settings.auth.jwt_algorithm],
        )
    except jwt.PyJWTError:
        return None

    if payload.get("type") != expected_type:
        return None

    try:
        return int(payload["sub"])
    except (KeyError, TypeError, ValueError):
        return None
