from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.insurance_plan.models import InsurancePlan, InsurancePlanItem
from app.modules.insurance_plan.schemas import InsurancePlanCreate
from app.modules.product.models import Product


class InsurancePlanRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    #### 单个方案（校验归属） ####
    async def get_by_id(self, plan_id: UUID, user_id: int) -> InsurancePlan | None:
        return await self.session.scalar(
            select(InsurancePlan).where(
                InsurancePlan.id == plan_id,
                InsurancePlan.user_id == user_id,
            )
        )

    #### 当前方案：最近修改且尚未全部投保 ####
    async def get_current(self, user_id: int) -> InsurancePlan | None:
        return await self.session.scalar(
            select(InsurancePlan)
            .where(
                InsurancePlan.user_id == user_id,
                InsurancePlan.status != "insured",
            )
            .order_by(InsurancePlan.updated_at.desc())
            .limit(1)
        )

    #### 方案列表 ####
    async def list_by_user(self, user_id: int) -> list[InsurancePlan]:
        result = await self.session.scalars(
            select(InsurancePlan)
            .where(InsurancePlan.user_id == user_id)
            .order_by(InsurancePlan.updated_at.desc())
        )
        return list(result.all())

    #### 批量查方案项 ####
    async def list_items(self, plan_ids: list[UUID]) -> list[InsurancePlanItem]:
        if not plan_ids:
            return []
        result = await self.session.scalars(
            select(InsurancePlanItem)
            .where(InsurancePlanItem.plan_id.in_(plan_ids))
            .order_by(InsurancePlanItem.priority.asc(), InsurancePlanItem.created_at.asc())
        )
        return list(result.all())

    async def get_item(self, plan_id: UUID, item_id: UUID) -> InsurancePlanItem | None:
        return await self.session.scalar(
            select(InsurancePlanItem).where(
                InsurancePlanItem.id == item_id,
                InsurancePlanItem.plan_id == plan_id,
            )
        )

    #### 批量查产品（给方案项拼 product 信息） ####
    async def products_map(self, product_ids: set[int]) -> dict[int, Product]:
        if not product_ids:
            return {}
        result = await self.session.scalars(
            select(Product).where(Product.id.in_(product_ids))
        )
        return {product.id: product for product in result.all()}

    #### 新建方案（供 agent 工具调用） ####
    async def create(
        self,
        user_id: int,
        data: InsurancePlanCreate,
    ) -> InsurancePlan:
        plan = InsurancePlan(
            user_id=user_id,
            plan_name=data.plan_name,
            summary=data.summary,
            budget_note=data.budget_note,
            insured_profile=data.insured_profile,
            annual_premium_budget=self._total_budget(data),
        )
        self.session.add(plan)
        await self.session.flush()

        await self.replace_items(plan, data)
        return plan

    #### 覆盖方案项（PUT current 用） ####
    async def replace_items(
        self,
        plan: InsurancePlan,
        data: InsurancePlanCreate,
    ) -> None:
        await self.session.execute(
            delete(InsurancePlanItem).where(InsurancePlanItem.plan_id == plan.id)
        )
        self.session.add_all(
            [
                InsurancePlanItem(
                    plan_id=plan.id,
                    product_id=item.product_id,
                    category=item.category,
                    priority=item.priority,
                    recommendation_reason=item.recommendation_reason,
                    annual_premium_budget=item.annual_premium_budget,
                )
                for item in data.items
            ]
        )
        await self.session.flush()

    @staticmethod
    def _total_budget(data: InsurancePlanCreate):
        budgets = [
            item.annual_premium_budget
            for item in data.items
            if item.annual_premium_budget is not None
        ]
        return sum(budgets) if budgets else None
