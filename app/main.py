from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import init_pool, close_pool, get_pool
from app.ingest import ingest_document
from app.models import IngestRequest, IngestResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_pool()
    yield
    await close_pool()


app = FastAPI(title="Secure Multi-Tenant RAG", lifespan=lifespan)


@app.get("/health")
async def health():
    pool = get_pool()
    async with pool.acquire() as conn:
        version = await conn.fetchval("SELECT version()")
    return {"status": "ok", "db": version}


@app.post("/ingest", response_model=IngestResponse)
async def ingest(req: IngestRequest):
    # Auth (JWT + admin role) added in Milestone 3
    ids = await ingest_document(
        tenant_id=req.tenant_id,
        title=req.title,
        content=req.content,
        metadata=req.metadata,
    )
    return IngestResponse(chunks_inserted=len(ids), chunk_ids=ids)
