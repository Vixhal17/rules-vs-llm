from __future__ import annotations

import csv
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

from project_a.compiled.reviewed_v2 import calculate as calculate_reviewed
from project_a.engine.calculator import calculate_tax
from project_a.llm.client import MODEL_NAME
from project_a.llm.query_calculator import build_prompt, query_tax_with_llm

RESULTS_CSV = Path(__file__).resolve().parent / "results_determinism.csv"
CACHE_DIR = Path(__file__).resolve().parent.parent / "llm" / "cache"
RUNS = 10
LLM_RUN_OFFSET = 100  # fresh run numbers 101..110 so nothing is served from prior run_number=1 cache

CASES = [
    {
        "id": "A2",
        "inputs": {"financial_year": "2024-25", "age": 30, "gross_salary": 775000},
        "expected_new": 0,
        "expected_old": 59800,
    },
    {
        "id": "A3",
        "inputs": {"financial_year": "2024-25", "age": 30, "gross_salary": 785000},
        "expected_new": 10400,
        "expected_old": 61880,
    },
    {
        "id": "D1",
        "inputs": {
            "financial_year": "2024-25",
            "age": 30,
            "parents_age": 65,
            "city": "Delhi",
            "gross_salary": 1500000,
            "basic_plus_da": 600000,
            "hra_received": 240000,
            "rent_paid": 300000,
            "section_80c": 200000,
            "section_80ccd_1b": 50000,
            "section_80d_self": 30000,
            "section_80d_parents": 60000,
            "home_loan_interest": 250000,
        },
        "expected_new": 130000,
        "expected_old": 61880,
    },
]


def _run_case_method(case: dict[str, Any], method: str, run_id: str) -> dict[str, Any]:
    cid = case["id"]
    exp = (case["expected_new"], case["expected_old"])
    answers: list[str] = []
    latencies: list[float] = []
    passed = 0

    for i in range(1, RUNS + 1):
        elapsed_ms_override: float | None = None
        start = time.perf_counter()
        try:
            if method == "engine":
                res = calculate_tax(**case["inputs"])
                ans = (res.new_tax, res.old_tax)
            elif method == "compiled_reviewed_v2":
                res = calculate_reviewed(case["inputs"])
                ans = (res.get("new_tax"), res.get("old_tax"))
            elif method == "llm":
                rn = LLM_RUN_OFFSET + i
                prompt = build_prompt(case["inputs"])
                res = query_tax_with_llm(case["inputs"], run_number=rn, model=MODEL_NAME)
                ans = (res.get("new_tax"), res.get("old_tax"))
                ckey = hashlib.sha256(
                    json.dumps({"model": MODEL_NAME, "prompt": prompt, "run_number": rn}, sort_keys=True).encode("utf-8")
                ).hexdigest()
                cpath = CACHE_DIR / f"{ckey}.json"
                if cpath.exists():
                    cached_ms = json.loads(cpath.read_text(encoding="utf-8")).get("latency_ms")
                    if cached_ms is not None:
                        elapsed_ms_override = float(cached_ms)
                    else:
                        elapsed_ms_override = None
                else:
                    elapsed_ms_override = None
            else:
                raise ValueError(f"Unknown method: {method}")
            ans_str = f"({ans[0]}, {ans[1]})"
            if ans == exp:
                passed += 1
        except Exception as exc:
            ans_str = f"ERROR: {type(exc).__name__}"
            elapsed_ms_override = None
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        if method == "llm" and elapsed_ms_override is not None:
            elapsed_ms = elapsed_ms_override
        answers.append(ans_str)
        latencies.append(elapsed_ms)

        if method == "llm":
            print(f"  [{method}] {cid} run {i}/{RUNS} (run_number={LLM_RUN_OFFSET + i}): {ans_str} ({elapsed_ms} ms)")

    distinct = sorted(set(answers))
    avg_ms = round(sum(latencies) / len(latencies), 2)
    min_ms = min(latencies)
    max_ms = max(latencies)

    summary = {
        "run_id": run_id,
        "case_id": cid,
        "method": method,
        "runs": RUNS,
        "passed": passed,
        "distinct_count": len(distinct),
        "distinct_answers": " | ".join(distinct),
        "expected": f"({exp[0]}, {exp[1]})",
        "avg_latency_ms": avg_ms,
        "min_latency_ms": min_ms,
        "max_latency_ms": max_ms,
    }
    print(
        f"{method:21s} | {cid} | passed={passed}/{RUNS} | distinct={len(distinct)} "
        f"| avg={avg_ms}ms (min={min_ms}, max={max_ms}) | {summary['distinct_answers']}"
    )
    return summary


def main() -> None:
    run_id = os.getenv("RUN_ID") or time.strftime("%Y%m%d_%H%M%S")
    rows: list[dict[str, Any]] = []
    for method in ("engine", "compiled_reviewed_v2", "llm"):
        for case in CASES:
            rows.append(_run_case_method(case, method, run_id))

    fieldnames = [
        "run_id",
        "case_id",
        "method",
        "runs",
        "passed",
        "distinct_count",
        "distinct_answers",
        "expected",
        "avg_latency_ms",
        "min_latency_ms",
        "max_latency_ms",
    ]
    existing: list[dict[str, Any]] = []
    if RESULTS_CSV.exists():
        with RESULTS_CSV.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if "run_id" not in r or not r["run_id"]:
                    r["run_id"] = "baseline"
                existing.append(r)
    with RESULTS_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(existing + rows)

    print(f"\nSaved {len(rows)} rows to {RESULTS_CSV}")


if __name__ == "__main__":
    main()
