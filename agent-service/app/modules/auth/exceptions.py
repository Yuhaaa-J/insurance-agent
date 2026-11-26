from app.core.exceptions import ApplicationError


#####登录异常类
class InvalidRegisterRequest(ApplicationError):
    """注册参数不合法"""

    status_code = 400
    code = "INVALID_REGISTER_REQUEST"
    message = "用户名为空、邮箱格式错误或密码少于 6 位"


class UserExists(ApplicationError):
    """用户名或邮箱已存在"""

    status_code = 409
    code = "USER_EXISTS"
    message = "用户名或邮箱已存在"


class InvalidCredentials(ApplicationError):
    """用户名/邮箱或密码错误"""

    status_code = 400
    code = "INVALID_CREDENTIALS"
    message = "用户名/邮箱或密码错误"


class InactiveUser(ApplicationError):
    """用户已被停用"""

    status_code = 400
    code = "INACTIVE_USER"
    message = "用户已被停用"


class Unauthorized(ApplicationError):
    """未登录或 access token 无效"""

    status_code = 401
    code = "UNAUTHORIZED"
    message = "Invalid or expired token"


class InvalidRefreshToken(ApplicationError):
    """refresh token 无效"""

    status_code = 401
    code = "INVALID_REFRESH_TOKEN"
    message = "Refresh token is invalid or expired"


class UserNotFound(ApplicationError):
    """refresh token 对应用户不存在"""

    status_code = 404
    code = "USER_NOT_FOUND"
    message = "User not found"
