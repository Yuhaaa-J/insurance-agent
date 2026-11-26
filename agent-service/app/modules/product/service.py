
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.product.repository import ProductRepository
from app.modules.product.models import Product


class ProductService:

    ####构造方法
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = ProductRepository(session)

    ####查询全部
    async def list_products(
        self,
        category: str | None = None,
    ) -> list[Product]:
        return await self.repository.find_by_category(category)

    from decimal import Decimal

    from app.modules.product.models import Product

    ###根据条件查询
    async def list_candidates(
            self,
            categories: list[str],   ##类别可以传入一个集合
            premium_min: Decimal | None,
            limit_per_category: int,
    ) -> list[Product]:
        candidate_products: list[Product] = []

        for category in dict.fromkeys(categories):
            products = await self.repository.find_limited_by_category(
                category=category,
                premium_min=premium_min,
                limit=limit_per_category,
            )
            candidate_products.extend(products)

        return candidate_products

    ###按产品名称查询（条款查询工具用）
    async def find_by_name(self, name: str) -> Product | None:
        return await self.repository.find_by_name(name)

    ###按 id 查询产品
    async def find_by_id(self, product_id: int) -> Product | None:
        return await self.repository.find_by_id(product_id)