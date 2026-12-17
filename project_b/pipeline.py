from __future__ import annotations

import csv
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

import pandas as pd

from project_a.llm.client import MODEL_NAME, call_gemini
from project_b.detectors import rules as rules_detector
from project_b.detectors import statistical as stat_detector
from project_b.inject import PROBLEM_TYPES, inject

DATA_DIR = Path(__file__).resolve().parent / "data"
DEV_DIR = DATA_DIR / "batches_dev"
TEST_DIR = DATA_DIR / "batches_test"
RESULTS_CSV = Path(__file__).resolve().parent / "results" / "pipeline.csv"
DEV_STATS_JSON = Path(__file__).resolve().parent / "results" / "pipeline_dev_stats.json"
CACHE_DIR = Path(__file__).resolve().parent.parent / "project_a" / "llm" / "cache"

INPUT_USD_PER_M = 0.30
OUTPUT_USD_PER_M = 2.50

INJECT_RATE = 0.02
NUM_BATCHES = 10
BASE_SEED = 1000
COLUMN_PROBLEMS = {"renamed_or_dropped_column"}

def _load_batches(folder: Path, limit: int | None = None) -> list[pd.DataFrame]:
    paths = sorted(folder.glob("batch_*.csv"))
    if limit is not None:
        paths = paths[:limit]
    return [pd.read_csv(p, dtype=str, keep_default_na=True) for p in paths]


def _est_cost_usd(in_tokens: int, out_tokens: int) -> float:
    return (in_tokens / 1_000_000) * INPUT_USD_PER_M + (out_tokens / 1_000_000) * OUTPUT_USD_PER_M


def _read_cache_metrics(prompt: str, run_number: int, model: str) -> tuple[int, int]:
    key = hashlib.sha256(
        json.dumps({"model": model, "prompt": prompt, "run_number": run_number}, sort_keys=True).encode("utf-8")
    ).hexdigest()
    p = CACHE_DIR / f"{key}.json"
    if not p.exists():
        return 0, 0
    rec = json.loads(p.read_text(encoding="utf-8"))
    return int(rec.get("input_tokens") or 0), int(rec.get("output_tokens") or 0)


PAIR_BATCH_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "verdicts": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "id": {"type": "INTEGER"},
                    "valid_pair": {"type": "BOOLEAN"},
                    "reason": {"type": "STRING"},
                },
                "required": ["id", "valid_pair", "reason"],
            },
        }
    },
    "required": ["verdicts"],
}


def check_pairs_with_llm(
    pairs: list[tuple[str, str]],
    verdict_cache: dict[tuple[str, str], tuple[bool, str]],
    chunk_size: int = 50,
) -> tuple[dict[tuple[str, str], tuple[bool, str]], int, int, int]:
    """Return per-pair verdicts, querying Gemini only for uncached unique pairs (batched for rate-limit efficiency)."""
    results: dict[tuple[str, str], tuple[bool, str]] = {}
    missing: list[tuple[str, str]] = []
    for p in pairs:
        if p in verdict_cache:
            results[p] = verdict_cache[p]
        else:
            missing.append(p)

    llm_calls = 0
    in_tok_total = 0
    out_tok_total = 0

    for i in range(0, len(missing), chunk_size):
        chunk = missing[i : i + chunk_size]
        items = [{"id": idx, "complaint_type": ct, "descriptor": ds} for idx, (ct, ds) in enumerate(chunk)]
        prompt = (
            "For each NYC 311 (complaint_type, descriptor) pair below, decide whether it is a "
            "valid/plausible combination (`valid_pair`: true) or clearly mismatched/unrelated (`valid_pair`: false).\n"
            "Return JSON with `verdicts`, one entry per `id`.\n\n"
            f"PAIRS:\n{json.dumps(items, ensure_ascii=False)}\n"
        )
        resp = call_gemini(prompt=prompt, run_number=1, model=MODEL_NAME, response_schema=PAIR_BATCH_SCHEMA)
        llm_calls += 1
        it, ot = _read_cache_metrics(prompt, 1, MODEL_NAME)
        in_tok_total += it
        out_tok_total += ot

        by_id = {int(v["id"]): (bool(v.get("valid_pair", True)), str(v.get("reason", ""))) for v in resp.get("verdicts", [])}
        for idx, pair in enumerate(chunk):
            verdict = by_id.get(idx, (True, ""))
            verdict_cache[pair] = verdict
            results[pair] = verdict

    return results, llm_calls, in_tok_total, out_tok_total


