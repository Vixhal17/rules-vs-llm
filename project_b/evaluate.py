from __future__ import annotations

import csv
import os
import time
from pathlib import Path
from typing import Any

import pandas as pd

from project_b.detectors import rules as rules_detector
from project_b.detectors import statistical as stat_detector
from project_b.inject import PROBLEM_TYPES, inject

DATA_DIR = Path(__file__).resolve().parent / "data"
DEV_DIR = DATA_DIR / "batches_dev"
TEST_DIR = DATA_DIR / "batches_test"
RESULTS_CSV = Path(__file__).resolve().parent / "results" / "detectors.csv"

INJECT_RATE = 0.02
NUM_BATCHES = 10
BASE_SEED = 1000
COLUMN_PROBLEMS = {"renamed_or_dropped_column"}


def _load_batches(folder: Path, limit: int | None = None) -> list[pd.DataFrame]:
    paths = sorted(folder.glob("batch_*.csv"))
    if limit is not None:
        paths = paths[:limit]
    return [pd.read_csv(p, dtype=str, keep_default_na=True) for p in paths]


def _alerts_for_problem(alerts: list[dict[str, Any]], problem_type: str) -> list[dict[str, Any]]:
    return [a for a in alerts if a["problem_type"] == problem_type]


def main() -> None:
    run_id = os.getenv("RUN_ID") or time.strftime("%Y%m%d_%H%M%S")
    dev_batches = _load_batches(DEV_DIR)
    test_batches = _load_batches(TEST_DIR, limit=NUM_BATCHES)
    if len(test_batches) < NUM_BATCHES:
        raise RuntimeError(f"Need at least {NUM_BATCHES} test batches, found {len(test_batches)}")

    stat_model = stat_detector.fit(dev_batches)

    rows_out: list[dict[str, Any]] = []
    for detector_name in ("rules", "statistical"):
        def _run(df: pd.DataFrame) -> list[dict[str, Any]]:
            if detector_name == "rules":
                return rules_detector.detect(df)
            return stat_detector.detect(df, stat_model)

        # Evaluate false alarms on 10 clean test batches
        clean_alerts_list: list[list[dict[str, Any]]] = []
        t0 = time.perf_counter()
        total_clean_rows = 0
        for bdf in test_batches:
            clean_alerts_list.append(_run(bdf))
            total_clean_rows += len(bdf)
        clean_elapsed = time.perf_counter() - t0
        clean_rps = round(total_clean_rows / max(clean_elapsed, 1e-6), 1)

        for p_idx, problem_type in enumerate(PROBLEM_TYPES):
            detected_batches = 0
            recalls: list[float] = []
            total_rows = 0
            elapsed = 0.0

            for b_idx, bdf in enumerate(test_batches):
                seed = BASE_SEED + p_idx * 100 + b_idx
                damaged, manifest = inject(bdf, problem_type=problem_type, rate=INJECT_RATE, seed=seed)
                ts = time.perf_counter()
                alerts = _run(damaged)
                elapsed += time.perf_counter() - ts
                total_rows += len(damaged)

                matched = _alerts_for_problem(alerts, problem_type)
                if matched:
                    detected_batches += 1

                if problem_type not in COLUMN_PROBLEMS and manifest["changed_rows"]:
                    flagged_set: set[Any] = set()
                    for a in matched:
                        flagged_set.update(a["flagged_rows"])
                    target_set = set(manifest["changed_rows"])
                    recalls.append(len(flagged_set & target_set) / len(target_set))

            false_alarms = sum(1 for al in clean_alerts_list if _alerts_for_problem(al, problem_type))
            batch_det_rate = detected_batches / NUM_BATCHES
            false_alarm_rate = false_alarms / NUM_BATCHES
            row_recall = "n/a" if problem_type in COLUMN_PROBLEMS else f"{sum(recalls) / len(recalls):.3f}"
            rows_per_sec = round(total_rows / max(elapsed, 1e-6), 1)

            row = {
                "run_id": run_id,
                "detector": detector_name,
                "problem_type": problem_type,
                "batch_detection_rate": f"{batch_det_rate:.2f}",
                "row_recall": row_recall,
                "false_alarm_rate": f"{false_alarm_rate:.2f}",
                "rows_per_sec": rows_per_sec,
                "cost_usd": "0.00",
                "clean_rows_per_sec": clean_rps,
            }
            rows_out.append(row)
            print(
                f"{detector_name:11s} | {problem_type:31s} | det={row['batch_detection_rate']} "
                f"| recall={row['row_recall']:>5s} | fa={row['false_alarm_rate']} | {rows_per_sec:>8.1f} rows/s"
            )

    RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "run_id",
        "detector",
        "problem_type",
        "batch_detection_rate",
        "row_recall",
        "false_alarm_rate",
        "rows_per_sec",
        "cost_usd",
        "clean_rows_per_sec",
    ]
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
    print(f"\nSaved {len(rows_out)} rows to {RESULTS_CSV}")


if __name__ == "__main__":
    main()
