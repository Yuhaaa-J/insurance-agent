from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from app.modules.auth.exceptions import Unauthorized
from app.modules.auth.models import User
from app.modules.auth.repository import UserRepository
from app.modules.auth.security import ACCESS_TOKEN, decode_token

####这是什么？？？？

async def get_current_user(
    request: Request,
    session: AsyncSession = Depends(get_session),  ##session（通过 Depends 注入的数据库会话）
) -> User:  #返回user对象
    """从 Authorization: Bearer <token> 里解析当前用户"""
    header = request.headers.get("Authorization", "")
    ###检查格式是否正确
    if not header.lower().startswith("bearer "):
        raise Unauthorized

    ###解析TOKEN
    ##1.截取bearer 后面的token字符串，校验access_token
    ###decode_token自定义函数
    user_id = decode_token(header[7:].strip(), ACCESS_TOKEN)
    if user_id is None:
        raise Unauthorized

    ###拿着解析出来的user_id 去数据库里查询完整用户信息
    user = await UserRepository(session).get_by_id(user_id)
    ###判断用户是否存在，以及用户的状态（状态必须要是active，不然抛出异常）
    if user is None or user.status != "active":
        raise Unauthorized

    return user
