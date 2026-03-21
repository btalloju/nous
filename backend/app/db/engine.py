import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.config import settings

engine = create_async_engine(settings.database_url, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


def _run_migrations() -> None:
    """Run Alembic migrations synchronously via Python API."""
    from alembic.config import Config
    from alembic import command

    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", settings.database_url)
    command.upgrade(cfg, "head")


async def init_db() -> None:
    """Ensure the data directory exists and apply Alembic migrations."""
    db_path = settings.database_url.replace("sqlite+aiosqlite:///", "")
    dir_part = os.path.dirname(db_path)
    if dir_part:
        os.makedirs(dir_part, exist_ok=True)

    import asyncio

    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, _run_migrations)
    print("Database migrations applied.")


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
