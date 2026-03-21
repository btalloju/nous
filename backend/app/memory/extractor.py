import json
from datetime import datetime

from app.llm.client import chat_completion
from app.config import settings
from app.memory.store import MemoryStore, MemoryFact

EXTRACTION_PROMPT = """You are extracting personal facts from a conversation to build a long-term memory.

Extract facts in these categories:
- preference: Things the user prefers, likes, or dislikes
- reaction: Physical/emotional reactions to things (foods, activities, medications)
- decision: Decisions the user has made
- progress: Progress updates on goals or health
- context: Important background context about the user

Return a JSON array of objects with fields: content (string), category (string).
Only extract clear, specific facts. If nothing notable, return [].

Conversation:
{conversation}
"""


async def extract_and_store_memories(
    conversation_text: str,
    conversation_id: str,
) -> int:
    prompt = EXTRACTION_PROMPT.format(conversation=conversation_text)
    response = await chat_completion(
        model=settings.memory_model,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content
    try:
        data = json.loads(content)
        facts = data if isinstance(data, list) else data.get("facts", [])
    except (json.JSONDecodeError, AttributeError):
        return 0

    store = MemoryStore()
    today = datetime.utcnow().date().isoformat()
    count = 0
    for fact in facts:
        if isinstance(fact, dict) and "content" in fact:
            await store.add(
                MemoryFact(
                    content=fact["content"],
                    category=fact.get("category", "context"),
                    source_conversation_id=conversation_id,
                    date=today,
                )
            )
            count += 1
    return count
