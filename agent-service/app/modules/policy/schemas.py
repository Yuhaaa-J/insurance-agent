from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class PolicyProductBrief(BaseModel):
    """保单里嵌套的产品信息"""

    id: int
    name: str
    category: str


class PolicyResponse(BaseModel):
    """保单（响应）"""

    id: UUID
    user_id: int
    product_id: int
    policy_number: str
    application_no: str | None = None
    status: str
    effective_at: datetime
    expires_at: datetime | None = None
    holder_name: str | None = None
    insured_name: str | None = None
    insured_id_no_masked: str | None = None
    insured_phone: str | None = None
    coverage_amount: str | None = None
    premium_amount: str | None = None
    payment_frequency: str | None = None
    beneficiary: dict[str, Any] | None = None
    policy_snapshot: dict[str, Any] | None = None
    coverage_snapshot: dict[str, Any] | None = None
    product: PolicyProductBrief | None = None


class PolicyListResponse(BaseModel):
    """保单列表（响应）"""

    items: list[PolicyResponse] = Field(default_factory=list)
