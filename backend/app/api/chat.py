import uuid
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from qdrant_client import AsyncQdrantClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.engine import get_db
from app.db.models import Conversation, Message
from app.schemas.chat import ChatRequest
from app.middleware.auth import verify_token
from app.rag.store import get_qdrant
from app.agent.loop import run_agent

router = APIRouter(tags=["chat"])


@router.post("/chat")
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    qdrant: AsyncQdrantClient = Depends(get_qdrant),
    _: str = Depends(verify_token),
):
    # Get or create conversation
    if request.conversation_id:
        result = await db.execute(
            select(Conversation).where(Conversation.id == request.conversation_id)
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = Conversation(id=str(uuid.uuid4()))
        db.add(conversation)
        await db.commit()

    # Persist user message
    last_msg = request.messages[-1]
    msg = Message(
        id=str(uuid.uuid4()),
        conversation_id=conversation.id,
        role=last_msg.role,
        content=last_msg.content,
    )
    db.add(msg)
    await db.commit()

    messages = [{"role": m.role, "content": m.content} for m in request.messages]

    async def generate():
        full_text = ""
        async for chunk in run_agent(messages, conversation.id, db, qdrant):
            yield chunk
            if chunk.startswith("0:"):
                try:
                    full_text += json.loads(chunk[2:])
                except Exception:
                    pass

        # Persist assistant message
        assistant_msg = Message(
            id=str(uuid.uuid4()),
            conversation_id=conversation.id,
            role="assistant",
            content=full_text,
        )
        db.add(assistant_msg)
        await db.commit()

        # Auto-generate title if first exchange
        if not conversation.title:
            title_words = messages[0].get("content", "")[:50] if messages else "New chat"
            conversation.title = title_words
            await db.commit()

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "X-Conversation-Id": conversation.id,
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
