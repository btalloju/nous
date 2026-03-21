from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from datetime import datetime

from app.middleware.auth import verify_token
from app.memory.store import MemoryStore

router = APIRouter(tags=["memory"])


class MemoryRead(BaseModel):
    id: str
    content: str
    category: str | None
    created_at: str | None


@router.get("/memory", response_model=list[MemoryRead])
async def list_memories(
    limit: int = 50,
    _: str = Depends(verify_token),
):
    store = MemoryStore()
    memories = await store.list_all(limit=limit)
    return memories


@router.delete("/memory/{memory_id}", status_code=204)
async def delete_memory(
    memory_id: str,
    _: str = Depends(verify_token),
):
    store = MemoryStore()
    await store.delete(memory_id)
