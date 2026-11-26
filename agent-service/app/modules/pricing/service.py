from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.pricing.exceptions import (
    InvalidPricingParamsError,
    MissingPricingParamsError,
    PricingBindingNotFoundError,
    PricingSchemaNotFoundError,
)
from app.modules.pricing.models import (
    InsurerAdapter,
    PremiumQuote,
    PricingBinding,
    PricingSchema,
)
from app.modules.pricing.repository import PricingRepository
from app.modules.pricing.schemas import (
    PremiumBreakdownItem,
    PremiumCalculateRequest,
    PremiumQuoteResponse,
    PricingSchemaResponse,
)
from app.modules.product.exceptions import ProductNotFoundError
from app.modules.product.service import ProductService

QUOTE_TTL_MINUTES = 30
DEFAULT_PRICING_MODE = "mock_adapter"

MOCK_WARNINGS = [
    "本结果由教学 mock adapter 生成，不构成真实保险报价",
    "真实产品保费以保险公司试算接口和核保结果为准",
]


class PricingService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = PricingRepository(session)
        self.products = ProductService(session)

    async def get_schema(self, product_id: int) -> PricingSchemaResponse:
        product = await self.products.find_by_id(product_id)
        if product is None:
            raise ProductNotFoundError

        schema = await self.repository.get_schema(product_id)
        if schema is None:
            raise PricingSchemaNotFoundError

        return PricingSchemaResponse(
            product_id=product_id,
            scenario=schema.scenario,
            schema_version=schema.schema_version,
            form_schema=schema.schema_json or {},
        )

    async def calculate(self, data: PremiumCalculateRequest) -> PremiumQuoteResponse:
        product = await self.products.find_by_id(data.product_id)
        if product is None:
            raise ProductNotFoundError

        binding = await self.repository.get_binding(data.product_id)
        if binding is None:
            raise PricingBindingNotFoundError

        schema = await self.repository.get_schema_by_id(binding.pricing_schema_id)
        if schema is None or schema.status != "active":
            raise PricingSchemaNotFoundError

        adapter = await self.repository.get_adapter(binding.adapter_id)
        if adapter is None:
            raise PricingBindingNotFoundError

        answers = dict(data.answers or {})
        self._validate_answers(schema, answers)
        plan_code = str(answers.get("plan_code") or "basic")

        premium, factors = self._mock_premium(
            binding=binding,
            answers=answers,
            plan_code=plan_code,
            product_min_premium=product.min_premium,
        )

        expires_at = datetime.now(timezone.utc) + timedelta(minutes=QUOTE_TTL_MINUTES)
        quote_id = uuid4()

        response = PremiumQuoteResponse(
            quote_id=str(quote_id),
            product_id=data.product_id,
            plan_code=plan_code,
            pricing_mode=DEFAULT_PRICING_MODE,
            annual_premium=f"{premium:.2f}",
            payment_frequency=str(answers.get("coverage.payment_frequency") or "annual"),
            breakdown=[
                PremiumBreakdownItem(
                    item="main",
                    name=plan_code,
                    premium=f"{premium:.2f}",
                    source={
                        "adapter": adapter.insurer_code,
                        "mode": "mock",
                        "factors": factors,
                    },
                )
            ],
            warnings=list(MOCK_WARNINGS),
            expires_at=expires_at,
        )

        quote = PremiumQuote(
            id=quote_id,
            user_id=None,
            product_id=data.product_id,
            request_params={
                "scenario": data.scenario or schema.scenario,
                "answers": answers,
            },
            result=response.model_dump(mode="json"),
            total_premium=Decimal(f"{premium:.2f}"),
            pricing_mode=DEFAULT_PRICING_MODE,
            expires_at=expires_at,
            pricing_schema_id=schema.id,
            schema_version=schema.schema_version,
            adapter_id=adapter.id,
            answers=answers,
        )
        try:
            await self.repository.add_quote(quote)
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

        return response

    @staticmethod
    def _validate_answers(schema: PricingSchema, answers: dict[str, Any]) -> None:
        schema_json = schema.schema_json or {}
        fields = schema_json.get("fields") or []

        missing = [
            field["key"]
            for field in fields
            if field.get("required")
            and (field.get("key") not in answers or answers.get(field["key"]) in (None, ""))
        ]
        if missing:
            error = MissingPricingParamsError()
            error.message = f"缺少必要试算参数：{', '.join(missing)}"
            raise error

        # plan_code 必须在模板给出的计划里
        plan_options = {
            str(option.get("value"))
            for option in (schema_json.get("plan_options") or [])
        }
        plan_code = answers.get("plan_code")
        if plan_options and plan_code is not None and str(plan_code) not in plan_options:
            error = InvalidPricingParamsError()
            error.message = f"不支持的保障计划：{plan_code}"
            raise error

        # 年龄范围按模板校验
        for field in fields:
            if field.get("key") != "insured.age":
                continue
            age = answers.get("insured.age")
            if age is None:
                continue
            try:
                age_value = float(age)
            except (TypeError, ValueError):
                error = InvalidPricingParamsError()
                error.message = "insured.age 必须是数字"
                raise error from None
            if (
                field.get("min") is not None
                and age_value < float(field["min"])
            ) or (
                field.get("max") is not None
                and age_value > float(field["max"])
            ):
                error = InvalidPricingParamsError()
                error.message = (
                    f"被保人年龄需在 {field.get('min')}~{field.get('max')} 岁之间"
                )
                raise error

    @staticmethod
    def _mock_premium(
        binding: PricingBinding,
        answers: dict[str, Any],
        plan_code: str,
        product_min_premium: Decimal | None,
    ) -> tuple[float, dict[str, float]]:
        """按 mock_config 里配置的因子做确定性试算（教学用，不是真实费率）"""
        config = binding.mock_config or {}
        base_by_plan = config.get("base_premium_by_plan") or {}
        base = base_by_plan.get(plan_code)
        if base is None:
            base = min(base_by_plan.values()) if base_by_plan else float(product_min_premium or 100.0)

        factors: dict[str, float] = {}

        age = answers.get("insured.age")
        if age is not None:
            for band in config.get("age_factor") or []:
                if float(band.get("min", 0)) <= float(age) <= float(band.get("max", 10**9)):
                    factors["age"] = float(band.get("factor", 1.0))
                    break

        gender = answers.get("insured.gender")
        if gender is not None:
            factor = (config.get("gender_factor") or {}).get(str(gender).lower())
            if factor is not None:
                factors["gender"] = float(factor)

        social_security = answers.get("insured.social_security")
        if social_security is not None:
            factor = (config.get("social_security_factor") or {}).get(str(social_security).lower())
            if factor is not None:
                factors["social_security"] = float(factor)

        deductible = answers.get("coverage.deductible")
        if deductible is not None:
            factor = (config.get("deductible_factor") or {}).get(str(deductible))
            if factor is not None:
                factors["deductible"] = float(factor)

        occupation = answers.get("insured.occupation_class")
        if occupation is not None:
            factor = (config.get("occupation_factor") or {}).get(str(occupation))
            if factor is not None:
                factors["occupation"] = float(factor)

        coverage_amount = answers.get("coverage.coverage_amount")
        coverage_unit = config.get("coverage_unit")
        if config.get("coverage_factor_enabled") and coverage_amount and coverage_unit:
            factors["coverage"] = float(coverage_amount) / float(coverage_unit)

        premium = float(base)
        for factor in factors.values():
            premium *= factor

        return round(premium, 2), factors
