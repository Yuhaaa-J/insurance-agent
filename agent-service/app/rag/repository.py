from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.rag.models import ParentChunk

from collections.abc import Sequence
####数据库查询操作导包
from sqlalchemy import select


######负责管理父块的数据库操作
class ParentChunkRepository:

    def __init__(self, session: AsyncSession):
        self.session = session

####采用先删除，再加入的方法，因为同一个保险可能会被多次操作
    async def delete_by_product_id(self, product_id: int) -> None:
        await self.session.execute(
            delete(ParentChunk).where(
                ParentChunk.product_id == product_id
            )
        )

    def add_all(self, parent_chunks: list[ParentChunk]) -> None:
        self.session.add_all(parent_chunks)



    ####根据子块的parent_id就是父块id，
    ####根据一个id批量查询父块ParentChunk的方法：
    async def list_by_ids(self, ids: list[str]) -> list[ParentChunk]:
        result = await self.session.scalars(
            select(ParentChunk).where(ParentChunk.id.in_(ids))
        )
        return result.all()