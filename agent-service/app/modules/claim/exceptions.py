from app.core.exceptions import ApplicationError


class ClaimNotFoundError(ApplicationError):
    """理赔记录不存在或不属于当前用户"""

    status_code = 404
    code = "CLAIM_NOT_FOUND"
    message = "Claim not found or not owned by current user"


class ApplicationFormNotFoundError(ApplicationError):
    """理赔申请表文件缺失"""

    status_code = 404
    code = "APPLICATION_FORM_NOT_FOUND"
    message = "Claim application form not found"
