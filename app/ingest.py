import tiktoken
from openai import AsyncOpenAI

from app.config import settings
from app.db import insert_document

EMBEDDING_MODEL = "text-embedding-3-small"
CHUNK_SIZE = 500   # tokens
CHUNK_OVERLAP = 50  # tokens

_client = AsyncOpenAI(api_key=settings.openai_api_key)
_enc = tiktoken.get_encoding("cl100k_base")


def chunk_text(text: str) -> list[str]:
    tokens = _enc.encode(text)
    chunks: list[str] = []
    start = 0
    while start < len(tokens):
        end = min(start + CHUNK_SIZE, len(tokens))
        chunks.append(_enc.decode(tokens[start:end]))
        if end == len(tokens):
            break
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


async def embed_texts(texts: list[str]) -> list[list[float]]:
    # Sends all chunks in one API call (limit: 2048 inputs)
    response = await _client.embeddings.create(model=EMBEDDING_MODEL, input=texts)
    return [item.embedding for item in response.data]


async def ingest_document(
    tenant_id: str,
    title: str,
    content: str,
    metadata: dict | None = None,
) -> list[str]:
    chunks = chunk_text(content)
    embeddings = await embed_texts(chunks)

    ids: list[str] = []
    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        chunk_meta = {**(metadata or {}), "chunk_index": i, "total_chunks": len(chunks)}
        doc_id = await insert_document(
            tenant_id=tenant_id,
            title=title,
            content=chunk,
            embedding=embedding,
            metadata=chunk_meta,
        )
        ids.append(doc_id)

    return ids
