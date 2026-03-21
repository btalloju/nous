from pydantic import BaseModel
from datetime import datetime


class KnowledgeDocumentCreate(BaseModel):
    title: str
    source_type: str  # pdf | url | youtube
    source_ref: str | None = None
    tags: list[str] = []


class KnowledgeDocumentRead(BaseModel):
    id: str
    title: str
    source_type: str
    source_ref: str | None
    status: str
    chunk_count: int | None
    tags: list[str] | None
    created_at: datetime

    model_config = {"from_attributes": True}
