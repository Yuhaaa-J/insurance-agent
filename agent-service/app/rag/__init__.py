
####模块的资源初始化和导出定义

#####app.rag模块第一次被导入时，Embedding、VectorStore、Pipeline和Retriever就会创建一次。
# Python会缓存已经加载的模块，所以后续无论导入多少次，拿到的都是同一个Retriever。
# 应用关闭时，只需要调用close_rag()释放连接


from app.rag.pipeline import RAGPipeline
from app.rag.retriever import ParentChunkRetriever
from app.rag.vector_store import create_vector_store

# 1.初始化VectorStore（embedding 模型在 vector_store.py 里统一创建）
_vector_store = create_vector_store()

# 2.创建模块级Pipeline和Retriever
pipeline = RAGPipeline(_vector_store)
retriever = ParentChunkRetriever(_vector_store)


def close_rag() -> None:
    """关闭RAG组件"""
    pipeline.close()
    _vector_store.client.close()

__all__ = ['pipeline', 'retriever', 'close_rag']
