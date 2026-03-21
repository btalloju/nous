from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, chat, knowledge, settings as settings_router, logs, memory, conversations
from app.config import settings
from app.db.engine import init_db
from app.rag.store import init_qdrant


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await init_qdrant()
    yield


app = FastAPI(title="Nous API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth")
app.include_router(chat.router, prefix="/api")
app.include_router(knowledge.router, prefix="/api")
app.include_router(settings_router.router, prefix="/api")
app.include_router(logs.router, prefix="/api")
app.include_router(memory.router, prefix="/api")
app.include_router(conversations.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok"}
