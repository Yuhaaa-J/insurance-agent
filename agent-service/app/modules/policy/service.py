from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.policy.exceptions import PolicyNotFoundError
from app.modules.policy.models import Policy
from app.modules.policy.repository import PolicyRepository
from app.modules.policy.schemas import (
    PolicyListResponse,
    PolicyProductBrief,
    PolicyResponse,
)
from app.modules.product.models import Product


def _money(value: Decimal | None) -> str | None:
    return f"{value:.2f}" if value is not None else None


class PolicyService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = PolicyRepository(session)

    async def list_policies(
        self,
        user_id: int,
        status: str | None = "active",
    ) -> PolicyListResponse:
        # status=all（或空）表示查全部
        normalized = None if status in (None, "", "all") else status
        policies = await self.repository.list_by_user(user_id, normalized)
        products = await self.repository.products_map(
            {policy.product_id for policy in policies}
        )
        return PolicyListResponse(
            items=[self._build(policy, products.get(policy.product_id)) for policy in policies]
        )

    async def get_policy(self, user_id: int, policy_id: UUID) -> PolicyResponse:
        policy = await self.repository.get_by_id(policy_id, user_id)
        if policy is None:
            raise PolicyNotFoundError

        products = await self.repository.products_map({policy.product_id})
        return self._build(policy, products.get(policy.product_id))

    @staticmethod
    def _build(policy: Policy, product: Product | None) -> PolicyResponse:
        return PolicyResponse(
            id=policy.id,
            user_id=policy.user_id,
            product_id=policy.product_id,
            policy_number=policy.policy_number,
            application_no=policy.application_no,
            status=policy.status,
            effective_at=policy.effective_at,
            expires_at=policy.expires_at,
            holder_name=policy.holder_name,
            insured_name=policy.insured_name,
            insured_id_no_masked=policy.insured_id_no_masked,
            insured_phone=policy.insured_phone,
            coverage_amount=_money(policy.coverage_amount),
            premium_amount=_money(policy.premium_amount),
            payment_frequency=policy.payment_frequency,
            beneficiary=policy.beneficiary,
            policy_snapshot=policy.policy_snapshot,
            coverage_snapshot=policy.coverage_snapshot,
            product=(
                PolicyProductBrief(
                    id=product.id,
                    name=product.name,
                    category=product.category,
                )
                if product
                else None
            ),
        )
