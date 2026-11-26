import json
from decimal import Decimal
###中断导包
from langgraph.types import interrupt

from langchain.tools import tool
from fastapi.encoders import jsonable_encoder
from langgraph.config import get_stream_writer
from langgraph.prebuilt import ToolRuntime

from app.agent.schemas import InsuranceAgentContext
from app.core.logging import get_logger
from app.infra.database import AsyncSessionFactory
from app.modules.insurance_plan.schemas import InsurancePlanCreate
from app.modules.insurance_plan.service import InsurancePlanService
from app.modules.product.models import Product
from app.modules.product.service import ProductService

logger = get_logger(__name__)



######根据保险种类查询保险产品的工具
@tool
async def query_candidate_products(
    categories: list[str],
    premium_min: Decimal | None = None,
    limit_per_category: int = 5
):
    """
    根据险种和保费条件查询可用于推荐的候选保险产品。当用户咨询具体保险产品或需要保险产品推荐时使用。

    Args:
        categories: 产品分类列表，可选值为 medical、critical_illness、life、accident。
        premium_min: 最低保费上限，可选参数，只返回最低保费小于该值的产品。
        limit_per_category: 每个险种最多返回的产品数量，可选参数，默认5。
    """

    # 工具内部的异常必须自己兜住：一旦抛到 ToolNode 外面，整轮 agent 会中止，
    # checkpoint 会停在“有 tool_calls 但没有 ToolMessage”的状态，
    # 之后这个会话每次请求都会被模型接口以 400 拒绝。
    try:
        async with AsyncSessionFactory() as session:
            # 1.初始化Service
            service = ProductService(session)
            # 2.调用Service，得到候选产品
            products: list[Product] = await service.list_candidates(
                categories,
                premium_min,
                limit_per_category
            )
            # 3.返回给AI，最好把Product处理成json返回
            return jsonable_encoder(products)
    except Exception as exc:  # noqa: BLE001
        logger.exception("query_candidate_products 执行失败")
        return {"error": f"查询保险产品失败：{exc}"}



####保存保险方案的工具
@tool
async def save_insurance_plan(
    plan: InsurancePlanCreate,
    runtime: ToolRuntime[InsuranceAgentContext],
) -> dict[str, str]:
    """请用户确认后，保存当前保险推荐方案。"""

    decision = interrupt(  # 中断执行，把方案发给用户看看
        {
            "plan": plan.model_dump(mode="json"),
            "confirm_info": "是否确认保存这份保险推荐方案？",
            "action": ["approve", "reject"],
        }
    )
    # 如果用户拒绝，则拒绝向下执行
    if decision.get("action") != "approve":
        return {"message": f"用户取消保存保险方案, 原因:{decision.get('reject_reason')}"}
    try:
        async with AsyncSessionFactory() as session:
            service = InsurancePlanService(session)
            plan_id = await service.create_plan(
                user_id=runtime.context.user_id,
                data=plan,
            )
    except Exception as exc:  # noqa: BLE001
        logger.exception("save_insurance_plan 执行失败")
        return {"error": f"保存保险方案失败：{exc}"}

    return {
        "plan_id": str(plan_id),
        "message": "保险方案保存成功",
    }


#####查询指定保险产品的条款内容
@tool
async def query_product_clause(
        query: str,
        product_name: str,
        k: int = 3,
) -> str:
    """查询指定保险产品的条款内容。

    Args:
        query: 需要从保险条款中查询的问题。
        product_name: 保险产品名称，例如“众安尊享e生百万医疗险2026版”“太平洋小蜜蜂6号综合意外险”。
        k: 返回的条款片段数量，可选，默认3。
    """
    from app.rag import retriever

    try:
        # 1.按名称解析产品（模型拿不到产品id，只能给名称）
        async with AsyncSessionFactory() as session:
            product = await ProductService(session).find_by_name(product_name)

        if product is None:
            return f"没有找到产品“{product_name}”，请先调用 query_candidate_products 确认真实产品名称。"

        # 2.按产品id检索条款
        chunks = await retriever.retrieve(query, k, product.id)
    except Exception as exc:  # noqa: BLE001
        logger.exception("query_product_clause 执行失败")
        return f"查询保险条款失败：{exc}"

    if not chunks:
        return f"没有查询到“{product.name}”的相关保险条款。"

     # 把model转换字典数据
    sources = {
        # 给文档编号，最终格式 {"ref-001": {"content": ""}}
        f"ref-{i:03d}": {
            "product_id": chunk.product_id,
            "clause_name": chunk.clause_name,
            "section_path": chunk.section_path,
            "content": chunk.content,
        }
        for i, chunk in enumerate(chunks, start=1)
    }

    # 把sources写到自定义事件中
    ###通过调用get_stream_writer()获取一个writer，
    # 然后就可以写数据到event_stream，生成一个custom事件。
    writer = get_stream_writer()
    writer({"type": "additional_info", "data": sources})



    # 以JSON格式返回
    return json.dumps(sources, ensure_ascii=False)