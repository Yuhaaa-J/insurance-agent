from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from .repository import ChatThreadRepository
from .models import ChatThread
from uuid import UUID

from app.modules.chat_threads.exceptions import ChatThreadNotFoundError
from .schemas import ChatHistoryResponse, ChatMessageResponse


#####业务层,真正的实现业务



class ChatThreadService:

    def __init__(self, session: AsyncSession, agent: CompiledStateGraph):
        self.session = session
        self.repository = ChatThreadRepository(session)
        self.agent = agent


####添加会话
    async def add(self, user_id: int , title: str):
        # 用上下文管理，开启事务，运行完成，自动commit，出现异常，自动rollback
        async with self.session.begin():
            # 创建对象，对象 映射 到数据库 一条数据
            chat_thread = ChatThread(user_id = user_id, title = title)
            # 新增对象，就是插入一条数据
            await self.repository.add(chat_thread)

            return chat_thread


#####通过用户查询会话列表
    async def list_by_user(self, user_id: int) -> list[ChatThread]:
        return await self.repository.list_by_user(user_id)




###重命名会话名
    async def rename(
        self,
        thread_id: UUID,
        user_id: int,
        title:str
        ) -> ChatThread:
        async with self.session.begin():
            # 1.根据thread_id和user_id查询，判断是否匹配
            thread = await self.repository.find_owned(thread_id, user_id)
            if thread is None:
                # 为None，说明不存在，或者不属于当前用户，抛出异常
                # raise: 就是指扔出去一个异常，代码会立刻终止，结束运行，把异常扔给调用者
                raise ChatThreadNotFoundError

            # 2.查询后直接修改字段，触发数据库更新
            thread.title = title

            # 3.刷新数据，重新从数据库中查出最新值
            await self.session.flush()
            await self.session.refresh(thread)

        return thread


####删除会话名
    async def delete(self, thread_id: UUID,user_id: int) -> None:
        async with self.session.begin():
            ######先查询会话是否存在，健壮性
            chat_thread = await self.repository.find_owned(thread_id, user_id)
            if chat_thread is None:
                raise ChatThreadNotFoundError

            # 2.删除Checkpointer中的会话状态
            await self.agent.checkpointer.adelete_thread(str(thread_id))


            ###如果存在删除会话,删除会话元数据
            await self.repository.delete(chat_thread)


#####恢复历史引用
    ###也需要把interrupt查出来，以防用户未完成interrupt就意外终止对话
    async def get_history(
            self,
            thread_id: UUID,
            user_id: int,
    ) -> ChatHistoryResponse:
        ##1.校验会话归属
        thread = await self.repository.find_owned(thread_id, user_id)
        if thread is None:
            raise ChatThreadNotFoundError

        ###2.读取Agent最新状态
        config = {"configurable": {"thread_id": str(thread_id)}}
        snapshot = await self.agent.aget_state(config)
        ###3.读取additional_info
        additional_infos = snapshot.values.get("additional_info") or {}
        ###4.处理消息历史
        messages = []
        for message in snapshot.values.get("messages", []):
            #4.1 只保留用户消息和AI消息
            if isinstance(message, HumanMessage):
                role = "user"
            elif isinstance(message, AIMessage):
                role = "assistant"
            else:
                continue
            #4.2 组装信息
            if message.text:
                messages.append(
                    ChatMessageResponse(
                        role=role,
                        content=message.text,
                        additional_info=additional_infos.get(message.id),
                    )
                )
        # 5.处理interrupt（中断信息挂在未完成的任务上）
        interrupt = None
        for task in getattr(snapshot, "tasks", None) or []:
            if task.interrupts:
                interrupt = task.interrupts[0].value
                break

        return ChatHistoryResponse(
            thread_id=thread_id,
            messages=messages,
            interrupt=interrupt,
        )