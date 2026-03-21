import uuid
from dataclasses import dataclass, asdict

from qdrant_client.models import PointStruct, Filter, FieldCondition, MatchValue

from app.config import settings
from app.llm.client import embed_text
from app.rag.store import get_qdrant


@dataclass
class MemoryFact:
    content: str
    category: str
    source_conversation_id: str | None = None
    date: str | None = None


class MemoryStore:
    async def add(self, fact: MemoryFact) -> str:
        client = get_qdrant()
        embedding = await embed_text([fact.content])
        point_id = str(uuid.uuid4())
        await client.upsert(
            collection_name=settings.qdrant_memory_collection,
            points=[
                PointStruct(
                    id=point_id,
                    vector=embedding[0],
                    payload={
                        "content": fact.content,
                        "category": fact.category,
                        "source_conversation_id": fact.source_conversation_id,
                        "date": fact.date,
                    },
                )
            ],
        )
        return point_id

    async def search(self, query: str, top_k: int | None = None) -> list[dict]:
        top_k = top_k or settings.memory_top_k
        client = get_qdrant()
        query_embedding = await embed_text([query])
        results = await client.search(
            collection_name=settings.qdrant_memory_collection,
            query_vector=query_embedding[0],
            limit=top_k,
            with_payload=True,
        )
        return [
            {
                "id": str(hit.id),
                "content": hit.payload.get("content", ""),
                "category": hit.payload.get("category", ""),
                "score": hit.score,
                "date": hit.payload.get("date"),
            }
            for hit in results
        ]

    async def list_all(self, limit: int = 50) -> list[dict]:
        client = get_qdrant()
        results, _ = await client.scroll(
            collection_name=settings.qdrant_memory_collection,
            limit=limit,
            with_payload=True,
        )
        return [
            {
                "id": str(point.id),
                "content": point.payload.get("content", ""),
                "category": point.payload.get("category", ""),
                "created_at": point.payload.get("date"),
            }
            for point in results
        ]

    async def delete(self, memory_id: str):
        client = get_qdrant()
        await client.delete(
            collection_name=settings.qdrant_memory_collection,
            points_selector=[memory_id],
        )
