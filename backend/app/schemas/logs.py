from pydantic import BaseModel
from datetime import datetime
from typing import Any


class TrackingLogRead(BaseModel):
    id: str
    log_type: str
    data: dict | None
    notes: str | None
    logged_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}
