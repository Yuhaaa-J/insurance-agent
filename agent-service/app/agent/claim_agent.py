"""理赔子 Agent：查询理赔记录 / 详情，并按保单生成理赔指引。"""

from uuid import UUID

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool
from langgraph.prebuilt import ToolRuntime

from app.agent.schemas import InsuranceAgentContext
from app.core.config import settings
from app.core.logging import get_logger
from app.infra.database import AsyncSessionFactory
from app.modules.claim.guide_service import get_claim_guide_for_user
from app.modules.claim.service import ClaimService
from app.modules.policy.exceptions import PolicyNotFoundError

logger = get_logger(__name__)


SYSTEM_PROMPT = """
你是“安心保”的理赔助手，负责回答理赔进度、理赔记录和理赔材料/流程问题。

工作要求：
1. 用户问“我的理赔到哪了/有没有理赔记录”时，先调用 query_my_claims 查询；
   可以根据用户说的状态传 status：submitted（已提交）、reviewing（审核中）、
   approved（已通过）、rejected（已拒赔）、paid（已支付）。
2. 用户问某一条理赔的详情时，调用 query_claim_detail（claim_id 从 query_my_claims 结果里取）。
3. 用户问“要准备什么材料/怎么理赔”时，调用 query_claim_guide：
   - 用户提到某条理赔/案件号时，传 claim_id；
   - 用户明确保单时，传 policy_id；
   - 都没有时先调用 query_my_claims，从结果里取 claim_id 或 policy.id。
4. 只能依据工具返回的结果回答，不要编造理赔进度、金额、审核结论。
5. 查不到记录时，引导用户去“我的保单”确认保单是否生效，不要假设已经投保。
6. 回答简短、分点；最后提醒：具体材料、时效和结论以承保公司审核为准。
""".strip()


async def fetch_my_claims(user_id: int, status: str | None = None) -> list[dict]:
    async with AsyncSessionFactory() as session:
        result = await ClaimService(session).list_claims(
            user_id=user_id,
            status=status,
        )
    return [item.model_dump(mode="json") for item in result.items]


async def resolve_claim(service: ClaimService, user_id: int, claim_ref: str):
    """claim_ref 既可能是 UUID，也可能是用户说的案件号 CLM-xxx。"""
    try:
        return await service.get_claim(user_id, UUID(claim_ref))
    except ValueError:
        return await service.get_claim_by_number(user_id, claim_ref)


async def fetch_claim_detail(user_id: int, claim_ref: str) -> dict:
    async with AsyncSessionFactory() as session:
        claim = await resolve_claim(ClaimService(session), user_id, claim_ref)
    return claim.model_dump(mode="json")


async def fetch_claim_guide(user_id: int, policy_id: UUID) -> dict:
    async with AsyncSessionFactory() as session:
        guide = await get_claim_guide_for_user(session, user_id, policy_id)
    return guide.model_dump(mode="json")


async def fetch_claim_guide_by_claim(user_id: int, claim_ref: str) -> dict:
    async with AsyncSessionFactory() as session:
        claim = await resolve_claim(ClaimService(session), user_id, claim_ref)
        if claim.policy_id is None:
            raise ValueError("该理赔记录没有关联保单")
        guide = await get_claim_guide_for_user(session, user_id, claim.policy_id)
    return guide.model_dump(mode="json")


@tool
async def query_my_claims(
    runtime: ToolRuntime[InsuranceAgentContext],
    status: str | None = None,
) -> list[dict] | dict:
    """查询当前登录用户的理赔记录。

    Args:
        status: 可选，按状态筛选：submitted、reviewing、approved、rejected、paid。
    """
    try:
        return await fetch_my_claims(runtime.context.user_id, status)
    except Exception as exc:  # noqa: BLE001
        logger.exception("query_my_claims 执行失败")
        return {"error": f"查询理赔记录失败：{exc}"}


@tool
async def query_claim_detail(
    runtime: ToolRuntime[InsuranceAgentContext],
    claim_id: str,
) -> dict:
    """查询某一条理赔记录的详情。

    Args:
        claim_id: 理赔记录 ID 或案件号（如 CLM-DEMO-2026-0001），可从 query_my_claims 的返回结果中获取。
    """
    try:
        return await fetch_claim_detail(runtime.context.user_id, claim_id)
    except Exception as exc:  # noqa: BLE001
        logger.exception("query_claim_detail 执行失败")
        return {"error": f"查询理赔详情失败：{exc}"}


@tool
async def query_claim_guide(
    runtime: ToolRuntime[InsuranceAgentContext],
    policy_id: str | None = None,
    claim_id: str | None = None,
) -> dict:
    """按理赔记录或保单查询理赔步骤和材料清单。

    Args:
        policy_id: 保单 ID，可从 query_my_claims 返回的 policy.id 获取。
        claim_id: 理赔记录 ID 或案件号（如 CLM-DEMO-2026-0001），优先于 policy_id。
    """
    try:
        if claim_id:
            return await fetch_claim_guide_by_claim(runtime.context.user_id, claim_id)
        if policy_id:
            return await fetch_claim_guide(runtime.context.user_id, UUID(policy_id))
        return {"error": "请提供 claim_id 或 policy_id，或先调用 query_my_claims 查询理赔记录。"}
    except PolicyNotFoundError:
        return {"error": "没有找到该保单，或保单不属于当前用户，请先在“我的保单”确认。"}
    except Exception as exc:  # noqa: BLE001
        logger.exception("query_claim_guide 执行失败")
        return {"error": f"查询理赔指引失败：{exc}"}


def init_claim_agent():
    """初始化理赔子 Agent（作为主图节点使用，继承父图 checkpointer）。"""
    model = init_chat_model(
        model=settings.llm.chat_model,
        model_provider="deepseek",
        api_key=settings.llm.api_key,
        extra_body={"thinking": {"type": "disabled"}},
    )

    agent = create_agent(
        model=model,
        tools=[query_my_claims, query_claim_detail, query_claim_guide],
        system_prompt=SYSTEM_PROMPT,
        checkpointer=True,
        context_schema=InsuranceAgentContext,
    )
    logger.info("理赔子 Agent 初始化成功~✅️")
    return agent
