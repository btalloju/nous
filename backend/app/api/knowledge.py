import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.engine import get_db
from app.db.models import KnowledgeDocument
from app.schemas.knowledge import KnowledgeDocumentRead
from app.middleware.auth import verify_token
from app.rag.ingest import ingest_document
from app.rag.store import get_qdrant
from app.config import settings

router = APIRouter(tags=["knowledge"])


async def process_document(doc_id: str, source_type: str, content: str, tags: list[str]):
    from app.db.engine import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(KnowledgeDocument).where(KnowledgeDocument.id == doc_id))
        doc = result.scalar_one_or_none()
        if not doc:
            return
        try:
            doc.status = "processing"
            await db.commit()
            chunk_count = await ingest_document(content, doc_id, source_type, tags)
            doc.status = "ready"
            doc.chunk_count = chunk_count
        except Exception as e:
            doc.status = "failed"
            print(f"Ingestion error for {doc_id}: {e}")
        await db.commit()


@router.post("/knowledge", response_model=KnowledgeDocumentRead, status_code=201)
async def upload_knowledge(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_token),
    source_type: str = Form(...),
    title: str = Form(...),
    tags: str = Form(""),
    url: str = Form(None),
    file: UploadFile | None = File(None),
):
    tags_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    doc_id = str(uuid.uuid4())
    source_ref = url

    doc = KnowledgeDocument(
        id=doc_id,
        title=title,
        source_type=source_type,
        source_ref=source_ref,
        status="pending",
        tags=tags_list,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    # Parse content
    content = ""
    if source_type == "pdf" and file:
        from app.rag.parsers.pdf import parse_pdf
        file_bytes = await file.read()
        content = parse_pdf(file_bytes)
    elif source_type == "url" and url:
        from app.rag.parsers.url import parse_url
        content = parse_url(url)
    elif source_type == "youtube" and url:
        from app.rag.parsers.youtube import parse_youtube
        content = parse_youtube(url)

    if content:
        background_tasks.add_task(process_document, doc_id, source_type, content, tags_list)

    return doc


@router.get("/knowledge", response_model=list[KnowledgeDocumentRead])
async def list_knowledge(
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_token),
):
    result = await db.execute(
        select(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc())
    )
    return result.scalars().all()


@router.delete("/knowledge/{doc_id}", status_code=204)
async def delete_knowledge(
    doc_id: str,
    db: AsyncSession = Depends(get_db),
    qdrant=Depends(get_qdrant),
    _: str = Depends(verify_token),
):
    result = await db.execute(select(KnowledgeDocument).where(KnowledgeDocument.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Delete from Qdrant
    from qdrant_client.models import Filter, FieldCondition, MatchValue
    await qdrant.delete(
        collection_name=settings.qdrant_kb_collection,
        points_selector=Filter(
            must=[FieldCondition(key="document_id", match=MatchValue(value=doc_id))]
        ),
    )

    await db.delete(doc)
    await db.commit()
