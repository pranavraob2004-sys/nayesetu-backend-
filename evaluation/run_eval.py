#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple

import requests


DEFAULT_BASE_URL = "http://127.0.0.1:5001"


def load_eval_set(path: Path) -> Dict:
    return json.loads(path.read_text())


def get_article_numbers(payload: Dict) -> List[str]:
    numbers: List[str] = []
    for article in payload.get("articles", []) or []:
        number = (
            article.get("article", {}).get("number")
            or article.get("provision_number")
            or article.get("number")
        )
        if number is None:
            continue
        number = str(number).upper()
        if number not in numbers:
            numbers.append(number)
    return numbers


def expected_intent_matches(expected: str, actual: str) -> bool:
    return expected == actual


def expected_route_matches(expected: str, actual: str) -> bool:
    return expected == actual


def route_from_intent(intent: Dict) -> str:
    intent_type = intent.get("type")
    if intent_type == "UNSUPPORTED":
        return "unsupported"
    if intent_type == "PART_COUNT":
        return "meta_only"
    if intent_type == "COMPARE":
        return "compare"
    if intent_type in {"SCENARIO", "ANALYTICAL"}:
        return "rag"
    return "article"


def retrieval_score(item: Dict, payload: Dict) -> Tuple[bool, str]:
    expected_refs = [str(r).upper() for r in item.get("expected_refs", [])]
    actual_numbers = get_article_numbers(payload)
    category = item.get("category")

    if category == "unsupported":
        ok = not actual_numbers and payload.get("meta", {}).get("type") == "UNSUPPORTED"
        return ok, f"actual={actual_numbers}"

    if item["expected_intent"] == "PART_COUNT":
        meta = payload.get("meta", {})
        ok = isinstance(meta.get("count"), int) and meta["count"] >= 0 and not actual_numbers
        return ok, f"count={meta.get('count')}"

    if not expected_refs:
        ok = bool(actual_numbers)
        return ok, f"actual={actual_numbers}"

    if category in {"scenario", "natural_language"}:
        ok = bool(set(expected_refs) & set(actual_numbers))
        return ok, f"expected_any={expected_refs} actual={actual_numbers}"

    ok = all(ref in actual_numbers for ref in expected_refs)
    return ok, f"expected_all={expected_refs} actual={actual_numbers}"


def run_case(base_url: str, item: Dict) -> Dict:
    question = item["question"]
    response = requests.get(
        f"{base_url}/api/article",
        params={"question": question},
        timeout=60,
    )

    try:
        payload = response.json()
    except Exception:
        payload = {"error": "non-json response", "raw_status": response.status_code}

    intent = payload.get("meta", {}) or {}
    actual_intent = intent.get("type")
    actual_route = route_from_intent(intent)

    route_ok = expected_route_matches(item.get("expected_route", ""), actual_route)
    intent_ok = expected_intent_matches(item.get("expected_intent", ""), actual_intent)
    retrieval_ok, retrieval_detail = retrieval_score(item, payload)

    return {
        "id": item["id"],
        "category": item.get("category"),
        "question": question,
        "expected_intent": item.get("expected_intent"),
        "actual_intent": actual_intent,
        "expected_route": item.get("expected_route"),
        "actual_route": actual_route,
        "route_ok": route_ok,
        "intent_ok": intent_ok,
        "retrieval_ok": retrieval_ok,
        "retrieval_detail": retrieval_detail,
        "status_code": response.status_code,
        "payload": payload,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the NyayaSetu evaluation set against the backend.")
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"Backend base URL (default: {DEFAULT_BASE_URL})",
    )
    parser.add_argument(
        "--file",
        default=str(Path(__file__).with_name("bns_eval_set.json")),
        help="Path to the evaluation JSON file.",
    )
    parser.add_argument(
        "--category",
        default=None,
        help="Optional category filter.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the full report as JSON.",
    )
    args = parser.parse_args()

    eval_set = load_eval_set(Path(args.file))
    items = eval_set["items"]
    if args.category:
        items = [item for item in items if item.get("category") == args.category]

    results = [run_case(args.base_url.rstrip("/"), item) for item in items]

    total = len(results)
    route_pass = sum(1 for r in results if r["route_ok"])
    intent_pass = sum(1 for r in results if r["intent_ok"])
    retrieval_pass = sum(1 for r in results if r["retrieval_ok"])

    report = {
        "name": eval_set.get("name"),
        "scope": eval_set.get("scope"),
        "total": total,
        "route_pass": route_pass,
        "intent_pass": intent_pass,
        "retrieval_pass": retrieval_pass,
        "route_accuracy": round(route_pass / total, 4) if total else 0.0,
        "intent_accuracy": round(intent_pass / total, 4) if total else 0.0,
        "retrieval_accuracy": round(retrieval_pass / total, 4) if total else 0.0,
        "results": results,
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Eval set: {report['name']}")
        print(f"Questions: {total}")
        print(
            "Route pass: {}/{} ({:.1f}%)".format(
                route_pass, total, report["route_accuracy"] * 100 if total else 0
            )
        )
        print(
            "Intent pass: {}/{} ({:.1f}%)".format(
                intent_pass, total, report["intent_accuracy"] * 100 if total else 0
            )
        )
        print(
            "Retrieval pass: {}/{} ({:.1f}%)".format(
                retrieval_pass, total, report["retrieval_accuracy"] * 100 if total else 0
            )
        )
        print("")
        for result in results:
            status = "PASS" if (result["route_ok"] and result["intent_ok"] and result["retrieval_ok"]) else "FAIL"
            print(
                f"[{status}] {result['id']} | {result['category']} | {result['question']}"
            )
            print(
                f"  route: {result['actual_route']} (expected {result['expected_route']}) | "
                f"intent: {result['actual_intent']} (expected {result['expected_intent']})"
            )
            print(f"  retrieval: {result['retrieval_detail']}")
            if status == "FAIL":
                print(f"  backend_status: {result['status_code']}")
            print("")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
