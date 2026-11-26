from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.insurance_plan.schemas import (
    InsurancePlanCreate,
    InsurancePlanListResponse,
    InsurancePlanResponse,
)
from app.modules.insurance_plan.service import InsurancePlanService

router = APIRouter(prefix="/api/v1/insurance-plans", tags=["保险方案"])

### 登录用户（JWT：Authorization: Bearer <access_token>）
CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_plan_service(
    session: AsyncSession = Depends(get_session),
) -> InsurancePlanService:
    return InsurancePlanService(session)


### 查询方案列表（注意：/current 必须声明在 /{plan_id} 之前）
@router.get("", response_model=InsurancePlanListResponse)
async def list_plans(
    current_user: CurrentUser,
    service: InsurancePlanService = Depends(get_plan_service),
) -> InsurancePlanListResponse:
    return InsurancePlanListResponse(items=await service.list_plans(current_user.id))


### 查询当前方案
@router.get("/current", response_model=InsurancePlanResponse)
async def get_current_plan(
    current_user: CurrentUser,
    service: InsurancePlanService = Depends(get_plan_service),
) -> InsurancePlanResponse:
    return await service.get_current(current_user.id)


### 保存当前方案（创建或更新）
@router.put("/current", response_model=InsurancePlanResponse)
async def save_current_plan(
    data: InsurancePlanCreate,
    current_user: CurrentUser,
    service: InsurancePlanService = Depends(get_plan_service),
) -> InsurancePlanResponse:
    return await service.save_current(current_user.id, data)


### 按 id 查询方案
@router.get("/{plan_id}", response_model=InsurancePlanResponse)
async def get_plan(
    plan_id: UUID,
    current_user: CurrentUser,
    service: InsurancePlanService = Depends(get_plan_service),
) -> InsurancePlanResponse:
    return await service.get_plan(current_user.id, plan_id)


### 标记方案项已投保（同时生成教学保单）
@router.patch("/{plan_id}/items/{item_id}/insured", response_model=InsurancePlanResponse)
async def mark_item_insured(
    plan_id: UUID,
    item_id: UUID,
    current_user: CurrentUser,
    service: InsurancePlanService = Depends(get_plan_service),
) -> InsurancePlanResponse:
    return await service.mark_item_insured(current_user.id, plan_id, item_id)
