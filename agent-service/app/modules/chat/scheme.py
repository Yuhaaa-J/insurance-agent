from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


###实际上就是与请求体相对应的

class ChatRequest(BaseModel):
    """基础对话请求"""

    thread_id: UUID
    message: str | None = Field(default=None, min_length=1)
    decision: dict[str, Any] | None = None