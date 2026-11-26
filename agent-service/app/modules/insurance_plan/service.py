from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.insurance_plan.exceptions import (
    InsurancePlanNotFoundError,
    PlanItemNotFoundError,
)
from app.modules.insurance_plan.models import InsurancePlan, InsurancePlanItem
from app.modules.insurance_plan.repository import InsurancePlanRepository
from app.modules.insurance_plan.schemas import (
    InsurancePlanCreate,
    InsurancePlanItemResponse,
    InsurancePlanResponse,
    ProductBrief,
)
from app.modules.policy.models import Policy
from app.modules.product.models import Product

POLICY_VALID_DAYS = 365


def _money(value: Decimal | None) -> str | None:
    """按接口文档约定，金额统一用两位小数的字符串返回"""
    return f"{value:.2f}" if value is not None else None


class InsurancePlanService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = InsurancePlanRepository(session)

    #### 供 agent 的 save_insurance_plan 工具调用：新建一条方案 ####
    async def create_plan(
        self,
        user_id: int,
        data: InsurancePlanCreate,
    ) -> UUID:
        try:
            plan = await self.repository.create(
                user_id=user_id,
                data=data,
            )
            await self.session.commit()
            return plan.id
        except Exception:
            await self.session.rollback()
            raise

    #### 方案列表 ####
    async def list_plans(self, user_id: int) -> list[InsurancePlanResponse]:
        plans = await self.repository.list_by_user(user_id)
        return await self._build_many(plans)

    #### 当前方案（最近修改且未全部投保） ####
    async def get_current(self, user_id: int) -> InsurancePlanResponse:
        plan = await self.repository.get_current(user_id)
        if plan is None:
            raise InsurancePlanNotFoundError
        return (await self._build_many([plan]))[0]

    #### 按 id 查方案 ####
    async def get_plan(self, user_id: int, plan_id: UUID) -> InsurancePlanResponse:
        plan = await self.repository.get_by_id(plan_id, user_id)
        if plan is None:
            raise InsurancePlanNotFoundError
        return (await self._build_many([plan]))[0]

    #### 保存当前方案（创建或覆盖） ####
    async def save_current(
        self,
        user_id: int,
        data: InsurancePlanCreate,
    ) -> InsurancePlanResponse:
        try:
            plan = await self.repository.get_current(user_id)
            if plan is None:
                plan = InsurancePlan(
                    user_id=user_id,
                    plan_name=data.plan_name,
                )
                self.session.add(plan)
                await self.session.flush()
            else:
                plan.version += 1

            plan.plan_name = data.plan_name
            plan.summary = data.summary
            plan.budget_note = data.budget_note
            plan.insured_profile = data.insured_profile
            # 方案项被整体替换，投保状态回到未投保
            plan.status = "uninsured"
            plan.annual_premium_budget = self.repository._total_budget(data)
            await self.session.flush()

            await self.repository.replace_items(plan, data)
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

        return await self.get_plan(user_id, plan.id)

    #### 标记方案项已投保，并生成教学保单 ####
    async def mark_item_insured(
        self,
        user_id: int,
        plan_id: UUID,
        item_id: UUID,
    ) -> InsurancePlanResponse:
        plan = await self.repository.get_by_id(plan_id, user_id)
        if plan is None:
            raise InsurancePlanNotFoundError

        item = await self.repository.get_item(plan_id, item_id)
        if item is None:
            raise PlanItemNotFoundError

        try:
            if item.status != "insured":
                item.status = "insured"
                self.session.add(self._build_policy(user_id, plan, item))

                items = await self.repository.list_items([plan.id])
                plan.status = (
                    "insured"
                    if items and all(plan_item.status == "insured" for plan_item in items)
                    else "applying"
                )
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

        return await self.get_plan(user_id, plan_id)

    @staticmethod
    def _build_policy(user_id: int, plan: InsurancePlan, item: InsurancePlanItem) -> Policy:
        now = datetime.now(timezone.utc)
        profile = plan.insured_profile or {}
        insured_name = str(profile.get("name") or "").strip() or None

        return Policy(
            user_id=user_id,
            product_id=item.product_id,
            policy_number=f"POL-{plan.id.hex[:8].upper()}-{item.id.hex[:8].upper()}",
            application_no=f"APP-{plan.id.hex[:8].upper()}-{item.id.hex[:8].upper()}",
            status="active",
            effective_at=now,
            expires_at=now + timedelta(days=POLICY_VALID_DAYS),
            holder_name=insured_name,
            insured_name=insured_name,
            premium_amount=item.annual_premium_budget,
            payment_frequency="annual",
            beneficiary={"type": "法定受益人"},
            policy_snapshot={
                "plan_id": str(plan.id),
                "plan_name": plan.plan_name,
                "product_id": item.product_id,
            },
            coverage_snapshot={
                "category": item.category,
                "annual_premium_budget": _money(item.annual_premium_budget),
            },
            paid_at=now,
            issued_at=now,
        )

    #### 组装响应 ####
    async def _build_many(
        self,
        plans: list[InsurancePlan],
    ) -> list[InsurancePlanResponse]:
        items = await self.repository.list_items([plan.id for plan in plans])
        products = await self.repository.products_map({item.product_id for item in items})

        items_by_plan: dict[UUID, list[InsurancePlanItem]] = {}
        for item in items:
            items_by_plan.setdefault(item.plan_id, []).append(item)

        return [
            self._build_one(plan, items_by_plan.get(plan.id, []), products)
            for plan in plans
        ]

    @staticmethod
    def _build_one(
        plan: InsurancePlan,
        items: list[InsurancePlanItem],
        products: dict[int, Product],
    ) -> InsurancePlanResponse:
        return InsurancePlanResponse(
            id=plan.id,
            user_id=plan.user_id,
            plan_name=plan.plan_name,
            summary=plan.summary,
            budget_note=plan.budget_note,
            insured_profile=plan.insured_profile or {},
            status=plan.status,
            annual_premium_budget=_money(plan.annual_premium_budget),
            version=plan.version,
            created_at=plan.created_at,
            updated_at=plan.updated_at,
            items=[
                InsurancePlanService._build_item(item, products.get(item.product_id))
                for item in items
            ],
        )

    @staticmethod
    def _build_item(
        item: InsurancePlanItem,
        product: Product | None,
    ) -> InsurancePlanItemResponse:
        return InsurancePlanItemResponse(
            id=item.id,
            plan_id=item.plan_id,
            product_id=item.product_id,
            # 老数据没有 category，用产品表的分类兜底
            category=item.category or (product.category if product else None),
            priority=item.priority,
            recommendation_reason=item.recommendation_reason,
            annual_premium_budget=_money(item.annual_premium_budget),
            status=item.status,
            product=(
                ProductBrief(id=product.id, name=product.name, category=product.category)
                if product
                else None
            ),
        )
