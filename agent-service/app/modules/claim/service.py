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

##内部工具函数
##把数据库里的 Decimal 类型（比如 100.5）格式化成保留两位小数的字符串 "100.50"。
def _money(value: Decimal | None) -> str | None:
    return f"{value:.2f}" if value is not None else None

###service类
class ClaimService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = ClaimRepository(session)

   ###查询列表
    async def list_claims(
        self,
        user_id: int,
        policy_id: UUID | None = None,
        status: str | None = None,
    ) -> ClaimListResponse:
        ##查库获取理赔列表
        claims = await self.repository.list_by_user(user_id, policy_id, status)
        # 2. 查库：批量获取关联的保单信息（避免 N+1 问题）
        policies = await self.repository.policies_map(
            {claim.policy_id for claim in claims if claim.policy_id is not None}
        )
        # 3. 组装并返回
        return ClaimListResponse(
            items=[self._build(claim, policies.get(claim.policy_id)) for claim in claims]
        )

    ###查询详情
    async def get_claim(self, user_id: int, claim_id: UUID) -> ClaimResponse:
        #查库，查单条理赔
        claim = await self.repository.get_by_id(claim_id, user_id)
        #业务校验，如果没有抛出异常
        if claim is None:
            raise ClaimNotFoundError
        #查库，获取对应的表单信息
        policies = await self.repository.policies_map(
            {claim.policy_id} if claim.policy_id is not None else set()
        )
        #组装返回，单条理赔+
        return self._build(claim, policies.get(claim.policy_id))

    ###按案件号查询详情（Agent 工具用：用户通常只给案件号，不给 UUID）
    async def get_claim_by_number(self, user_id: int, claim_number: str) -> ClaimResponse:
        claim = await self.repository.get_by_claim_number(claim_number, user_id)
        if claim is None:
            raise ClaimNotFoundError

        policies = await self.repository.policies_map(
            {claim.policy_id} if claim.policy_id is not None else set()
        )
        return self._build(claim, policies.get(claim.policy_id))

    ###静态方法
    ###将 ORM 对象（数据库模型）转换为 Pydantic 对象（API 响应模型）
    ###相当于java中的DTO转换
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
            ##嵌套组装表单简要信息
            policy=(
                ClaimPolicyBrief(id=policy.id, policy_number=policy.policy_number)
                if policy
                else None
            ),
            submitted_at=claim.submitted_at,
            updated_at=claim.updated_at,
        )
