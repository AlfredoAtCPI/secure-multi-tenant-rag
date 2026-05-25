from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.auth import TENANT_IDS, create_token, require_admin
from app.db import init_pool, close_pool, get_pool
from app.ingest import ingest_document
from app.models import IngestRequest, IngestResponse, TokenRequest, TokenResponse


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


@app.post("/ingest", response_model=IngestResponse)
async def ingest(req: IngestRequest, _: str = Depends(require_admin)):
    ids = await ingest_document(
        tenant_id=req.tenant_id,
        title=req.title,
        content=req.content,
        metadata=req.metadata,
    )
    return IngestResponse(chunks_inserted=len(ids), chunk_ids=ids)
