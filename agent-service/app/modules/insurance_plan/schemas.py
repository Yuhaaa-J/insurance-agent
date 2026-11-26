from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


####保险方案项（写入）
class InsurancePlanItemCreate(BaseModel):
    """保险方案项"""

    product_id: int
    product_name: str | None = Field(default=None, description="产品名称，仅用于展示")
    category: str | None = Field(default=None, description="产品的险种类型")
    priority: int = Field(default=1, ge=1)
    recommendation_reason: str | None = None
    annual_premium_budget: Decimal | None = Field(default=None, ge=0, description="该产品的年缴预算")


####保险方案（写入）
class InsurancePlanCreate(BaseModel):
    """保险方案"""

    plan_name: str = Field(min_length=1, max_length=120)
    summary: str | None = None
    budget_note: str | None = None
    insured_profile: dict[str, Any] = Field(default_factory=dict)
    items: list[InsurancePlanItemCreate] = Field(min_length=1)


class ProductBrief(BaseModel):
    """方案项里嵌套的产品信息"""

    id: int
    name: str
    category: str


class InsurancePlanItemResponse(BaseModel):
    """保险方案项（响应）"""

    id: UUID
    plan_id: UUID
    product_id: int
    category: str | None = None
    priority: int
    recommendation_reason: str | None = None
    annual_premium_budget: str | None = None
    status: str
    product: ProductBrief | None = None


class InsurancePlanResponse(BaseModel):
    """保险方案（响应）"""

    id: UUID
    user_id: int
    plan_name: str
    summary: str | None = None
    budget_note: str | None = None
    insured_profile: dict[str, Any] = Field(default_factory=dict)
    status: str
    annual_premium_budget: str | None = None
    version: int = 1
    created_at: datetime | None = None
    updated_at: datetime | None = None
    items: list[InsurancePlanItemResponse] = Field(default_factory=list)


class InsurancePlanListResponse(BaseModel):
    """保险方案列表（响应）"""

    items: list[InsurancePlanResponse] = Field(default_factory=list)
