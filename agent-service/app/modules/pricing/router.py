from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from app.modules.pricing.schemas import (
    PremiumCalculateRequest,
    PremiumQuoteResponse,
    PricingSchemaResponse,
)
from app.modules.pricing.service import PricingService

router = APIRouter(prefix="/api/v1", tags=["保费试算"])


async def get_pricing_service(
    session: AsyncSession = Depends(get_session),
) -> PricingService:
    return PricingService(session)


### 查询产品保费试算模板（前端动态表单）
@router.get("/products/{product_id}/pricing-schema", response_model=PricingSchemaResponse)
async def get_pricing_schema(
    product_id: int,
    service: PricingService = Depends(get_pricing_service),
) -> PricingSchemaResponse:
    return await service.get_schema(product_id)


### mock 保费试算
@router.post("/premium/calculate", response_model=PremiumQuoteResponse)
async def calculate_premium(
    data: PremiumCalculateRequest,
    service: PricingService = Depends(get_pricing_service),
) -> PremiumQuoteResponse:
    return await service.calculate(data)