def run_pipeline(
    df: pd.DataFrame,
    stat_model: dict[str, Any],
    verdict_cache: dict[tuple[str, str], tuple[bool, str]],
) -> tuple[list[dict[str, Any]], int, int, int, int]:
    """Run layered pipeline:
    1. Deterministic rules on every row (using dev-learned agency contacts for PII).
    2. Per-batch statistics for schema drift and agency null spikes.
    3. Cached per-unique-pair LLM verdict ONLY for (complaint_type, descriptor) pairs unseen in dev.
    Returns (alerts, llm_calls, in_tokens, out_tokens, unknown_pairs).
    """
    alerts = rules_detector.detect(
        df,
        dev_agency_phones=stat_model["agency_phones"],
        dev_agency_emails=stat_model["agency_emails"],
    )
    seen_types = {a["problem_type"] for a in alerts}

    stat_alerts = stat_detector.detect(df, stat_model)
    for sa in stat_alerts:
        if sa["problem_type"] in ("renamed_or_dropped_column", "null_spike_one_agency"):
            if sa["problem_type"] not in seen_types:
                alerts.append(sa)
                seen_types.add(sa["problem_type"])

    llm_calls = 0
    in_tokens = 0
    out_tokens = 0
    unknown_pairs = 0

    # Layer 3: only unseen (complaint_type, descriptor) pairs go to LLM (one cached verdict per unique pair)
    if "complaint_type" in df.columns and "descriptor" in df.columns:
        valid_pairs = stat_model["valid_type_descriptor_pairs"]
        unseen_pairs: dict[tuple[str, str], list[Any]] = {}
        for idx, row in df[["complaint_type", "descriptor"]].iterrows():
            if pd.isna(row["complaint_type"]) or pd.isna(row["descriptor"]):
                continue
            ct = str(row["complaint_type"]).strip()
            ds = str(row["descriptor"]).strip()
            if ct and ds and (ct, ds) not in valid_pairs:
                unseen_pairs.setdefault((ct, ds), []).append(idx)

        bad_rows: list[Any] = []
        bad_pair_names: list[str] = []
        if unseen_pairs:
            try:
                verdicts, llm_calls, in_tokens, out_tokens = check_pairs_with_llm(
                    list(unseen_pairs.keys()), verdict_cache
                )
                for (ct, ds), idxs in unseen_pairs.items():
                    is_valid, _ = verdicts.get((ct, ds), (True, ""))
                    if not is_valid:
                        bad_rows.extend(idxs)
                        bad_pair_names.append(f"{ct} / {ds}")
            except Exception:
                # Count unverified pairs as unknown, never as alerts
                unknown_pairs = len(unseen_pairs)

        if bad_rows:
            alerts.append(
                {
                    "problem_type": "type_descriptor_mismatch",
                    "flagged_rows": bad_rows,
                    "flagged_columns": ["descriptor"],
                    "reason": f"LLM flagged {len(bad_pair_names)} unseen complaint_type/descriptor pair(s) as mismatched.",
                }
            )

    return alerts, llm_calls, in_tokens, out_tokens, unknown_pairs


def _run_batch_with_single_retry(
    df: pd.DataFrame,
    stat_model: dict[str, Any],
    verdict_cache: dict[tuple[str, str], tuple[bool, str]],
) -> tuple[list[dict[str, Any]], int, int, int, int, float]:
    """Run pipeline on a batch; if any LLM pairs return unknown, rerun the failed batch once."""
    ts = time.perf_counter()
    alerts, calls, it, ot, unk = run_pipeline(df, stat_model, verdict_cache)
    elapsed = time.perf_counter() - ts
    if unk > 0:
        time.sleep(2.0)
        ts2 = time.perf_counter()
        alerts2, calls2, it2, ot2, unk2 = run_pipeline(df, stat_model, verdict_cache)
        elapsed += time.perf_counter() - ts2
        return alerts2, calls + calls2, it + it2, ot + ot2, unk2, elapsed
    return alerts, calls, it, ot, unk, elapsed


