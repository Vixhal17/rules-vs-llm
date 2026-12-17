from __future__ import annotations

import csv
import hashlib
import json
import os
import random
import time
from pathlib import Path
from typing import Any

import pandas as pd

from project_a.llm.client import MODEL_NAME, call_gemini
from project_b.inject import PROBLEM_TYPES, inject

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
TEST_DIR = DATA_DIR / "batches_test"
RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
BATCH_CSV = RESULTS_DIR / "llm_batch.csv"
ROW_CSV = RESULTS_DIR / "llm_row.csv"
CACHE_DIR = Path(__file__).resolve().parent.parent.parent / "project_a" / "llm" / "cache"

# Paid-rate estimate for cost per 1M rows (test runs used free tier)
INPUT_USD_PER_M = 0.30
OUTPUT_USD_PER_M = 2.50

BATCH_SAMPLE_ROWS = 50
NUM_BATCHES_PER_PROBLEM = 5
ROW_MODE_PROBLEMS = (
    "type_descriptor_mismatch",
    "status_resolution_contradiction",
    "fake_pii",
)
ROW_MODE_EACH = 20  # 20 damaged + 20 clean = 40 shuffled rows per call
BASE_SEED = 2000

BATCH_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "problems_found": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
        },
        "flagged_row_ids": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
        },
        "reasons": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
        },
    },
    "required": ["problems_found", "flagged_row_ids", "reasons"],
}

ROW_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "flagged_row_ids": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
        },
        "reasons": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
        },
    },
    "required": ["flagged_row_ids", "reasons"],
}


def _load_test_batches(limit: int) -> list[pd.DataFrame]:
    paths = sorted(TEST_DIR.glob("batch_*.csv"))[:limit]
    return [pd.read_csv(p, dtype=str, keep_default_na=True) for p in paths]


def _read_cache_metrics(prompt: str, run_number: int, model: str) -> dict[str, Any]:
    cache_key = hashlib.sha256(
        json.dumps({"model": model, "prompt": prompt, "run_number": run_number}, sort_keys=True).encode("utf-8")
    ).hexdigest()
    path = CACHE_DIR / f"{cache_key}.json"
    if not path.exists():
        return {"latency_ms": 0.0, "input_tokens": 0, "output_tokens": 0}
    rec = json.loads(path.read_text(encoding="utf-8"))
    return {
        "latency_ms": float(rec.get("latency_ms") or 0.0),
        "input_tokens": int(rec.get("input_tokens") or 0),
        "output_tokens": int(rec.get("output_tokens") or 0),
    }


def _est_cost_usd(in_tokens: int, out_tokens: int) -> float:
    return (in_tokens / 1_000_000) * INPUT_USD_PER_M + (out_tokens / 1_000_000) * OUTPUT_USD_PER_M


def _summarize_batch(df: pd.DataFrame) -> dict[str, Any]:
    cols = []
    for c in df.columns:
        s = df[c]
        null_pct = round(float((s.isna() | (s.astype(str).str.strip() == "")).mean() * 100), 2)
        nunique = int(s.nunique(dropna=True))
        cols.append({"column": c, "dtype": str(s.dtype), "null_pct": null_pct, "nunique": nunique})

    agency_nulls = {}
    if "agency" in df.columns and "resolution_description" in df.columns:
        null_m = df["resolution_description"].isna() | (df["resolution_description"].astype(str).str.strip() == "")
        for ag, grp in df.groupby("agency"):
            if len(grp) >= 5:
                agency_nulls[str(ag)] = round(float(null_m.loc[grp.index].mean() * 100), 1)

    return {
        "row_count": len(df),
        "column_count": len(df.columns),
        "columns": cols,
        "exact_duplicate_count": int(df.duplicated(keep="first").sum()),
        "agency_resolution_null_pct": agency_nulls,
    }


def _build_batch_prompt(df: pd.DataFrame, seed: int) -> str:
    summary = _summarize_batch(df)
    sample_n = min(BATCH_SAMPLE_ROWS, len(df))
    sample = df.sample(n=sample_n, random_state=seed)
    sample_rows = []
    for idx, row in sample.iterrows():
        rec = {"_row_id": str(idx)}
        for col in df.columns:
            val = row[col]
            rec[col] = None if pd.isna(val) else str(val)[:140]
        sample_rows.append(rec)

    allowed = ", ".join(PROBLEM_TYPES)
    return (
        "You are auditing a batch of NYC 311 service request records for data quality issues.\n"
        f"Check ONLY for these problem types (exact names): {allowed}.\n"
        "Return JSON with:\n"
        "- problems_found: list of exact problem type names actually present (empty if clean)\n"
        "- flagged_row_ids: list of `_row_id` strings for affected sample rows\n"
        "- reasons: short one-sentence reason per problem found\n"
        "Do NOT report issues that are not clearly supported by the summary or sample.\n\n"
        f"BATCH SUMMARY:\n{json.dumps(summary, ensure_ascii=False)}\n\n"
        f"SAMPLE OF {sample_n} RANDOM ROWS:\n{json.dumps(sample_rows, ensure_ascii=False)}\n"
    )


