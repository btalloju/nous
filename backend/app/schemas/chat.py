from pydantic import BaseModel
from typing import Any


class ChatMessage(BaseModel):
    role: str
    content: str | None = None


class ChatRequest(BaseModel):
    conversation_id: str | None = None
    messages: list[ChatMessage]
