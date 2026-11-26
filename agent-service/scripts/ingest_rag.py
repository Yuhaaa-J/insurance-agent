
####定义脚本
####作用：1.初始化脚本 2.增量更新

import asyncio
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.core.logging import get_logger
from app.infra.database import close_database, AsyncSessionFactory
from app.modules.product.models import Product
from app.modules.product.repository import ProductRepository
from app.rag.pipeline import RAGPipeline
from app.rag.vector_store import create_vector_store


logger = get_logger(__name__)


async def find_all_products() -> list[Product]:
    async with AsyncSessionFactory() as session:
        repository = ProductRepository(session)
        # 不传 category 就是把在售产品全部查出来
        return await repository.find_by_category()


async def main() -> None:
    # 和应用运行时共用同一套 embedding / collection 配置
    vector_store = create_vector_store()
    pipeline = RAGPipeline(vector_store)

    try:
        products = await find_all_products()
        logger.info("开始构建RAG知识库", product_count=len(products))

        for index, product in enumerate(products, start=1):
            logger.info(
                "开始处理保险产品",
                progress=f"{index}/{len(products)}",
                product_id=product.id,
                product_name=product.name,
            )
            try:
                await pipeline.ingest(product)
            except Exception:
                # 单个产品失败（MinerU 解析失败、PDF 损坏等）不影响其余产品
                logger.exception(
                    "产品条款入库失败，已跳过",
                    product_id=product.id,
                    product_name=product.name,
                )

        logger.info("RAG知识库构建完成", product_count=len(products))
    finally:
        pipeline.close()
        vector_store.client.close()
        await close_database()


if __name__ == "__main__":
    asyncio.run(main())