def _build_row_prompt(problem_type: str, rows_payload: list[dict[str, Any]]) -> str:
    guidance = {
        "type_descriptor_mismatch": "Flag rows where `complaint_type` and `descriptor` clearly do NOT belong together.",
        "status_resolution_contradiction": "Flag rows where `status` clearly contradicts `resolution_description` (note: a Closed duplicate saying the original complaint is still open is NOT a contradiction).",
        "fake_pii": "Flag rows containing personal phone numbers or personal email addresses in `resolution_description`.",
    }[problem_type]
    return (
        f"Audit these {len(rows_payload)} NYC 311 rows for `{problem_type}`.\n"
        f"{guidance}\n"
        "Return JSON with `flagged_row_ids` (list of `_row_id` strings that have the issue) and `reasons`.\n\n"
        f"ROWS:\n{json.dumps(rows_payload, ensure_ascii=False)}\n"
    )


def run_batch_mode(test_batches: list[pd.DataFrame], run_id: str) -> list[dict[str, Any]]:
    print("=== MODE 1: BATCH MODE (5 clean + 5 injected per problem x 12 = 65 calls) ===")
    clean_found: list[set[str]] = []
    clean_in = clean_out = 0
    clean_lat = 0.0

    for b_idx, bdf in enumerate(test_batches):
        prompt = _build_batch_prompt(bdf, seed=BASE_SEED + b_idx)
        try:
            resp = call_gemini(prompt=prompt, run_number=1, model=MODEL_NAME, response_schema=BATCH_SCHEMA)
            clean_found.append({str(x).strip() for x in resp.get("problems_found", [])})
        except Exception as e:
            print(f"  clean batch {b_idx} ERROR: {e}")
            clean_found.append(set())
        m = _read_cache_metrics(prompt, 1, MODEL_NAME)
        clean_lat += m["latency_ms"]
        clean_in += m["input_tokens"]
        clean_out += m["output_tokens"]

    results: list[dict[str, Any]] = []
    for p_idx, ptype in enumerate(PROBLEM_TYPES):
        detected = 0
        tot_in = tot_out = tot_rows = 0
        tot_lat = 0.0

        for b_idx, bdf in enumerate(test_batches):
            seed = BASE_SEED + (p_idx + 1) * 100 + b_idx
            damaged, _ = inject(bdf, problem_type=ptype, rate=0.02, seed=seed)
            prompt = _build_batch_prompt(damaged, seed=seed)
            try:
                resp = call_gemini(prompt=prompt, run_number=1, model=MODEL_NAME, response_schema=BATCH_SCHEMA)
                found = {str(x).strip() for x in resp.get("problems_found", [])}
                if ptype in found:
                    detected += 1
            except Exception as e:
                print(f"  {ptype} batch {b_idx} ERROR: {e}")
            m = _read_cache_metrics(prompt, 1, MODEL_NAME)
            tot_lat += m["latency_ms"]
            tot_in += m["input_tokens"]
            tot_out += m["output_tokens"]
            tot_rows += len(damaged)

        fa = sum(1 for s in clean_found if ptype in s)
        cost_per_m_rows = (_est_cost_usd(tot_in, tot_out) / max(tot_rows, 1)) * 1_000_000
        rows_per_sec = tot_rows / max(tot_lat / 1000.0, 1e-6)
        row = {
            "run_id": run_id,
            "mode": "batch",
            "problem_type": ptype,
            "batches_tested": NUM_BATCHES_PER_PROBLEM,
            "clean_batches": NUM_BATCHES_PER_PROBLEM,
            "batch_detection_rate": f"{detected / NUM_BATCHES_PER_PROBLEM:.2f}",
            "false_alarm_rate": f"{fa / NUM_BATCHES_PER_PROBLEM:.2f}",
            "total_rows": tot_rows,
            "avg_latency_ms": round(tot_lat / NUM_BATCHES_PER_PROBLEM, 1),
            "avg_input_tokens": round(tot_in / NUM_BATCHES_PER_PROBLEM, 1),
            "avg_output_tokens": round(tot_out / NUM_BATCHES_PER_PROBLEM, 1),
            "rows_per_sec": round(rows_per_sec, 1),
            "est_cost_per_1m_rows_usd": round(cost_per_m_rows, 2),
        }
        results.append(row)
        print(
            f"  {ptype:31s} | det={row['batch_detection_rate']} | fa={row['false_alarm_rate']} "
            f"| {row['avg_latency_ms']}ms | in={row['avg_input_tokens']} out={row['avg_output_tokens']} "
            f"| ${row['est_cost_per_1m_rows_usd']}/1M rows"
        )

    return results


