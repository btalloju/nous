from dataclasses import dataclass

from app.config import settings
from app.llm.client import embed_text
from app.rag.store import get_qdrant
from app.rag.confidence import get_confidence_tier


@dataclass
class RetrievalResult:
    text: str
    score: float
    confidence_tier: str
    document_id: str
    source_type: str
    tags: list[str]


async def retrieve(query: str, top_k: int | None = None) -> list[RetrievalResult]:
    top_k = top_k or settings.rag_top_k
    query_embedding = await embed_text([query])

    client = get_qdrant()
    results = await client.search(
        collection_name=settings.qdrant_kb_collection,
        query_vector=query_embedding[0],
        limit=top_k,
        with_payload=True,
    )

    return [
        RetrievalResult(
            text=hit.payload.get("text", ""),
            score=hit.score,
            confidence_tier=get_confidence_tier(hit.score),
            document_id=hit.payload.get("document_id", ""),
            source_type=hit.payload.get("source_type", ""),
            tags=hit.payload.get("tags", []),
        )
        for hit in results
    ]
