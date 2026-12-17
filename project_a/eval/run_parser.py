from __future__ import annotations

import csv
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

from project_a.llm.client import MODEL_NAME
from project_a.parser.parse import build_parse_prompt, parse_and_calculate

ROOT_DIR = Path(__file__).resolve().parent.parent
DESC_CSV = ROOT_DIR / "tests" / "descriptions.csv"
CACHE_DIR = ROOT_DIR.parent / "replay"
RESULTS_CSV = Path(__file__).resolve().parent / "results_parser.csv"

INT_FIELDS = ("age", "parents_age")
FLOAT_FIELDS = (
    "gross_salary",
    "basic_plus_da",
    "hra_received",
    "rent_paid",
    "section_80c",
    "section_80ccd_1b",
    "section_80d_self",
    "section_80d_parents",
    "home_loan_interest",
)
STR_FIELDS = ("financial_year", "city")
ALL_FIELDS = ("financial_year", "age", "parents_age", "gross_salary", "basic_plus_da", "hra_received",
              "rent_paid", "city", "section_80c", "section_80ccd_1b", "section_80d_self",
              "section_80d_parents", "home_loan_interest")


def _read_cache_metrics(prompt: str, run_number: int, model: str) -> dict[str, Any]:
    cache_key = hashlib.sha256(
        json.dumps({"model": model, "prompt": prompt, "run_number": run_number}, sort_keys=True).encode("utf-8")
    ).hexdigest()
    cache_path = CACHE_DIR / f"{cache_key}.json"
    if not cache_path.exists():
        return {"latency_ms": "", "input_tokens": "", "output_tokens": ""}
    rec = json.loads(cache_path.read_text(encoding="utf-8"))
    return {
        "latency_ms": rec.get("latency_ms", ""),
        "input_tokens": rec.get("input_tokens", ""),
        "output_tokens": rec.get("output_tokens", ""),
    }


def _check_fields(row: dict[str, str], extracted: dict[str, Any]) -> list[str]:
    mismatches: list[str] = []
    for f in ALL_FIELDS:
        exp_raw = row[f].strip()
        got = extracted.get(f)
        if exp_raw == "":
            if got not in (None, ""):
                mismatches.append(f"{f}: exp=null got={got!r}")
        elif f in INT_FIELDS:
            if got is None or int(got) != int(exp_raw):
                mismatches.append(f"{f}: exp={exp_raw} got={got!r}")
        elif f in FLOAT_FIELDS:
            if got is None or float(got) != float(exp_raw):
                mismatches.append(f"{f}: exp={exp_raw} got={got!r}")
        elif f in STR_FIELDS:
            if (got or "").strip().lower() != exp_raw.lower():
                mismatches.append(f"{f}: exp={exp_raw!r} got={got!r}")
    return mismatches


def main() -> None:
    run_id = os.getenv("RUN_ID") or time.strftime("%Y%m%d_%H%M%S")
    run_label = "v3_salary_period"
    model = MODEL_NAME
    run_number = 1
    rows_out: list[dict[str, Any]] = []
    calc_total = calc_pass = ask_total = ask_pass = 0
    false_calculates: list[dict[str, Any]] = []

    with DESC_CSV.open("r", encoding="utf-8", newline="") as f:
        cases = list(csv.DictReader(f))

    for row in cases:
        cid = row["id"]
        msg = row["message"]
        exp_action = row["expected_action"]
        prompt = build_parse_prompt(msg)

        actual_action = ""
        status = "FAIL"
        detail = ""
        false_calc = False

        try:
            out = parse_and_calculate(msg, run_number=run_number, model=model)
            actual_action = "calculate" if out["status"] == "ok" else "ask"
            extracted = out["extracted"]

            if exp_action == "calculate":
                calc_total += 1
                if actual_action != "calculate":
                    detail = f"asked instead of calculate: {out['question']}"
                else:
                    mismatches = _check_fields(row, extracted)
                    if not mismatches:
                        status = "PASS"
                        calc_pass += 1
                    else:
                        detail = "; ".join(mismatches)
            else:
                ask_total += 1
                if actual_action == "ask" and out.get("question"):
                    status = "PASS"
                    ask_pass += 1
                else:
                    false_calc = True
                    detail = f"CALCULATED WHEN SHOULD ASK (new={out['result']['new_tax']}, old={out['result']['old_tax']})"
        except Exception as exc:
            if exp_action == "calculate":
                calc_total += 1
            else:
                ask_total += 1
            actual_action = "error"
            detail = f"{type(exc).__name__}: {exc}"

        metrics = _read_cache_metrics(prompt, run_number, model)
        out_row = {
            "run_id": run_id,
            "run": run_label,
            "id": cid,
            "expected_action": exp_action,
            "actual_action": actual_action,
            "status": status,
            "false_calculate": false_calc,
            "latency_ms": metrics["latency_ms"],
            "input_tokens": metrics["input_tokens"],
            "output_tokens": metrics["output_tokens"],
            "notes": row["notes"],
            "detail": detail,
        }
        rows_out.append(out_row)
        if false_calc:
            false_calculates.append(out_row)
        print(f"{cid}: {status} (exp={exp_action}, got={actual_action}) | {metrics['latency_ms']}ms | {detail}")

    fieldnames = [
        "run_id",
        "run",
        "id",
        "expected_action",
        "actual_action",
        "status",
        "false_calculate",
        "latency_ms",
        "input_tokens",
        "output_tokens",
        "notes",
        "detail",
    ]
    existing_rows: list[dict[str, Any]] = []
    if RESULTS_CSV.exists():
        with RESULTS_CSV.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if "run" not in r or not r["run"]:
                    r["run"] = "v2_salary_source_count"
                if "run_id" not in r or not r["run_id"]:
                    r["run_id"] = "baseline"
                existing_rows.append(r)

    with RESULTS_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(existing_rows + rows_out)

    print(f"\n=== SUMMARY ({len(rows_out)} rows) ===")
    print(f"  calculate: {calc_pass}/{calc_total} passed")
    print(f"  ask:       {ask_pass}/{ask_total} passed")
    print(f"  total:     {calc_pass + ask_pass}/{len(rows_out)} passed")
    print(f"  calculated when should have asked: {len(false_calculates)}")
    for r in false_calculates:
        print(f"    - {r['id']} ({r['notes']}): {r['detail']}")
    print(f"Saved results to {RESULTS_CSV}")


if __name__ == "__main__":
    main()
