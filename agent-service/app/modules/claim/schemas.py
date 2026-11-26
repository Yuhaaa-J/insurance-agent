from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ClaimPolicyBrief(BaseModel):
    """理赔记录里关联的保单摘要"""

    id: UUID
    policy_number: str


class ClaimResponse(BaseModel):
    """理赔记录（响应）"""

    id: UUID
    user_id: int
    policy_id: UUID | None = None
    claim_number: str | None = None
    claim_type: str
    amount: str | None = None
    description: str | None = None
    status: str
    status_message: str | None = None
    policy: ClaimPolicyBrief | None = None
    submitted_at: datetime
    updated_at: datetime


class ClaimListResponse(BaseModel):
    """理赔记录列表（响应）"""

    items: list[ClaimResponse] = Field(default_factory=list)


class ClaimGuideStep(BaseModel):
    title: str
    description: str


class ClaimGuideMaterial(BaseModel):
    name: str
    required: bool
    remark: str


class ClaimGuideResponse(BaseModel):
    """理赔指引（按保单生成）"""

    policy_id: UUID
    product_id: int
    product_name: str
    download_uri: str
    steps: list[ClaimGuideStep] = Field(default_factory=list)
    materials: list[ClaimGuideMaterial] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
