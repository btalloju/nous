import uuid
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client.models import PointStruct

from app.config import settings
from app.llm.client import embed_text
from app.rag.store import get_qdrant


async def ingest_document(
    content: str,
    document_id: str,
    source_type: str,
    tags: list[str] | None = None,
) -> int:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    chunks = splitter.split_text(content)
    if not chunks:
        return 0

    embeddings = await embed_text(chunks)

    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=embedding,
            payload={
                "document_id": document_id,
                "source_type": source_type,
                "tags": tags or [],
                "text": chunk,
            },
        )
        for chunk, embedding in zip(chunks, embeddings)
    ]

    client = get_qdrant()
    await client.upsert(collection_name=settings.qdrant_kb_collection, points=points)
    return len(points)
