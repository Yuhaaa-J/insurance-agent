####与前端进行交互
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from fastapi.sse import EventSourceResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from app.modules.chat.scheme import ChatRequest
from app.modules.chat.service import ChatService
from app.modules.chat_threads.schemas import ChatHistoryResponse
from app.modules.chat_threads.service import ChatThreadService

router = APIRouter(prefix="/api/v1/chat", tags=["与AI对话接口"])


###对话函数
def get_chat_service(
        request: Request,
        session: AsyncSession = Depends(get_session),
) -> ChatService:
    # 1.创建chat_service
    agent = request.app.state.agent
    return ChatService(session, agent)


###会话历史用到的service（需要agent读取checkpoint里的消息和中断）
def get_thread_service(
        request: Request,
        session: AsyncSession = Depends(get_session),
) -> ChatThreadService:
    return ChatThreadService(session, agent=request.app.state.agent)


####实现会话窗口流式输出
@router.post("", response_class=EventSourceResponse)
async def chat(request: ChatRequest,
               user_id: Annotated[int, Header(alias="x-user-id")],
               service: ChatService = Depends(get_chat_service)):
    # 不断循环将文本打印出来
    async for sse in service.chat_stream(user_id, request):
        yield sse


###查询历史会话（包含未完成的人工确认断点）
@router.get("/{thread_id}/messages", response_model=ChatHistoryResponse)
async def get_chat_history(thread_id: UUID,
                           user_id: Annotated[int, Header(alias="x-user-id")],
                           service: ChatThreadService = Depends(get_thread_service)):
    """查询指定会话的历史消息"""
    return await service.get_history(thread_id, user_id)
