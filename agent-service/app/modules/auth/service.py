from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

####自定义业务异常
from app.modules.auth.exceptions import (
    InactiveUser,
    InvalidCredentials,
    InvalidRegisterRequest,
    UserExists,
    UserNotFound,
)

###数据模型
from app.modules.auth.models import User
###数据库增删改查
from app.modules.auth.repository import UserRepository


###数据校验与传输，与前端交互
from app.modules.auth.schemas import (
    LoginRequest,  #登录接口入参格式
    RegisterRequest,  #注册接口入参格式
    TokenResponse,   #登录/注册成功返回的token格式
    UserResponse,    #返回给前端的脱敏信息
)

###安全工具库
from app.modules.auth.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)


#####逻辑没看懂需要解释

class AuthService:
    #初始化，必须传入数据库会话session
    ###有了userRepository实例，就代表着可以后面数据库的增删改查，都可以不用写sql，而是直接调用userRepository中的方法
    def __init__(self, session: AsyncSession):
        self.session = session
        self.users = UserRepository(session)

    ###用户注册
    async def register(self, data: RegisterRequest) -> tuple[TokenResponse, str]:
        username = data.username.strip()
        email = data.email.strip()

        ###密码长度必须大于等于6位
        if (
            not username
            or "@" not in email
            or "." not in email.rsplit("@", 1)[-1]
            or len(data.password) < 6
        ):
            raise InvalidRegisterRequest

        ###查重，防止重复注册，去数据库中查
        if await self.users.username_exists(username) or await self.users.email_exists(email):
            raise UserExists

        ##落库与并发兜底（核心难点）
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(data.password),
            display_name=username,
            status="active",
        )
        self.users.add(user)

        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            # 并发注册时唯一索引兜底
            raise UserExists from None
        except Exception:
            await self.session.rollback()
            raise
        ###发证，注册成功，发放token
        return self._issue_tokens(user)

    ####用户登录
    async def login(self, data: LoginRequest) -> tuple[TokenResponse, str]:
        login = data.username.strip()
        user = await self.users.get_by_login(login)  ###去数据库，按用户名或者邮箱找人

        if user is None or not verify_password(data.password, user.password_hash):
            raise InvalidCredentials
        if user.status != "active":
            raise InactiveUser

        return self._issue_tokens(user)

    ###token刷新
    ###当access token 失效时，前端会拿着长效的refresh_token换取新证
    async def refresh(self, user_id: int) -> tuple[TokenResponse, str]:
        user = await self.users.get_by_id(user_id)
        if user is None:
            raise UserNotFound
        if user.status != "active":
            raise InactiveUser
        return self._issue_tokens(user)


    ###签发令牌
    ###@staticmethod 静态方法，不需要访问 self（数据库），纯粹是一个组装数据的工具
    @staticmethod
    def _issue_tokens(user: User) -> tuple[TokenResponse, str]:
        return (
            TokenResponse(
                access_token=create_access_token(user.id),
                token_type="Bearer",
                user=UserResponse(
                    id=user.id,
                    username=user.username,
                    email=user.email,
                    display_name=user.display_name,
                ),
            ),
            create_refresh_token(user.id),
        )
