from uuid import UUID

##引入select 查询构造器
from sqlalchemy import select
#异步会话
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.claim.models import Claim
from app.modules.policy.models import Policy


###理赔数据库增删改查
class ClaimRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    ##获取理赔记录
    async def list_by_user(
        self,
        user_id: int,
        policy_id: UUID | None = None,
        status: str | None = None,
    ) -> list[Claim]:
        ##动态拼接条件
        conditions = [Claim.user_id == user_id]
        if policy_id is not None:
            conditions.append(Claim.policy_id == policy_id)
        if status:
            conditions.append(Claim.status == status)

        result = await self.session.scalars(
            select(Claim)  ##查询Claim表
            .where(*conditions)  ##把上面那个列表里的条件用 * 拆包，逐个塞进 WHERE 里
            .order_by(Claim.submitted_at.desc())  ##按照提交时间降序排列，最新的提交会显示在最上面
        )
        return list(result.all())   ##把获取到的数据转成一个 Python 列表返回


    ###scalar()：因为查的是单条记录，如果没有就返回 None。
    async def get_by_id(self, claim_id: UUID, user_id: int) -> Claim | None:
        return await self.session.scalar(
            select(Claim).where(
                Claim.id == claim_id,
                Claim.user_id == user_id,
            )
        )

    ###按案件号查询（用户在对话里通常只会提供 CLM-xxx 这样的案件号）
    async def get_by_claim_number(self, claim_number: str, user_id: int) -> Claim | None:
        return await self.session.scalar(
            select(Claim).where(
                Claim.claim_number == claim_number,
                Claim.user_id == user_id,
            )
        )

    ##批量查表单
    async def policies_map(self, policy_ids: set[UUID]) -> dict[UUID, Policy]:
        if not policy_ids:
            return {}
        result = await self.session.scalars(
            select(Policy).where(Policy.id.in_(policy_ids))
        )
        return {policy.id: policy for policy in result.all()}
