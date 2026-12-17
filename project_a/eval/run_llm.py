from __future__ import annotations

import csv
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

from project_a.llm.client import MODEL_NAME
from project_a.llm.query_calculator import build_prompt, query_tax_with_llm

ROOT_DIR = Path(__file__).resolve().parent.parent
ANCHOR_CSV = ROOT_DIR / "tests" / "anchor_cases.csv"
CACHE_DIR = ROOT_DIR / "llm" / "cache"
RESULTS_CSV = Path(__file__).resolve().parent / "results_llm.csv"


def _load_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    with ANCHOR_CSV.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            cases.append(
                {
                    "id": row["id"],
                    "inputs": {
                        "financial_year": row["financial_year"],
                        "age": int(row["age"]),
                        "gross_salary": int(row["gross_salary"]),
                    },
                    "expected_new": int(row["expected_new"]),
                    "expected_old": int(row["expected_old"]),
                }
            )

    # Case D1 from tests/test_deductions.py
    cases.append(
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
        }
    )
    return cases


def _read_cache_metrics(prompt: str, run_number: int, model: str) -> dict[str, Any]:
    cache_key = hashlib.sha256(
        json.dumps({"model": model, "prompt": prompt, "run_number": run_number}, sort_keys=True).encode("utf-8")
    ).hexdigest()
    cache_path = CACHE_DIR / f"{cache_key}.json"
    if not cache_path.exists():
        return {"latency_ms": "", "input_tokens": "", "output_tokens": ""}
    record = json.loads(cache_path.read_text(encoding="utf-8"))
    return {
        "latency_ms": record.get("latency_ms", ""),
        "input_tokens": record.get("input_tokens", ""),
        "output_tokens": record.get("output_tokens", ""),
    }


def main() -> None:
    run_id = os.getenv("RUN_ID") or time.strftime("%Y%m%d_%H%M%S")
    run_number = 1
    model = MODEL_NAME
    rows: list[dict[str, Any]] = []

    for case in _load_cases():
        cid = case["id"]
        prompt = build_prompt(case["inputs"])
        exp_new = case["expected_new"]
        exp_old = case["expected_old"]

        actual_new: Any = ""
        actual_old: Any = ""
        actual_rec = ""
        status = "FAIL"
        error_msg = ""

        try:
            resp = query_tax_with_llm(case["inputs"], run_number=run_number, model=model)
            actual_new = resp.get("new_tax", "")
            actual_old = resp.get("old_tax", "")
            actual_rec = resp.get("recommended_regime", "")
            if actual_new == exp_new and actual_old == exp_old:
                status = "PASS"
        except Exception as exc:
            error_msg = f"{type(exc).__name__}: {exc}"

        metrics = _read_cache_metrics(prompt=prompt, run_number=run_number, model=model)
        rows.append(
            {
                "run_id": run_id,
                "id": cid,
                "model": model,
                "expected_new": exp_new,
                "expected_old": exp_old,
                "actual_new": actual_new,
                "actual_old": actual_old,
                "recommended_regime": actual_rec,
                "status": status,
                "latency_ms": metrics["latency_ms"],
                "input_tokens": metrics["input_tokens"],
                "output_tokens": metrics["output_tokens"],
                "error": error_msg,
            }
        )
        print(
            f"{cid}: {status} | exp=({exp_new}, {exp_old}) actual=({actual_new}, {actual_old}) "
            f"| latency={metrics['latency_ms']}ms | in={metrics['input_tokens']} out={metrics['output_tokens']}"
            + (f" | error={error_msg}" if error_msg else "")
        )

    fieldnames = [
        "run_id",
        "id",
        "model",
        "expected_new",
        "expected_old",
        "actual_new",
        "actual_old",
        "recommended_regime",
        "status",
        "latency_ms",
        "input_tokens",
        "output_tokens",
        "error",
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

    passed = sum(1 for r in rows if r["status"] == "PASS")
    print(f"\nSaved {len(rows)} results to {RESULTS_CSV} ({passed}/{len(rows)} passed)")


if __name__ == "__main__":
    main()
