from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.claim.models import Claim
from app.modules.policy.models import Policy


###理赔数据库增删改查
class ClaimRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_by_user(
        self,
        user_id: int,
        policy_id: UUID | None = None,
        status: str | None = None,
    ) -> list[Claim]:
        conditions = [Claim.user_id == user_id]
        if policy_id is not None:
            conditions.append(Claim.policy_id == policy_id)
        if status:
            conditions.append(Claim.status == status)

        result = await self.session.scalars(
            select(Claim)
            .where(*conditions)
            .order_by(Claim.submitted_at.desc())
        )
        return list(result.all())

    async def get_by_id(self, claim_id: UUID, user_id: int) -> Claim | None:
        return await self.session.scalar(
            select(Claim).where(
                Claim.id == claim_id,
                Claim.user_id == user_id,
            )
        )

    async def policies_map(self, policy_ids: set[UUID]) -> dict[UUID, Policy]:
        if not policy_ids:
            return {}
        result = await self.session.scalars(
            select(Policy).where(Policy.id.in_(policy_ids))
        )
        return {policy.id: policy for policy in result.all()}
