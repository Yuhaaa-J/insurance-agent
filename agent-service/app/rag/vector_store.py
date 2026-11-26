"""RAG 的向量模型 / Milvus 向量库统一入口。

应用启动（app.rag）和离线建库脚本（scripts/ingest_rag.py）必须用同一套
embedding 模型和 collection 配置，否则写入和查询的向量维度/字段对不上。
"""

from langchain_milvus import BM25BuiltInFunction, Milvus
from langchain_openai import OpenAIEmbeddings

from app.core.config import settings

# collection 名称
COLLECTION_NAME = "insurance_collection"
# 阿里云文本向量模型（OpenAI 兼容接口），输出 1024 维
EMBEDDING_MODEL = "qwen3.7-text-embedding-flash"
EMBEDDING_DIM = 1024


def create_embeddings() -> OpenAIEmbeddings:
    """创建向量模型（阿里云 DashScope 的 OpenAI 兼容接口）。"""
    return OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        api_key=settings.llm.dashscope_api_key,
        base_url=settings.llm.dashscope_base_url,
        # 兼容接口不保证支持 tiktoken 分词，关掉本地 token 切分，整段直接发
        check_embedding_ctx_length=False,
        # 这个 embedding 接口单次最多 25 条（超过报 batch size is invalid），
        # OpenAIEmbeddings 默认一次发 1000 条，必须调小
        chunk_size=25,
    )


def create_vector_store(embeddings: OpenAIEmbeddings | None = None) -> Milvus:
    """创建 Milvus 向量库（dense 向量 + content 上的 BM25 稀疏向量）。"""
    return Milvus(
        embedding_function=embeddings or create_embeddings(),
        collection_name=COLLECTION_NAME,
        builtin_function=BM25BuiltInFunction(
            analyzer_params={"type": "chinese"},
        ),
        vector_field=["dense", "sparse"],
        connection_args={"uri": settings.rag.milvus_url},
        auto_id=True,
    )
