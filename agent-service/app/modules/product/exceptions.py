from app.core.exceptions import ApplicationError


class ProductNotFoundError(ApplicationError):
    """产品不存在"""

    status_code = 404
    code = "PRODUCT_NOT_FOUND"
    message = "Product not found"
