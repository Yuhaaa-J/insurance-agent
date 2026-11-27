from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.claim.exceptions import ClaimNotFoundError
from app.modules.claim.models import Claim
from app.modules.claim.repository import ClaimRepository


from app.modules.claim.schemas import (
    ClaimListResponse,
    ClaimPolicyBrief,
    ClaimResponse,
)


from app.modules.policy.models import Policy


def _money(value: Decimal | None) -> str | None:
    return f"{value:.2f}" if value is not None else None


class ClaimService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = ClaimRepository(session)

    async def list_claims(
        self,
        user_id: int,
        policy_id: UUID | None = None,
        status: str | None = None,
    ) -> ClaimListResponse:
        claims = await self.repository.list_by_user(user_id, policy_id, status)
        policies = await self.repository.policies_map(
            {claim.policy_id for claim in claims if claim.policy_id is not None}
        )
        return ClaimListResponse(
            items=[self._build(claim, policies.get(claim.policy_id)) for claim in claims]
        )

    async def get_claim(self, user_id: int, claim_id: UUID) -> ClaimResponse:
        claim = await self.repository.get_by_id(claim_id, user_id)
        if claim is None:
            raise ClaimNotFoundError

        policies = await self.repository.policies_map(
            {claim.policy_id} if claim.policy_id is not None else set()
        )
        return self._build(claim, policies.get(claim.policy_id))

    @staticmethod
    def _build(claim: Claim, policy: Policy | None) -> ClaimResponse:
        return ClaimResponse(
            id=claim.id,
            user_id=claim.user_id,
            policy_id=claim.policy_id,
            claim_number=claim.claim_number,
            claim_type=claim.claim_type,
            amount=_money(claim.amount),
            description=claim.description,
            status=claim.status,
            status_message=claim.status_message,
            policy=(
                ClaimPolicyBrief(id=policy.id, policy_number=policy.policy_number)
                if policy
                else None
            ),
            submitted_at=claim.submitted_at,
            updated_at=claim.updated_at,
        )
