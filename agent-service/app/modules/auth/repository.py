from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User

####数据库增删改查方法
class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_login(self, login: str) -> User | None:
        """用户名或邮箱登录"""
        return await self.session.scalar(
            select(User).where(
                or_(User.username == login, User.email == login)
            )
        )

    async def username_exists(self, username: str) -> bool:
        return await self.session.scalar(
            select(User.id).where(User.username == username)
        ) is not None

    async def email_exists(self, email: str) -> bool:
        return await self.session.scalar(
            select(User.id).where(User.email == email)
        ) is not None

    def add(self, user: User) -> None:
        self.session.add(user)
