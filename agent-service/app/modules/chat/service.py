#####service确认两件事情：1.先确认会话是不是属于该用户 2.确认该会话id调用agent

from typing import AsyncIterator
from uuid import UUID

from fastapi.sse import ServerSentEvent

from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage, ToolMessage
from langgraph.graph.state import CompiledStateGraph
from langgraph.stream import CustomTransformer
from langgraph.types import Command
from sqlalchemy.ext.asyncio.session import AsyncSession

from app.agent.schemas import AdditionalInfo, InsuranceAgentContext
from app.core.logging import get_logger
from app.modules.chat.scheme import ChatRequest
from app.modules.chat_threads.exceptions import ChatThreadNotFoundError
from app.modules.chat_threads.repository import ChatThreadRepository

logger = get_logger(__name__)


class ChatService:

    ###初始化方法
    def __init__(self, session: AsyncSession, agent: CompiledStateGraph):
        self.repository = ChatThreadRepository(session)
        self.agent = agent

    ####每轮开始前检查历史里有没有“残缺的工具调用”，有就自动删掉再继续
    async def _repair_dangling_tool_calls(self, config: dict) -> None:
        """清理“有 tool_calls 但没有对应 ToolMessage”的 AI 消息。

        上一轮如果工具执行到一半崩了（工具抛异常），或者前端断开导致这一轮被取消，
        checkpoint 就会停在“模型已发出 tool_call、工具结果没写回”的状态。
        之后每一轮都会把这条残缺消息发给模型，OpenAI 兼容接口会直接拒绝：
        "assistant message with 'tool_calls' must be followed by tool messages"。
        """
        snapshot = await self.agent.aget_state(config)
        history = (snapshot.values or {}).get("messages", [])

        answered = {m.tool_call_id for m in history if isinstance(m, ToolMessage)}
        dangling = [
            m.id
            for m in history
            if isinstance(m, AIMessage)
            and any(tc["id"] not in answered for tc in (m.tool_calls or []))
        ]
        if not dangling:
            return

        logger.warning("检测到未完成的工具调用，已清理历史消息", message_ids=dangling)
        await self.agent.aupdate_state(
            config,
            {"messages": [RemoveMessage(id=message_id) for message_id in dangling]},
        )

    async def _start_stream(self, _input, config: dict, context: InsuranceAgentContext):
        """按 v3 协议启动事件流（统一封装，避免多处重复参数）"""
        return await self.agent.astream_events(
            _input,
            config,
            context=context,
            version="v3",
            transformers=[CustomTransformer],
        )

    async def _drain(self, stream) -> None:
        """把事件流读空（用于自动取消挂起确认这类不需要输出给前端的运行）"""
        async for _ in stream:
            pass

    async def chat_stream(
        self,
        user_id: int,
        request: ChatRequest,
    ) -> AsyncIterator[ServerSentEvent]:
        ###1.校验会话是否属于用户
        thread = await self.repository.find_owned(request.thread_id, user_id)
        if thread is None:
            raise ChatThreadNotFoundError

        ####2.准备Agent输入
        config = {"configurable": {"thread_id": str(request.thread_id)}}
        context = InsuranceAgentContext(user_id=user_id)

        # 2.0 先看这个会话有没有挂起的“人工确认”断点
        snapshot = await self.agent.aget_state(config)
        has_pending_interrupt = any(
            getattr(task, "interrupts", None)
            for task in (snapshot.tasks or [])
        )

        if request.decision is not None:
            # 2.1 恢复人工确认断点：不能做“清理残缺工具调用”，
            #     否则会把被 interrupt 挂起的 tool_call 删掉，断点就消失了
            if not has_pending_interrupt:
                yield ServerSentEvent(
                    data="当前没有待确认的操作，请直接输入新的问题。",
                    event="error",
                )
                return
            _input = Command(resume=request.decision)
        elif request.message:
            # 2.2 上一轮还有没确认的方案，用户却直接发了新消息：
            #     先按 reject 结束挂起的确认，让状态回到正常，再处理新消息
            if has_pending_interrupt:
                logger.info("用户跳过人工确认并发送新消息，自动取消挂起的确认")
                await self._drain(
                    await self._start_stream(
                        Command(
                            resume={
                                "action": "reject",
                                "reject_reason": "用户跳过确认，提出了新的问题",
                            }
                        ),
                        config,
                        context,
                    )
                )
            # 2.3 新的一轮用户消息：先修掉历史里残缺的工具调用，避免整条会话一直 400
            _input = {"messages": [HumanMessage(content=request.message)]}
            await self._repair_dangling_tool_calls(config)
        else:
            raise ValueError("message 和 decision 至少需要提供一个")

        ####3.调用，采用SSE流式输出
        stream = await self._start_stream(_input, config, context)

        # 3.1 记录工具写入的引用信息
        turn_additional_info: AdditionalInfo = {}

        # v3 协议的事件结构：{"method": "messages"|"custom", "params": {"data": ...}}
        # messages 事件有两种形态：
        #   1) 节点直接返回完整消息 -> data[0] 是 Message 对象
        #   2) 模型流式输出 -> data[0] 是协议字典（message-start / content-block-delta / message-finish）
        async for event in stream:
            method = event.get("method")
            params = event.get("params") or {}
            data = params.get("data")

            if method == "messages":
                part = data[0] if isinstance(data, (list, tuple)) and data else data
                if isinstance(part, AIMessage):
                    if part.text:
                        yield ServerSentEvent(data=part.text, event="message")
                elif isinstance(part, dict):
                    if part.get("event") == "content-block-delta":
                        delta = part.get("delta") or {}
                        if delta.get("type") == "text-delta" and delta.get("text"):
                            yield ServerSentEvent(data=delta["text"], event="message")

            elif method == "custom":
                # 工具通过 get_stream_writer() 写出来的自定义事件（引用信息）
                if isinstance(data, dict) and data.get("type") == "additional_info":
                    turn_additional_info = data.get("data") or {}
                    yield ServerSentEvent(
                        data=turn_additional_info,
                        event="additional_info",
                    )

        # 3.2 人工确认断点：把 interrupt 的 payload 发给前端
        if await stream.interrupted():
            for item in await stream.interrupts():
                yield ServerSentEvent(data=item.value, event="interrupt")

        # 3.3 引用信息挂到本轮最后一条 AI 消息上（供历史消息接口回放）
        if turn_additional_info:
            snapshot = await self.agent.aget_state(config)
            last_ai = next(
                (
                    m
                    for m in reversed(snapshot.values.get("messages", []))
                    if isinstance(m, AIMessage)
                ),
                None,
            )
            if last_ai is not None:
                await self.agent.aupdate_state(
                    config,
                    {"additional_info": {last_ai.id: turn_additional_info}},
                )

        # 3.4 结束标识
        yield ServerSentEvent(data="[DONE]", event="done")
