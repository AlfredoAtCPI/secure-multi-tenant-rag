import json
import logging

from openai import AsyncOpenAI

from app.config import settings
from app.db import similarity_search
from app.ingest import embed_texts
from app.models import QueryResponse, Source

GENERATION_MODEL = "gpt-4o-mini"
MAX_RETRIES = 3

logger = logging.getLogger(__name__)
_client = AsyncOpenAI(api_key=settings.openai_api_key)

SYSTEM_PROMPT = """You are a helpful assistant for {tenant_id}.
Answer the user's question using ONLY the context provided below.
You have no knowledge of other tenants or their data.
For greetings or small talk, respond naturally and briefly.
If the context does not contain enough information for a factual question, say so — do not fabricate.

You MUST respond with valid JSON in this exact format:
{{
  "answer": "your answer here",
  "relevant_source_ids": ["id1", "id2"]
}}

Rules for relevant_source_ids:
- Include an ID ONLY if that source directly contains facts you used in the answer.
- Do NOT include a source just because its topic is related — it must actually support a claim in your answer.
- For greetings, small talk, or questions the context cannot answer, use an empty array: [].
- Never include more than 3 IDs.

Sources:
{context}"""


def _validate(data: dict, valid_ids: set[str]) -> tuple[str, list[str]]:
    """Validate JSON structure and return (answer, filtered_relevant_ids).
    Raises ValueError on schema violations."""
    if not isinstance(data.get("answer"), str):
        raise ValueError("'answer' field must be a string")
    if not isinstance(data.get("relevant_source_ids"), list):
        raise ValueError("'relevant_source_ids' must be a list")
    # Silently drop any IDs the model hallucinated
    relevant_ids = [sid for sid in data["relevant_source_ids"] if sid in valid_ids]
    return data["answer"].strip(), relevant_ids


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

    # 3. Build source map and context string
    source_map = {
        row["id"]: Source(
            id=row["id"],
            title=row["title"] or "",
            content=row["content"],
            score=float(row["score"]),
            metadata=row["metadata"] if isinstance(row["metadata"], dict) else {},
        )
        for row in rows
    }

    context = "\n\n".join(
        f'[id:{row["id"]}] {row["title"]}\n{row["content"]}' for row in rows
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT.format(tenant_id=tenant_id, context=context)},
        {"role": "user", "content": question},
    ]

    # 4. LLM call with JSON mode + retry on validation failure
    last_error: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = await _client.chat.completions.create(
                model=GENERATION_MODEL,
                messages=messages,
                temperature=0.1,
                response_format={"type": "json_object"},
            )
            raw = response.choices[0].message.content
            data = json.loads(raw)
            answer, relevant_ids = _validate(data, set(source_map.keys()))
            break
        except (json.JSONDecodeError, ValueError, KeyError) as exc:
            last_error = exc
            logger.warning("RAG JSON attempt %d/%d failed: %s", attempt, MAX_RETRIES, exc)
            if attempt == MAX_RETRIES:
                logger.error("All %d attempts failed, returning fallback", MAX_RETRIES)
                return QueryResponse(
                    answer="Sorry, I encountered an error generating a response. Please try again.",
                    sources=[],
                )
            # Tell the model what went wrong so the retry has better context
            messages = messages + [
                {"role": "assistant", "content": raw},
                {"role": "user", "content": f"Your response was invalid JSON or had the wrong schema. Error: {exc}. Please try again with valid JSON."},
            ]

    # 5. Return answer + only the sources the LLM flagged as relevant
    if not answer:
        answer = "I'm here to help! Ask me anything about the knowledge base."

    relevant_sources = [source_map[sid] for sid in relevant_ids if sid in source_map]

    return QueryResponse(answer=answer, sources=relevant_sources)
