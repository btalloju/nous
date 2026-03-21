from pydantic import BaseModel
from datetime import datetime


class SettingsRead(BaseModel):
    id: int
    display_name: str | None
    about_me: str | None
    health_context: str | None
    goals: str | None
    knowledge_mode: str
    personal_memory_enabled: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SettingsUpdate(BaseModel):
    display_name: str | None = None
    about_me: str | None = None
    health_context: str | None = None
    goals: str | None = None
    knowledge_mode: str | None = None
    personal_memory_enabled: bool | None = None
