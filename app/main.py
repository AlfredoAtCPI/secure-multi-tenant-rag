from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import init_pool, close_pool, get_pool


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
