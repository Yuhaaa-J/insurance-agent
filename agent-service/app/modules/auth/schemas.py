from pydantic import BaseModel, Field


####对应请求体字段
class RegisterRequest(BaseModel):
    """注册请求"""

    username: str = Field(min_length=1, max_length=50)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    """登录请求：username 支持用户名或邮箱"""

    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class UserResponse(BaseModel):
    """返回给前端的用户信息"""

    id: int
    username: str
    email: str
    display_name: str | None = None


class TokenResponse(BaseModel):
    """登录/注册/刷新的统一响应"""

    access_token: str
    token_type: str = "Bearer"
    user: UserResponse
