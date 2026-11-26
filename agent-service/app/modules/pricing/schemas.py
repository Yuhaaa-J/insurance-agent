from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PricingSchemaResponse(BaseModel):
    """产品保费试算模板（前端据此渲染动态表单）"""

    model_config = ConfigDict(populate_by_name=True)

    product_id: int
    scenario: str
    schema_version: str
    # JSON 里叫 schema；字段名避开 BaseModel.schema
    form_schema: dict[str, Any] = Field(alias="schema", serialization_alias="schema")


class PremiumCalculateRequest(BaseModel):
    """保费试算请求"""

    product_id: int
    scenario: str | None = None
    answers: dict[str, Any] = Field(default_factory=dict)


class PremiumBreakdownItem(BaseModel):
    """保费明细项"""

    item: str
    name: str
    premium: str
    source: dict[str, Any] = Field(default_factory=dict)


class PremiumQuoteResponse(BaseModel):
    """保费试算结果（quote_id 可用于下单）"""

    quote_id: str
    product_id: int
    plan_code: str
    pricing_mode: str
    annual_premium: str
    payment_frequency: str
    breakdown: list[PremiumBreakdownItem] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    expires_at: datetime
