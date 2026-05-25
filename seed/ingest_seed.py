"""
Seed script: reads all .txt files in seed/<tenant>/ and ingests them via the API.

Usage:
    python seed/ingest_seed.py [--base-url http://localhost:8001]
"""
import argparse
import sys
from pathlib import Path

import httpx

SEED_DIR = Path(__file__).parent
TENANT_DIRS = ["novapay", "medilink", "codenest"]


def parse_title(text: str) -> tuple[str, str]:
    """Extract 'title: ...' from first line; return (title, remaining_content)."""
    lines = text.strip().splitlines()
    if lines and lines[0].lower().startswith("title:"):
        title = lines[0].split(":", 1)[1].strip()
        content = "\n".join(lines[1:]).strip()
        return title, content
    return "Untitled", text.strip()


def main(base_url: str) -> None:
    with httpx.Client(base_url=base_url, timeout=60.0) as client:
        # Get admin token
        resp = client.post("/auth/token", json={"tenant_id": "admin"})
        resp.raise_for_status()
        admin_token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {admin_token}"}

        total_chunks = 0
        total_docs = 0

        for tenant_id in TENANT_DIRS:
            tenant_dir = SEED_DIR / tenant_id
            if not tenant_dir.exists():
                print(f"[warn] No seed directory for {tenant_id}, skipping.")
                continue

            doc_files = sorted(tenant_dir.glob("*.txt"))
            print(f"\n--- {tenant_id.upper()} ({len(doc_files)} docs) ---")

            for doc_file in doc_files:
                raw = doc_file.read_text(encoding="utf-8")
                title, content = parse_title(raw)

                resp = client.post(
                    "/ingest",
                    json={
                        "tenant_id": tenant_id,
                        "title": title,
                        "content": content,
                        "metadata": {"source_file": doc_file.name},
                    },
                    headers=headers,
                )
                resp.raise_for_status()
                result = resp.json()
                chunks = result["chunks_inserted"]
                total_chunks += chunks
                total_docs += 1
                print(f"  ✓ {title} ({chunks} chunk{'s' if chunks != 1 else ''})")

        print(f"\nDone. {total_docs} documents → {total_chunks} chunks ingested.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8001")
    args = parser.parse_args()
    main(args.base_url)
