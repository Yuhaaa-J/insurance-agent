from dataclasses import dataclass
from typing import Annotated, Any, Literal, NotRequired

from langgraph.graph import MessagesState
from pydantic import BaseModel, Field


# 路由意图常量
Intent = Literal[
    "chitchat",
    "recommendation_plan",
    "claim",
    "human_handoff",
    "fallback",
]


class RouteResult(BaseModel):
    """意图识别结果"""

    intent: Intent = Field(description="本轮消息应该进入的工作流")
    reason: str = Field(description="判断该意图的理由")


AdditionalInfo = dict[str, Any]


def merge_additional_info(
    left: dict[str, AdditionalInfo] | None,
    right: dict[str, AdditionalInfo] | None,
) -> dict[str, AdditionalInfo]:
    """按照AI消息id合并引用信息（messages 之外的另一个 reducer）。

    注意 reducer 必须返回合并后的完整值，不能返回 None，
    否则下一次更新会把整个 additional_info 覆盖成 None。
    """
    if not left:
        return dict(right or {})
    if not right:
        return dict(left)
    return {**left, **right}


class InsuranceAgentState(MessagesState):
    """保险顾问主Graph状态"""

    # 首轮对话时这两个键还没有值，所以是 NotRequired
    active_workflow: NotRequired[Intent]     # 本轮对话激活的工作流
    previous_workflow: NotRequired[Intent]   # 上一轮对话激活的工作流
    additional_info: Annotated[              # 记录AI回答中的引用来源信息
        dict[str, AdditionalInfo],
        merge_additional_info,
    ]


@dataclass(frozen=True)
class InsuranceAgentContext:
    """保险顾问Agent运行时上下文"""

    user_id: int
