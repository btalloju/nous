import uuid
import json
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import Settings as SettingsModel, TrackingLog
from app.rag.retriever import retrieve
from app.memory.store import MemoryStore
from app.llm.client import chat_completion


async def handle_search_knowledge_base(args: dict, **kwargs) -> dict:
    query = args.get("query", "")
    top_k = args.get("top_k", settings.rag_top_k)
    results = await retrieve(query, top_k=top_k)
    return {
        "results": [
            {
                "text": r.text,
                "score": r.score,
                "confidence_tier": r.confidence_tier,
                "source_type": r.source_type,
                "tags": r.tags,
            }
            for r in results
        ]
    }


async def handle_get_user_context(args: dict, db: AsyncSession, **kwargs) -> dict:
    result = await db.execute(select(SettingsModel).where(SettingsModel.id == 1))
    row = result.scalar_one_or_none()
    if not row:
        return {"display_name": None, "about_me": None, "health_context": None, "goals": None}
    return {
        "display_name": row.display_name,
        "about_me": row.about_me,
        "health_context": row.health_context,
        "goals": row.goals,
        "knowledge_mode": row.knowledge_mode,
    }


async def handle_update_user_context(args: dict, db: AsyncSession, **kwargs) -> dict:
    result = await db.execute(select(SettingsModel).where(SettingsModel.id == 1))
    row = result.scalar_one_or_none()
    if not row:
        row = SettingsModel(id=1)
        db.add(row)
    for field in ["display_name", "about_me", "health_context", "goals"]:
        if field in args:
            setattr(row, field, args[field])
    await db.commit()
    return {"updated": True}


async def handle_get_tracking_history(args: dict, db: AsyncSession, **kwargs) -> dict:
    log_type = args.get("log_type")
    limit = min(args.get("limit", 10), 50)
    q = select(TrackingLog).order_by(TrackingLog.logged_at.desc()).limit(limit)
    if log_type:
        q = q.where(TrackingLog.log_type == log_type)
    result = await db.execute(q)
    logs = result.scalars().all()
    return {
        "logs": [
            {
                "id": log.id,
                "log_type": log.log_type,
                "data": log.data,
                "notes": log.notes,
                "logged_at": log.logged_at.isoformat() if log.logged_at else None,
            }
            for log in logs
        ]
    }


async def handle_log_entry(args: dict, db: AsyncSession, **kwargs) -> dict:
    entry = TrackingLog(
        id=str(uuid.uuid4()),
        log_type=args.get("log_type", "custom"),
        data=args.get("data"),
        notes=args.get("notes"),
    )
    db.add(entry)
    await db.commit()
    return {"id": entry.id, "logged": True, "log_type": entry.log_type}


async def handle_generate_plan(args: dict, **kwargs) -> dict:
    plan_type = args.get("plan_type", "custom")
    description = args.get("description", "")
    duration_days = args.get("duration_days", 7)
    constraints = args.get("constraints", [])

    prompt = f"""Create a {plan_type} plan: {description}
Duration: {duration_days} days
Constraints: {', '.join(constraints) if constraints else 'none'}

Return structured JSON."""

    response = await chat_completion(
        model=settings.plan_model,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content
    try:
        plan = json.loads(content)
    except json.JSONDecodeError:
        plan = {"title": f"{plan_type} plan", "summary": content}
    return plan


async def handle_get_personal_memories(args: dict, **kwargs) -> dict:
    store = MemoryStore()
    query = args.get("query", "")
    if query:
        memories = await store.search(query)
    else:
        memories = await store.list_all(limit=20)
    return {"memories": memories}


TOOL_HANDLERS = {
    "search_knowledge_base": handle_search_knowledge_base,
    "get_user_context": handle_get_user_context,
    "update_user_context": handle_update_user_context,
    "get_tracking_history": handle_get_tracking_history,
    "log_entry": handle_log_entry,
    "generate_plan": handle_generate_plan,
    "get_personal_memories": handle_get_personal_memories,
}
