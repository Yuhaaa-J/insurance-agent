from app.core.exceptions import ApplicationError


class PricingSchemaNotFoundError(ApplicationError):
    """产品没有生效中的试算模板"""

    status_code = 404
    code = "PRICING_SCHEMA_NOT_FOUND"
    message = "Pricing schema not found"


class PricingBindingNotFoundError(ApplicationError):
    """产品没有生效中的试算绑定"""

    status_code = 404
    code = "PRICING_BINDING_NOT_FOUND"
    message = "Pricing binding not found"


class InvalidPricingParamsError(ApplicationError):
    """试算参数不合法"""

    status_code = 400
    code = "INVALID_PRICING_PARAMS"
    message = "Invalid pricing params"


class MissingPricingParamsError(ApplicationError):
    """缺少模板要求的试算参数"""

    status_code = 400
    code = "MISSING_PRICING_PARAMS"
    message = "Missing required pricing params"
