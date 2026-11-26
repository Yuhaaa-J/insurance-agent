from typing import Annotated, List

from fastapi import APIRouter, Depends, Header,status,Response,Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from .schemas import *
from .service import ChatThreadService
from uuid import UUID



router = APIRouter(prefix="/api/v1/chat-threads", tags=["会话管理的接口"])

####获取service封装成一个函数
####非默认参数必须在默认参数之前
def get_service(request: Request,
                session: AsyncSession = Depends(get_session))->ChatThreadService:
    return ChatThreadService(session,agent=request.app.state.agent)


@router.post("", response_model=ChatThreadResponse)
async def create_chat_thread(
        request: ChatThreadCreate,
        user_id: Annotated[int, Header(alias="x-user-id")],
        service: ChatThreadService = Depends(get_service),  #采用依赖注入的方式
):
    """创建会话"""

    return await service.add(user_id, request.title)

####查询会话
@router.get("", response_model=List[ChatThreadResponse])
async def create_chat_thread(
        user_id: Annotated[int, Header(alias="x-user-id")],
        service: ChatThreadService = Depends(get_service),
):
    """查询会话返回"""

    return await service.list_by_user(user_id)




@router.patch("/{thread_id}", response_model=ChatThreadResponse)
async def rename(
    thread_id: str,
    request: ChatThreadCreate,
    user_id: Annotated[int, Header(alias="x-user-id")],
    service: ChatThreadService = Depends(get_service),
):
    """重命名会话"""

    return await service.rename(thread_id, user_id, request.title)


@router.delete("/{thread_id}",status_code=status.HTTP_204_NO_CONTENT,)
async def delete(
        thread_id: UUID,
        user_id: Annotated[int, Header(alias="x-user-id")],
        service: ChatThreadService = Depends(get_service),
)->Response:
    """删除会话"""

    await service.delete(thread_id, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{thread_id}/messages", response_model=ChatHistoryResponse)
async def get_chat_messages(
        thread_id: UUID,
        user_id: Annotated[int, Header(alias="x-user-id")],
        service: ChatThreadService = Depends(get_service),
):
    """查询指定会话的历史消息（含未完成的人工确认断点）"""
    return await service.get_history(thread_id, user_id)