def main() -> None:
    run_id = os.getenv("RUN_ID") or time.strftime("%Y%m%d_%H%M%S")
    dev_batches = _load_batches(DEV_DIR)
    test_batches = _load_batches(TEST_DIR, limit=NUM_BATCHES)
    stat_model = stat_detector.fit(dev_batches)
    verdict_cache: dict[tuple[str, str], tuple[bool, str]] = {}

    print(
        f"Dev baseline: {len(stat_model['valid_type_descriptor_pairs'])} valid pairs, "
        f"{len(stat_model['agency_phones'])} agency phones, {len(stat_model['agency_emails'])} agency emails"
    )

    # Clean batches pass
    clean_alerts_list: list[list[dict[str, Any]]] = []
    clean_llm_calls = 0
    clean_in = clean_out = clean_unknown_batches = 0
    for bdf in test_batches:
        al, calls, it, ot, unk, _ = _run_batch_with_single_retry(bdf, stat_model, verdict_cache)
        clean_alerts_list.append(al)
        clean_llm_calls += calls
        clean_in += it
        clean_out += ot
        if unk > 0:
            clean_unknown_batches += 1
    print(
        f"Clean pass ({NUM_BATCHES} batches): {clean_llm_calls} unique unseen-pair LLM calls, "
        f"unknown_batches={clean_unknown_batches}"
    )

    rows_out: list[dict[str, Any]] = []
    missed_problems: list[str] = []

    for p_idx, ptype in enumerate(PROBLEM_TYPES):
        detected = 0
        unknown_batches = 0
        unknown_pairs_total = 0
        recalls: list[float] = []
        tot_rows = 0
        tot_calls = 0
        tot_in = tot_out = 0
        elapsed = 0.0

        for b_idx, bdf in enumerate(test_batches):
            seed = BASE_SEED + p_idx * 100 + b_idx
            damaged, manifest = inject(bdf, problem_type=ptype, rate=INJECT_RATE, seed=seed)
            alerts, calls, it, ot, unk, b_elapsed = _run_batch_with_single_retry(damaged, stat_model, verdict_cache)
            elapsed += b_elapsed

            tot_rows += len(damaged)
            tot_calls += calls
            tot_in += it
            tot_out += ot
            if unk > 0:
                unknown_batches += 1
                unknown_pairs_total += unk

            matched = [a for a in alerts if a["problem_type"] == ptype]
            if matched:
                detected += 1

            if ptype not in COLUMN_PROBLEMS and manifest["changed_rows"]:
                flagged_set: set[Any] = set()
                for a in matched:
                    flagged_set.update(a["flagged_rows"])
                target_set = set(manifest["changed_rows"])
                recalls.append(len(flagged_set & target_set) / len(target_set))

        fa = sum(1 for al in clean_alerts_list if any(a["problem_type"] == ptype for a in al))
        det_rate = detected / NUM_BATCHES
        fa_rate = fa / NUM_BATCHES
        row_recall = "n/a" if ptype in COLUMN_PROBLEMS else f"{sum(recalls) / len(recalls):.3f}"
        rows_per_sec = round(tot_rows / max(elapsed, 1e-6), 1)
        cost_per_m = round((_est_cost_usd(tot_in, tot_out) / max(tot_rows, 1)) * 1_000_000, 2)

        if det_rate < 1.0:
            missed_problems.append(f"{ptype} (det={det_rate:.2f}, recall={row_recall}, unknown={unknown_batches})")

        row = {
            "run_id": run_id,
            "problem_type": ptype,
            "batch_detection_rate": f"{det_rate:.2f}",
            "row_recall": row_recall,
            "false_alarm_rate": f"{fa_rate:.2f}",
            "unknown_batches": unknown_batches,
            "unknown_pairs": unknown_pairs_total,
            "clean_unknown_batches": clean_unknown_batches,
            "llm_calls": tot_calls,
            "input_tokens": tot_in,
            "output_tokens": tot_out,
            "rows_per_sec": rows_per_sec,
            "est_cost_per_1m_rows_usd": cost_per_m,
        }
        rows_out.append(row)
        print(
            f"{ptype:31s} | det={row['batch_detection_rate']} | recall={row['row_recall']:>5s} "
            f"| fa={row['false_alarm_rate']} | unk={unknown_batches} ({unknown_pairs_total} pairs) "
            f"| llm_calls={tot_calls:>3d} | {rows_per_sec:>7.1f} rows/s | ${cost_per_m:.2f}/1M"
        )

    RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows_out[0].keys())
    existing: list[dict[str, Any]] = []
    if RESULTS_CSV.exists():
        with RESULTS_CSV.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if "run_id" not in r or not r["run_id"]:
                    r["run_id"] = "baseline"
                existing.append(r)
    with RESULTS_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(existing + rows_out)

    dev_stats = {
        "run_id": run_id,
        "valid_type_descriptor_pairs": len(stat_model["valid_type_descriptor_pairs"]),
        "agency_phones_count": len(stat_model["agency_phones"]),
        "agency_emails_count": len(stat_model["agency_emails"]),
        "clean_unseen_pair_llm_calls": clean_llm_calls,
        "clean_unknown_batches": clean_unknown_batches,
        "unique_pairs_cached_session": len(verdict_cache),
    }
    DEV_STATS_JSON.write_text(json.dumps(dev_stats, indent=2), encoding="utf-8")

    print(f"\nSaved {len(rows_out)} rows to {RESULTS_CSV} and dev stats to {DEV_STATS_JSON}")
    print(f"Unique pairs cached in session: {len(verdict_cache)}")
    print("Problems with <100% batch detection:", missed_problems or "None")


if __name__ == "__main__":
    main()
