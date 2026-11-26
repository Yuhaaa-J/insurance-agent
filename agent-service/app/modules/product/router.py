
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from app.modules.product.exceptions import ProductNotFoundError
from app.modules.product.schemas import ProductResponse
from app.modules.product.service import ProductService

from decimal import Decimal
from typing import Annotated

router = APIRouter(prefix="/api/v1/products", tags=["products"])




###将获取service的代码抽取成函数
async def get_product_service(
    session: AsyncSession = Depends(get_session),
) -> ProductService:
    return ProductService(session)


###查询全部在售产品列表
@router.get("", response_model=list[ProductResponse])
async def list_products(
    category: str | None = None,
    service: ProductService = Depends(get_product_service),
) -> list[ProductResponse]:
    return await service.list_products(category)



###根据条件查询产品，推荐候选产品，用户提出保险产品类别
@router.get("/candidates", response_model=list[ProductResponse])
async def list_candidates(
    categories: list[str] = Query(min_length=1),
    premium_min: Decimal | None = None,
    limit_per_category: int = 5,
    service: ProductService = Depends(get_product_service),
) -> list[ProductResponse]:
    return await service.list_candidates(
        categories=categories,
        premium_min=premium_min,
        limit_per_category=limit_per_category,
    )


#####查询产品详情
@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    service: ProductService = Depends(get_product_service),
) -> ProductResponse:
    product = await service.find_by_id(product_id)
    if product is None:
        raise ProductNotFoundError
    return product


###这里现在是手动获取session，接口多的时候一个个手动很麻烦
