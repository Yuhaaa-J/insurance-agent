from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.pricing.models import (
    InsurerAdapter,
    PremiumQuote,
    PricingBinding,
    PricingSchema,
)


class PricingRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_schema(self, product_id: int) -> PricingSchema | None:
        return await self.session.scalar(
            select(PricingSchema)
            .where(
                PricingSchema.product_id == product_id,
                PricingSchema.status == "active",
            )
            .order_by(PricingSchema.activated_at.desc())
            .limit(1)
        )

    async def get_schema_by_id(self, schema_id: UUID) -> PricingSchema | None:
        return await self.session.get(PricingSchema, schema_id)

    async def get_binding(self, product_id: int) -> PricingBinding | None:
        return await self.session.scalar(
            select(PricingBinding)
            .where(
                PricingBinding.product_id == product_id,
                PricingBinding.status == "active",
            )
            .limit(1)
        )

    async def get_adapter(self, adapter_id: UUID) -> InsurerAdapter | None:
        return await self.session.get(InsurerAdapter, adapter_id)

    async def add_quote(self, quote: PremiumQuote) -> PremiumQuote:
        self.session.add(quote)
        await self.session.flush()
        return quote
