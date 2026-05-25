from openai import AsyncOpenAI

from app.config import settings
from app.db import similarity_search
from app.ingest import embed_texts
from app.models import QueryResponse, Source

GENERATION_MODEL = "gpt-4o-mini"

_client = AsyncOpenAI(api_key=settings.openai_api_key)

SYSTEM_PROMPT = """You are a helpful assistant for {tenant_id}.
Answer the user's question using ONLY the context provided below.
If the context does not contain enough information, say so — do not fabricate answers.
Always cite the source document title(s) that support your answer.

Context:
{context}"""


async def query(tenant_id: str, question: str, top_k: int = 5) -> QueryResponse:
    # 1. Embed the question
    [question_embedding] = await embed_texts([question])

    # 2. Filtered similarity search — tenant_id enforced here, never from user input
    rows = await similarity_search(tenant_id, question_embedding, top_k)

    if not rows:
        return QueryResponse(
            answer="I don't have any documents to answer that question.",
            sources=[],
        )

    # 3. Assemble context
    context_parts = []
    for i, row in enumerate(rows, 1):
        context_parts.append(f"[{i}] {row['title']}\n{row['content']}")
    context = "\n\n".join(context_parts)

    # 4. LLM call
    response = await _client.chat.completions.create(
        model=GENERATION_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT.format(tenant_id=tenant_id, context=context)},
            {"role": "user", "content": question},
        ],
        temperature=0.1,
    )

    answer = response.choices[0].message.content

    # 5. Return answer + sources
    sources = [
        Source(
            id=row["id"],
            title=row["title"] or "",
            content=row["content"],
            score=float(row["score"]),
            metadata=row["metadata"] if isinstance(row["metadata"], dict) else {},
        )
        for row in rows
    ]

    return QueryResponse(answer=answer, sources=sources)
