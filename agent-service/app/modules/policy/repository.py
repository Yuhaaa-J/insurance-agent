from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.policy.models import Policy
from app.modules.product.models import Product


class PolicyRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_by_user(
        self,
        user_id: int,
        status: str | None = None,
    ) -> list[Policy]:
        conditions = [Policy.user_id == user_id]
        if status:
            conditions.append(Policy.status == status)

        result = await self.session.scalars(
            select(Policy)
            .where(*conditions)
            .order_by(Policy.effective_at.desc(), Policy.created_at.desc())
        )
        return list(result.all())

    async def get_by_id(self, policy_id: UUID, user_id: int) -> Policy | None:
        return await self.session.scalar(
            select(Policy).where(
                Policy.id == policy_id,
                Policy.user_id == user_id,
            )
        )

    async def products_map(self, product_ids: set[int]) -> dict[int, Product]:
        if not product_ids:
            return {}
        result = await self.session.scalars(
            select(Product).where(Product.id.in_(product_ids))
        )
        return {product.id: product for product in result.all()}
