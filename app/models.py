from typing import Any
from pydantic import BaseModel


class IngestRequest(BaseModel):
    tenant_id: str
    title: str
    content: str
    metadata: dict[str, Any] = {}


class IngestResponse(BaseModel):
    chunks_inserted: int
    chunk_ids: list[str]


class QueryRequest(BaseModel):
    question: str
    top_k: int = 5


class Source(BaseModel):
    id: str
    title: str
    content: str
    score: float
    metadata: dict[str, Any]


class QueryResponse(BaseModel):
    answer: str
    sources: list[Source]


class TokenRequest(BaseModel):
    tenant_id: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