def run_row_mode(base_batch: pd.DataFrame, run_id: str) -> list[dict[str, Any]]:
    print("\n=== MODE 2: ROW MODE (20 damaged + 20 clean shuffled per problem = 3 calls) ===")
    results: list[dict[str, Any]] = []
    for p_idx, ptype in enumerate(ROW_MODE_PROBLEMS):
        seed = BASE_SEED + 9000 + p_idx
        damaged_full, manifest = inject(base_batch, problem_type=ptype, rate=0.05, seed=seed)
        changed = manifest["changed_rows"][:ROW_MODE_EACH]
        changed_set = {str(i) for i in changed}
        clean_pool = [i for i in base_batch.index if i not in set(manifest["changed_rows"])]
        rng = random.Random(seed)
        clean_picked = rng.sample(clean_pool, ROW_MODE_EACH)

        combined = [(str(i), damaged_full.loc[i], True) for i in changed] + [
            (str(i), damaged_full.loc[i], False) for i in clean_picked
        ]
        rng.shuffle(combined)

        payload = []
        for rid, row, _ in combined:
            payload.append(
                {
                    "_row_id": rid,
                    "complaint_type": None if pd.isna(row["complaint_type"]) else str(row["complaint_type"]),
                    "descriptor": None if pd.isna(row["descriptor"]) else str(row["descriptor"]),
                    "status": None if pd.isna(row["status"]) else str(row["status"]),
                    "resolution_description": (
                        None if pd.isna(row["resolution_description"]) else str(row["resolution_description"])[:220]
                    ),
                }
            )

        prompt = _build_row_prompt(ptype, payload)
        resp = call_gemini(prompt=prompt, run_number=1, model=MODEL_NAME, response_schema=ROW_SCHEMA)
        flagged = {str(x).strip() for x in resp.get("flagged_row_ids", [])}

        tp = sum(1 for rid in changed_set if rid in flagged)
        fp = sum(1 for rid, _, is_bad in combined if (not is_bad) and rid in flagged)
        recall = tp / len(changed_set)
        fa_rate = fp / ROW_MODE_EACH

        m = _read_cache_metrics(prompt, 1, MODEL_NAME)
        n_rows = len(combined)
        cost_per_m = (_est_cost_usd(m["input_tokens"], m["output_tokens"]) / n_rows) * 1_000_000
        rows_per_sec = n_rows / max(m["latency_ms"] / 1000.0, 1e-6)

        row = {
            "run_id": run_id,
            "mode": "row",
            "problem_type": ptype,
            "sample_rows": n_rows,
            "damaged_rows": len(changed_set),
            "clean_rows": ROW_MODE_EACH,
            "row_recall": f"{recall:.3f}",
            "false_alarm_rate": f"{fa_rate:.3f}",
            "latency_ms": round(m["latency_ms"], 1),
            "input_tokens": m["input_tokens"],
            "output_tokens": m["output_tokens"],
            "rows_per_sec": round(rows_per_sec, 2),
            "est_cost_per_1m_rows_usd": round(cost_per_m, 2),
        }
        results.append(row)
        print(
            f"  {ptype:31s} | recall={row['row_recall']} ({tp}/{len(changed_set)}) "
            f"| fa={row['false_alarm_rate']} ({fp}/{ROW_MODE_EACH}) "
            f"| {row['latency_ms']}ms | in={row['input_tokens']} out={row['output_tokens']} "
            f"| {row['rows_per_sec']} rows/s | ${row['est_cost_per_1m_rows_usd']}/1M rows"
        )
    return results


def _append_csv(path: Path, new_rows: list[dict[str, Any]]) -> None:
    fieldnames = list(new_rows[0].keys())
    existing: list[dict[str, Any]] = []
    if path.exists():
        with path.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if "run_id" not in r or not r["run_id"]:
                    r["run_id"] = "baseline"
                existing.append(r)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(existing + new_rows)


def main() -> None:
    run_id = os.getenv("RUN_ID") or time.strftime("%Y%m%d_%H%M%S")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    test_batches = _load_test_batches(NUM_BATCHES_PER_PROBLEM)

    batch_rows = run_batch_mode(test_batches, run_id)
    _append_csv(BATCH_CSV, batch_rows)
    print(f"\nSaved batch results to {BATCH_CSV}")

    row_rows = run_row_mode(test_batches[0], run_id)
    _append_csv(ROW_CSV, row_rows)
    print(f"Saved row results to {ROW_CSV}")


if __name__ == "__main__":
    main()
