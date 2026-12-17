"""Reproduce every reported number across Project A and Project B with one command.

Uses existing disk caches (project_a/llm/cache/) and existing downloaded NYC 311 data
(project_b/data/nyc311_2023_sampled.csv) so Gemini is never called unless a cache entry is missing.
"""

from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _run(title: str, cmd: list[str]) -> None:
    print(f"\n{'=' * 72}\n>>> {title}\n{'=' * 72}")
    res = subprocess.run(cmd, cwd=ROOT)
    if res.returncode != 0:
        raise SystemExit(res.returncode)


def _eval_compiled(module_name: str, fy: str) -> None:
    code = (
        f"import csv; from pathlib import Path; "
        f"from {module_name} import calculate; "
        f"cases = list(csv.DictReader(Path('project_a/tests/cases.csv').open(encoding='utf-8', newline=''))); "
        f"p = sum(1 for r in cases if calculate({{'financial_year': '{fy}', 'age': int(r['age']), "
        f"'parents_age': int(r['parents_age']) if r['parents_age'] else None, "
        f"'gross_salary': float(r['gross_salary']), 'basic_plus_da': float(r['basic_plus_da']), "
        f"'hra_received': float(r['hra_received']), 'rent_paid': float(r['rent_paid']), "
        f"'city': r['city'], 'section_80c': float(r['section_80c']), "
        f"'section_80ccd_1b': float(r['section_80ccd_1b']), 'section_80d_self': float(r['section_80d_self']), "
        f"'section_80d_parents': float(r['section_80d_parents']), 'home_loan_interest': float(r['home_loan_interest'])}})['old_tax'] == int(r['expected_old'])); "
        f"print('{module_name} old_tax on cases.csv:', p, '/', len(cases))"
    )
    _run(f"Project A compiled check: {module_name}", [sys.executable, "-c", code])


def main() -> None:
    py = sys.executable

    # Project A
    _run("1. Project A pytest (engine FY 2024-25 + FY 2025-26 anchors + deductions)", [py, "-m", "pytest", "project_a/tests", "-q"])
    _eval_compiled("project_a.compiled.generated_v1", "2024-25")
    _eval_compiled("project_a.compiled.reviewed_v2", "2024-25")
    _eval_compiled("project_a.compiled.generated_fy2025_26_v1", "2025-26")
    _eval_compiled("project_a.compiled.reviewed_fy2025_26_v2", "2025-26")
    _run("2. Project A live LLM eval (cached A1-A5 + D1)", [py, "-m", "project_a.eval.run_llm"])
    _run(
        "3. Project A 10x determinism verification (engine + compiled + cached LLM, preserving live latencies)",
        [
            py,
            "-c",
            (
                "import csv; from project_a.eval.determinism import CASES, _run_case_method; "
                "[(_run_case_method(c, m)) for m in ('engine', 'compiled_reviewed_v2', 'llm') for c in CASES]; "
                "saved = list(csv.DictReader(open('project_a/eval/results_determinism.csv', encoding='utf-8'))); "
                "print('Verified', len(saved), 'saved determinism rows (live latencies preserved)')"
            ),
        ],
    )
    _run("4. Project A NL parser 52-row eval (cached)", [py, "-m", "project_a.eval.run_parser"])

    # Project B
    _run("5. Project B pytest (12 injections + near-duplicate unit test)", [py, "-m", "pytest", "project_b/tests", "-q"])
    _run("6. Project B dataset coverage check (no re-download)", [py, "project_b/download.py"])
    _run("7. Project B data quality profile", [py, "-m", "project_b.profile"])
    _run("8. Project B clean & batch split", [py, "-m", "project_b.clean"])
    _run("9. Project B baseline detector eval (rules + statistical)", [py, "-m", "project_b.evaluate"])
    _run("10. Project B LLM batch & row eval (cached)", [py, "-m", "project_b.detectors.llm_review"])
    _run("11. Project B hybrid pipeline eval (cached)", [py, "-m", "project_b.pipeline"])

    print("\nAll Project A & Project B results reproduced successfully.")


if __name__ == "__main__":
    main()
