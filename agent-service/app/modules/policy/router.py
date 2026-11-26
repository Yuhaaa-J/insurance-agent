from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.policy.schemas import PolicyListResponse, PolicyResponse
from app.modules.policy.service import PolicyService

router = APIRouter(prefix="/api/v1/policies", tags=["保单"])

CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_policy_service(
    session: AsyncSession = Depends(get_session),
) -> PolicyService:
    return PolicyService(session)


### 查询保单列表；status 默认 active，传 all 查全部
@router.get("", response_model=PolicyListResponse)
async def list_policies(
    current_user: CurrentUser,
    status: str = Query(default="active", description="保单状态，传 all 查询全部"),
    service: PolicyService = Depends(get_policy_service),
) -> PolicyListResponse:
    return await service.list_policies(current_user.id, status)


### 查询保单详情
@router.get("/{policy_id}", response_model=PolicyResponse)
async def get_policy(
    policy_id: UUID,
    current_user: CurrentUser,
    service: PolicyService = Depends(get_policy_service),
) -> PolicyResponse:
    return await service.get_policy(current_user.id, policy_id)
