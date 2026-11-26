from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.claim.schemas import ClaimListResponse, ClaimResponse
from app.modules.claim.service import ClaimService

router = APIRouter(prefix="/api/v1/claims", tags=["理赔"])

CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_claim_service(
    session: AsyncSession = Depends(get_session),
) -> ClaimService:
    return ClaimService(session)


### 查询理赔记录列表，可按保单或状态筛选
@router.get("", response_model=ClaimListResponse)
async def list_claims(
    current_user: CurrentUser,
    policy_id: UUID | None = Query(default=None, description="按保单 ID 过滤"),
    status: str | None = Query(default=None, description="按理赔状态过滤"),
    service: ClaimService = Depends(get_claim_service),
) -> ClaimListResponse:
    return await service.list_claims(current_user.id, policy_id, status)


### 查询理赔详情
@router.get("/{claim_id}", response_model=ClaimResponse)
async def get_claim(
    claim_id: UUID,
    current_user: CurrentUser,
    service: ClaimService = Depends(get_claim_service),
) -> ClaimResponse:
    return await service.get_claim(current_user.id, claim_id)
