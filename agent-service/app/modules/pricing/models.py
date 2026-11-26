from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, DateTime, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreateAtMixin


class PricingSchema(Base):
    """产品保费试算模板（前端动态表单）"""

    __tablename__ = "product_pricing_schemas"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    product_id: Mapped[int] = mapped_column(BigInteger)
    scenario: Mapped[str] = mapped_column(String(60))
    schema_version: Mapped[str] = mapped_column(String(60))
    schema_json: Mapped[dict[str, Any]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(30))
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class InsurerAdapter(Base):
    """保险公司试算适配器（当前都是 mock）"""

    __tablename__ = "insurer_api_adapters"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    insurer_code: Mapped[str] = mapped_column(String(60))
    adapter_type: Mapped[str] = mapped_column(String(30))
    adapter_name: Mapped[str] = mapped_column(String(120))
    config: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(30))


class PricingBinding(Base):
    """产品 <-> 试算模板 <-> 适配器 的绑定关系"""

    __tablename__ = "product_pricing_bindings"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    product_id: Mapped[int] = mapped_column(BigInteger)
    pricing_schema_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True))
    adapter_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True))
    external_product_code: Mapped[str | None] = mapped_column(String(60))
    api_code: Mapped[str | None] = mapped_column(String(60))
    mock_config: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(30))


class PremiumQuote(Base, CreateAtMixin):
    """一次保费试算的结果（quote_id 可被订单引用）"""

    __tablename__ = "premium_quotes"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    user_id: Mapped[int | None] = mapped_column(BigInteger)
    product_id: Mapped[int] = mapped_column(BigInteger)
    request_params: Mapped[dict[str, Any]] = mapped_column(JSONB)
    result: Mapped[dict[str, Any]] = mapped_column(JSONB)
    total_premium: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    pricing_mode: Mapped[str] = mapped_column(String(30))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    pricing_schema_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    schema_version: Mapped[str | None] = mapped_column(String(60))
    adapter_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    answers: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
