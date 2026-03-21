from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from app.db.engine import get_db
from app.db.models import TrackingLog
from app.schemas.logs import TrackingLogRead
from app.middleware.auth import verify_token

router = APIRouter(tags=["logs"])


@router.get("/logs", response_model=list[TrackingLogRead])
async def list_logs(
    log_type: str | None = Query(None),
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_token),
):
    q = select(TrackingLog).order_by(TrackingLog.logged_at.desc()).limit(limit)
    if log_type:
        q = q.where(TrackingLog.log_type == log_type)
    result = await db.execute(q)
    return result.scalars().all()
