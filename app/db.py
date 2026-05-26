import json
import numpy as np
import asyncpg
from pgvector.asyncpg import register_vector

from app.config import settings

_pool: asyncpg.Pool | None = None


async def init_pool() -> asyncpg.Pool:
    global _pool
    _pool = await asyncpg.create_pool(
        settings.database_url,
        min_size=2,
        max_size=10,
        init=register_vector,  # registers pgvector codec on every connection
    )
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool:
        await _pool.close()
        _pool = None


def get_pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("Database pool not initialized")
    return _pool


async def similarity_search(
    tenant_id: str,
    embedding: list[float],
    top_k: int = 5,
) -> list[dict]:
    """Return top-k documents for tenant_id, ordered by cosine similarity."""
    pool = get_pool()
    vec = np.array(embedding, dtype=np.float32)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT id::text, title, content, metadata,
                   1 - (embedding <=> $1) AS score
            FROM documents
            WHERE tenant_id = $2
            ORDER BY embedding <=> $1
            LIMIT $3
            """,
            vec,
            tenant_id,
            top_k,
        )
    return [dict(r) for r in rows]


async def get_source_files(tenant_id: str) -> list[str]:
    """Return distinct source_file values ingested for this tenant."""
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT DISTINCT metadata->>'source_file' AS source_file
            FROM documents
            WHERE tenant_id = $1 AND metadata->>'source_file' IS NOT NULL
            """,
            tenant_id,
        )
    return [r["source_file"] for r in rows]


async def delete_by_source_file(tenant_id: str, source_file: str) -> int:
    """Delete all chunks for a given tenant + source_file. Returns rows deleted."""
    pool = get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute(
            """
            DELETE FROM documents
            WHERE tenant_id = $1 AND metadata->>'source_file' = $2
            """,
            tenant_id,
            source_file,
        )
    return int(result.split()[-1])


async def insert_document(
    tenant_id: str,
    title: str,
    content: str,
    embedding: list[float],
    metadata: dict | None = None,
) -> str:
    """Insert a document chunk and return its UUID."""
    pool = get_pool()
    vec = np.array(embedding, dtype=np.float32)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO documents (tenant_id, title, content, embedding, metadata)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING id::text
            """,
            tenant_id,
            title,
            content,
            vec,
            json.dumps(metadata or {}),
        )
    return row["id"]
