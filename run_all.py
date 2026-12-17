"""Reproduce every reported number across Project A and Project B with one command.

Default mode replays all Gemini responses from replay/ with zero live API calls.
Pass --live (with GEMINI_API_KEY in .env) to allow new live Gemini calls on cache misses.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS_DIR = ROOT / "results"
DATA_CSV = ROOT / "project_b" / "data" / "nyc311_2023_sampled.csv"
EXPECTED_SHA_JSON = ROOT / "project_b" / "expected_data_sha256.json"
LIVE_CALLS_LOG = ROOT / "project_a" / "llm" / "logs" / "run_all_live_calls.txt"
INPUT_USD_PER_M = 0.30
OUTPUT_USD_PER_M = 2.50


def _run(title: str, cmd: list[str], env: dict[str, str], capture: bool = False) -> str:
    print(f"\n{'=' * 72}\n>>> {title}\n{'=' * 72}")
    res = subprocess.run(cmd, cwd=ROOT, env=env, text=True, capture_output=capture)
    if capture:
        print(res.stdout, end="")
        if res.stderr:
            print(res.stderr, end="", file=sys.stderr)
    if res.returncode != 0:
        raise SystemExit(res.returncode)
    return res.stdout if capture else ""


def _compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _check_or_download_data(env: dict[str, str]) -> None:
    expected = json.loads(EXPECTED_SHA_JSON.read_text(encoding="utf-8"))["sha256"]
    if not DATA_CSV.exists():
        print(f"Data file missing ({DATA_CSV}); downloading via project_b/download.py...")
        _run("0. Download NYC 311 2023 sample", [sys.executable, "project_b/download.py"], env)
    actual = _compute_sha256(DATA_CSV)
    if actual != expected:
        print(
            f"WARNING: SHA-256 mismatch for {DATA_CSV.name}!\n"
            f"  expected: {expected}\n"
            f"  actual:   {actual}\n"
            "  (NYC Open Data source records may have changed since original download.)"
        )
    else:
        print(f"Data SHA-256 verified: {actual}")


def _parse_pytest_summary(output: str) -> dict[str, object]:
    m = re.search(r"(\d+)\s+passed.*?in\s+([\d.]+)s", output)
    if m:
        return {"passed": int(m.group(1)), "duration_s": float(m.group(2))}
    return {"passed": None, "duration_s": None}


def _eval_compiled(module_name: str, fy: str, env: dict[str, str]) -> dict[str, object]:
    code = (
        "import csv, importlib, json; from pathlib import Path; "
        f"mod = importlib.import_module('{module_name}'); "
        "cases = list(csv.DictReader(Path('project_a/tests/cases.csv').open(encoding='utf-8', newline=''))); "
        "p_old = p_both = 0\n"
        "for r in cases:\n"
        "    inp = {\n"
        f"        'financial_year': '{fy}', 'age': int(r['age']),\n"
        "        'parents_age': int(r['parents_age']) if r['parents_age'] else None,\n"
        "        'gross_salary': float(r['gross_salary']), 'basic_plus_da': float(r['basic_plus_da']),\n"
        "        'hra_received': float(r['hra_received']), 'rent_paid': float(r['rent_paid']),\n"
        "        'city': r['city'], 'section_80c': float(r['section_80c']),\n"
        "        'section_80ccd_1b': float(r['section_80ccd_1b']), 'section_80d_self': float(r['section_80d_self']),\n"
        "        'section_80d_parents': float(r['section_80d_parents']), 'home_loan_interest': float(r['home_loan_interest']),\n"
        "    }\n"
        "    res = mod.calculate(inp)\n"
        "    if res['old_tax'] == int(r['expected_old']): p_old += 1\n"
        "    if res['new_tax'] == int(r['expected_new']) and res['old_tax'] == int(r['expected_old']): p_both += 1\n"
        f"print(json.dumps({{'module': '{module_name}', 'fy': '{fy}', 'total': len(cases), 'old_tax_passed': p_old, 'both_passed': p_both}}))"
    )
    out = _run(f"Project A compiled check: {module_name}", [sys.executable, "-c", code], env, capture=True)
    return json.loads(out.strip().splitlines()[-1])


def _compute_and_save_costs(run_id: str) -> None:
    rows_out: list[dict[str, object]] = []

    def add_cost_row(component: str, avg_in: float, avg_out: float, n_samples: int) -> None:
        per_1k = (avg_in / 1_000_000 * INPUT_USD_PER_M + avg_out / 1_000_000 * OUTPUT_USD_PER_M) * 1_000
        per_100k = per_1k * 100
        rows_out.append(
            {
                "run_id": run_id,
                "component": component,
                "samples": n_samples,
                "avg_input_tokens": round(avg_in, 2),
                "avg_output_tokens": round(avg_out, 2),
                "input_rate_usd_per_1m": INPUT_USD_PER_M,
                "output_rate_usd_per_1m": OUTPUT_USD_PER_M,
                "cost_per_1k_requests_usd": round(per_1k, 4),
                "cost_per_100k_users_usd": round(per_100k, 2),
            }
        )

    llm_rows = list(csv.DictReader((ROOT / "project_a" / "eval" / "results_llm.csv").open(encoding="utf-8")))
    latest_llm_rid = llm_rows[-1]["run_id"]
    cur_llm = [r for r in llm_rows if r["run_id"] == latest_llm_rid and r["input_tokens"]]
    add_cost_row(
        "project_a_live_llm",
        sum(int(r["input_tokens"]) for r in cur_llm) / len(cur_llm),
        sum(int(r["output_tokens"]) for r in cur_llm) / len(cur_llm),
        len(cur_llm),
    )

    parser_rows = list(csv.DictReader((ROOT / "project_a" / "eval" / "results_parser.csv").open(encoding="utf-8")))
    v3_rows = [r for r in parser_rows if r.get("run") == "v3_salary_period" and r["input_tokens"]]
    latest_p_rid = v3_rows[-1]["run_id"]
    cur_p = [r for r in v3_rows if r["run_id"] == latest_p_rid]
    add_cost_row(
        "project_a_parser_v3",
        sum(int(r["input_tokens"]) for r in cur_p) / len(cur_p),
        sum(int(r["output_tokens"]) for r in cur_p) / len(cur_p),
        len(cur_p),
    )

    add_cost_row("project_a_rules_engine", 0.0, 0.0, 0)
    add_cost_row("project_a_compiled_runtime", 0.0, 0.0, 0)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    cost_path = RESULTS_DIR / "costs.csv"
    existing: list[dict[str, object]] = []
    if cost_path.exists():
        with cost_path.open("r", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                existing.append(r)
    with cost_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
        w.writeheader()
        w.writerows(existing + rows_out)
    print(f"\nSaved cost estimates to {cost_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Reproduce Project A & Project B results.")
    parser.add_argument("--live", action="store_true", help="Allow live Gemini API calls when cache is missing.")
    args = parser.parse_args()

    run_id = os.getenv("RUN_ID") or time.strftime("%Y%m%d_%H%M%S")
    env = dict(os.environ)
    env["RUN_ID"] = run_id
    env["REPLAY_ONLY"] = "0" if args.live else "1"
    if LIVE_CALLS_LOG.exists():
        LIVE_CALLS_LOG.unlink()
    env["LIVE_CALLS_LOG"] = str(LIVE_CALLS_LOG)

    py = sys.executable
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    _check_or_download_data(env)

    # 1. Project A pytest & compiled checks
    out_a = _run("1. Project A pytest", [py, "-m", "pytest", "project_a/tests", "-q"], env, capture=True)
    compiled_stats = [
        _eval_compiled("project_a.compiled.generated_v1", "2024-25", env),
        _eval_compiled("project_a.compiled.reviewed_v2", "2024-25", env),
        _eval_compiled("project_a.compiled.generated_fy2025_26_v1", "2025-26", env),
        _eval_compiled("project_a.compiled.reviewed_fy2025_26_v2", "2025-26", env),
    ]
    (RESULTS_DIR / "compiled_counts.json").write_text(
        json.dumps({"run_id": run_id, "results": compiled_stats}, indent=2), encoding="utf-8"
    )

    # 2. Project A evals (replayed from replay/ unless --live)
    _run("2. Project A live LLM eval (A1-A5 + D1)", [py, "-m", "project_a.eval.run_llm"], env)
    _run("3. Project A 10x determinism benchmark", [py, "-m", "project_a.eval.determinism"], env)
    _run("4. Project A NL parser 52-row eval", [py, "-m", "project_a.eval.run_parser"], env)

    # 3. Project B pytest & pipeline
    out_b = _run("5. Project B pytest", [py, "-m", "pytest", "project_b/tests", "-q"], env, capture=True)
    _run("6. Project B dataset coverage check", [py, "project_b/download.py"], env)
    _run("7. Project B data quality profile", [py, "-m", "project_b.profile"], env)
    _run("8. Project B clean & batch split", [py, "-m", "project_b.clean"], env)
    _run("9. Project B baseline detector eval (rules + statistical)", [py, "-m", "project_b.evaluate"], env)
    _run("10. Project B LLM batch & row eval", [py, "-m", "project_b.detectors.llm_review"], env)
    _run("11. Project B hybrid pipeline eval", [py, "-m", "project_b.pipeline"], env)

    pytest_counts = {
        "run_id": run_id,
        "project_a": _parse_pytest_summary(out_a),
        "project_b": _parse_pytest_summary(out_b),
    }
    (RESULTS_DIR / "pytest_counts.json").write_text(json.dumps(pytest_counts, indent=2), encoding="utf-8")
    _compute_and_save_costs(run_id)

    live_calls = len(LIVE_CALLS_LOG.read_text(encoding="utf-8").splitlines()) if LIVE_CALLS_LOG.exists() else 0
    if live_calls == 0:
        print("\nReplay mode: no live API calls")
    else:
        print(f"\nLive mode: {live_calls} live API call(s) made")

    print(f"All Project A & Project B results reproduced under run_id={run_id}.")


if __name__ == "__main__":
    main()
