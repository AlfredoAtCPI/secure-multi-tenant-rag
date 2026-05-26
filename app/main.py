from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.auth import TENANT_IDS, create_token, get_current_tenant, require_admin
from app.db import init_pool, close_pool, get_pool, get_source_files, delete_by_source_file
from app.ingest import ingest_document
from app.models import IngestRequest, IngestResponse, QueryRequest, QueryResponse, TokenRequest, TokenResponse
from app.rag import query as rag_query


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


@app.post("/auth/token", response_model=TokenResponse)
async def get_token(req: TokenRequest):
    """Issue a JWT for a known tenant, or an admin token if tenant_id='admin'."""
    if req.tenant_id != "admin" and req.tenant_id not in TENANT_IDS:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unknown tenant_id: {req.tenant_id}")
    role = "admin" if req.tenant_id == "admin" else "tenant"
    return TokenResponse(access_token=create_token(req.tenant_id, role=role))


@app.post("/query", response_model=QueryResponse)
async def query(req: QueryRequest, tenant_id: str = Depends(get_current_tenant)):
    return await rag_query(tenant_id=tenant_id, question=req.question, top_k=req.top_k)


@app.post("/ingest", response_model=IngestResponse)
async def ingest(req: IngestRequest, _: str = Depends(require_admin)):
    ids = await ingest_document(
        tenant_id=req.tenant_id,
        title=req.title,
        content=req.content,
        metadata=req.metadata,
    )
    return IngestResponse(chunks_inserted=len(ids), chunk_ids=ids)


@app.get("/ingest/sources/{tenant_id}")
async def list_sources(tenant_id: str, _: str = Depends(require_admin)):
    source_files = await get_source_files(tenant_id)
    return {"tenant_id": tenant_id, "source_files": source_files}


@app.delete("/ingest/sources/{tenant_id}/{source_file}")
async def delete_source(tenant_id: str, source_file: str, _: str = Depends(require_admin)):
    deleted = await delete_by_source_file(tenant_id, source_file)
    return {"deleted": deleted}
