from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, ForeignKey, Integer, Numeric, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreateAtMixin, UpdateAtMixin


class InsurancePlan(Base, CreateAtMixin, UpdateAtMixin):
    """用户保险方案"""

    __tablename__ = "insurance_plans"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        # 注意：users 表目前没有对应的 ORM 模型（metadata 里没有 users），
        # 写 ForeignKey("users.id") 会让 SQLAlchemy 在 flush 时报
        # NoReferencedTableError: could not find table 'users'。
        # 数据库层面的外键依然存在，这里只保留普通字段。
        # 以后补了 User 模型，再改回 ForeignKey("users.id") 即可。
    )
    plan_name: Mapped[str] = mapped_column(String(120))
    summary: Mapped[str | None] = mapped_column(Text)
    budget_note: Mapped[str | None] = mapped_column(Text)
    insured_profile: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    annual_premium_budget: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2)
    )
    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        server_default="1",
    )
    status: Mapped[str] = mapped_column(
        String(30),
        default="uninsured",
        server_default="uninsured",
    )


class InsurancePlanItem(Base, CreateAtMixin, UpdateAtMixin):
    """保险方案项"""

    __tablename__ = "insurance_plan_items"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    plan_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("insurance_plans.id", ondelete="CASCADE"),
    )
    product_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("products.id"),
    )
    category: Mapped[str | None] = mapped_column(String(50))
    priority: Mapped[int] = mapped_column(
        Integer,
        default=1,
        server_default="1",
    )
    recommendation_reason: Mapped[str | None] = mapped_column(Text)
    annual_premium_budget: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2)
    )
    status: Mapped[str] = mapped_column(
        String(30),
        default="uninsured",
        server_default="uninsured",
    )