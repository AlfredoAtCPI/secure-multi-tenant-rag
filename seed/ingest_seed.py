"""
Seed script: reads all .txt files in seed/<tenant>/ and ingests them via the API.

Idempotent: skips files already present in the DB (matched by source_file metadata).
Use --force to delete existing docs and re-ingest.

Usage:
    python seed/ingest_seed.py [--base-url http://localhost:8001] [--force]
"""
import argparse
from pathlib import Path

import httpx

SEED_DIR = Path(__file__).parent
TENANT_DIRS = ["novapay", "medilink", "codenest"]


def parse_title(text: str) -> tuple[str, str]:
    lines = text.strip().splitlines()
    if lines and lines[0].lower().startswith("title:"):
        title = lines[0].split(":", 1)[1].strip()
        content = "\n".join(lines[1:]).strip()
        return title, content
    return "Untitled", text.strip()


def get_existing_source_files(client: httpx.Client, headers: dict, tenant_id: str) -> set[str]:
    """Query the API for already-ingested source_file names for this tenant."""
    resp = client.get(f"/ingest/sources/{tenant_id}", headers=headers)
    if resp.status_code == 200:
        return set(resp.json().get("source_files", []))
    return set()


def main(base_url: str, force: bool) -> None:
    with httpx.Client(base_url=base_url, timeout=60.0) as client:
        resp = client.post("/auth/token", json={"tenant_id": "admin"})
        resp.raise_for_status()
        admin_token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {admin_token}"}

        total_chunks = 0
        total_docs = 0
        total_skipped = 0

        for tenant_id in TENANT_DIRS:
            tenant_dir = SEED_DIR / tenant_id
            if not tenant_dir.exists():
                print(f"[warn] No seed directory for {tenant_id}, skipping.")
                continue

            doc_files = sorted(tenant_dir.glob("*.txt"))
            existing = get_existing_source_files(client, headers, tenant_id)
            print(f"\n--- {tenant_id.upper()} ({len(doc_files)} docs) ---")

            for doc_file in doc_files:
                source_file = doc_file.name

                if source_file in existing and not force:
                    print(f"  [skip] {source_file} (already ingested)")
                    total_skipped += 1
                    continue

                if source_file in existing and force:
                    del_resp = client.delete(
                        f"/ingest/sources/{tenant_id}/{source_file}",
                        headers=headers,
                    )
                    if del_resp.status_code not in (200, 404):
                        print(f"  [warn] Could not delete {source_file}: {del_resp.status_code}")

                raw = doc_file.read_text(encoding="utf-8")
                title, content = parse_title(raw)

                resp = client.post(
                    "/ingest",
                    json={
                        "tenant_id": tenant_id,
                        "title": title,
                        "content": content,
                        "metadata": {"source_file": source_file},
                    },
                    headers=headers,
                )
                resp.raise_for_status()
                result = resp.json()
                chunks = result["chunks_inserted"]
                total_chunks += chunks
                total_docs += 1
                print(f"  [ok] {title} ({chunks} chunk{'s' if chunks != 1 else ''})")

        print(f"\nDone. {total_docs} ingested, {total_skipped} skipped → {total_chunks} chunks total.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8001")
    args = parser.parse_args()
    main(args.base_url)
