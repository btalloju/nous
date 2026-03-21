from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.engine import get_db
from app.db.models import Settings
from app.schemas.settings import SettingsRead, SettingsUpdate
from app.middleware.auth import verify_token

router = APIRouter(tags=["settings"])


async def get_or_create_settings(db: AsyncSession) -> Settings:
    result = await db.execute(select(Settings).where(Settings.id == 1))
    settings_row = result.scalar_one_or_none()
    if not settings_row:
        settings_row = Settings(id=1)
        db.add(settings_row)
        await db.commit()
        await db.refresh(settings_row)
    return settings_row


@router.get("/settings", response_model=SettingsRead)
async def get_settings(
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_token),
):
    return await get_or_create_settings(db)


@router.put("/settings", response_model=SettingsRead)
async def update_settings(
    body: SettingsUpdate,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_token),
):
    row = await get_or_create_settings(db)
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(row, field, value)
    await db.commit()
    await db.refresh(row)
    return row
