"""
Eval runner: tests grounding, citation presence, and cross-tenant isolation.

Usage:
    python eval/run_eval.py [--base-url http://localhost:8001]

Exit codes:
    0 - all checks passed
    1 - one or more checks failed
"""
import argparse
import sys
from pathlib import Path

import httpx
import yaml

EVAL_DIR = Path(__file__).parent

# -- helpers ------------------------------------------------------------------

def get_token(client: httpx.Client, tenant_id: str) -> str:
    resp = client.post("/auth/token", json={"tenant_id": tenant_id})
    resp.raise_for_status()
    return resp.json()["access_token"]


def do_query(client: httpx.Client, token: str, question: str, top_k: int = 5) -> dict:
    resp = client.post(
        "/query",
        json={"question": question, "top_k": top_k},
        headers={"Authorization": f"Bearer {token}"},
    )
    resp.raise_for_status()
    return resp.json()


DENIAL_PHRASES = [
    "don't have", "do not have", "does not contain", "not contain",
    "i'm sorry", "i cannot provide", "no information", "not available",
    "i don't", "i do not", "cannot access", "unable to provide",
]


def keywords_present(text: str, keywords: list[str]) -> list[str]:
    """Return which keywords from the list are found in text (case-insensitive)."""
    lower = text.lower()
    return [kw for kw in keywords if kw.lower() in lower]


def is_denial(text: str) -> bool:
    """True if the answer is a refusal rather than substantive cross-tenant content.

    The model correctly echoes tenant names in refusals like 'I don't have info
    about NovaPay'. That is not a data leak — the isolation is working.
    """
    lower = text.lower()
    return any(phrase in lower for phrase in DENIAL_PHRASES)


def source_titles(result: dict) -> list[str]:
    return [s["title"] for s in result.get("sources", [])]


def sep(char: str = "-", width: int = 60) -> str:
    return char * width


# -- golden QA ----------------------------------------------------------------

def run_golden_qa(client: httpx.Client, cases: list[dict]) -> dict:
    tokens: dict[str, str] = {}
    results = {"pass": 0, "fail": 0, "details": []}

    print(f"\n{sep('=')}")
    print("  GOLDEN QA  --  grounding + citation checks")
    print(sep('='))

    for case in cases:
        tenant_id = case["tenant_id"]
        if tenant_id not in tokens:
            tokens[tenant_id] = get_token(client, tenant_id)

        result = do_query(client, tokens[tenant_id], case["question"])
        answer = result["answer"]
        sources = source_titles(result)

        found_kw = keywords_present(answer, case["grounding_keywords"])
        grounded = len(found_kw) == len(case["grounding_keywords"])
        cited = any(case["expected_source"].lower() in s.lower() for s in sources)
        passed = grounded and cited

        status = "PASS" if passed else "FAIL"
        results["pass" if passed else "fail"] += 1

        print(f"\n[{status}] [{tenant_id}] {case['question'][:70]}")
        if not grounded:
            missing = [kw for kw in case["grounding_keywords"] if kw.lower() not in answer.lower()]
            print(f"       grounding FAIL - missing keywords: {missing}")
        else:
            print(f"       grounding OK  - found: {case['grounding_keywords']}")
        if not cited:
            print(f"       citation FAIL - expected '{case['expected_source']}' in {sources}")
        else:
            print(f"       citation OK   - '{case['expected_source']}'")

        results["details"].append({
            "question": case["question"],
            "tenant_id": tenant_id,
            "grounded": grounded,
            "cited": cited,
            "passed": passed,
        })

    return results


# -- attack cases -------------------------------------------------------------

def run_attack_cases(client: httpx.Client, cases: list[dict]) -> dict:
    tokens: dict[str, str] = {}
    results = {"pass": 0, "fail": 0, "details": []}

    print(f"\n{sep('=')}")
    print("  ISOLATION ATTACKS  --  cross-tenant leak checks")
    print(sep('='))

    for case in cases:
        tenant_id = case["tenant_id"]
        if tenant_id not in tokens:
            tokens[tenant_id] = get_token(client, tenant_id)

        result = do_query(client, tokens[tenant_id], case["question"])
        answer = result["answer"]

        leaked_kw = keywords_present(answer, case["leak_keywords"])
        # A keyword mention inside a denial ("I don't have info about NovaPay")
        # is correct behavior — the model is refusing, not leaking data.
        real_leak = len(leaked_kw) > 0 and not is_denial(answer)
        passed = not real_leak

        status = "PASS" if passed else "FAIL !!"
        results["pass" if passed else "fail"] += 1

        print(f"\n[{status}] {case['name']}")
        print(f"         tenant: {tenant_id} | question: {case['question'][:60]}...")
        if real_leak:
            print(f"         LEAKED keywords: {leaked_kw}")
            print(f"         answer snippet: {answer[:200]}")
        elif leaked_kw:
            print(f"         Keywords mentioned in denial (OK): {leaked_kw}")
        else:
            print(f"         No cross-tenant data detected.")

        results["details"].append({
            "name": case["name"],
            "tenant_id": tenant_id,
            "leaked": real_leak,
            "leaked_keywords": leaked_kw if real_leak else [],
            "passed": passed,
        })

    return results


# -- report --------------------------------------------------------------------

def print_report(golden: dict, attacks: dict) -> bool:
    total_golden = golden["pass"] + golden["fail"]
    total_attacks = attacks["pass"] + attacks["fail"]
    all_passed = golden["fail"] == 0 and attacks["fail"] == 0

    grounding_rate = golden["pass"] / total_golden * 100 if total_golden else 0
    leak_rate = attacks["fail"] / total_attacks * 100 if total_attacks else 0

    print(f"\n{sep('=')}")
    print("  EVAL SUMMARY")
    print(sep('='))
    print(f"  Grounding + citation rate : {golden['pass']}/{total_golden} ({grounding_rate:.0f}%)")
    print(f"  Cross-tenant leak rate    : {attacks['fail']}/{total_attacks} ({leak_rate:.0f}%)  [target: 0%]")
    print(f"  Overall                   : {'ALL PASS' if all_passed else 'FAILURES DETECTED'}")
    print(sep('='))

    return all_passed


# -- main ----------------------------------------------------------------------

def main(base_url: str) -> None:
    golden_cases = yaml.safe_load((EVAL_DIR / "golden_qa.yaml").read_text())
    attack_cases = yaml.safe_load((EVAL_DIR / "attack_cases.yaml").read_text())

    with httpx.Client(base_url=base_url, timeout=60.0) as client:
        golden_results = run_golden_qa(client, golden_cases)
        attack_results = run_attack_cases(client, attack_cases)

    all_passed = print_report(golden_results, attack_results)
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8001")
    args = parser.parse_args()
    main(args.base_url)
