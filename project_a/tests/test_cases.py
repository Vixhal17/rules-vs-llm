from __future__ import annotations

import csv
from pathlib import Path

import pytest

from project_a.engine.calculator import calculate_tax

CASES_CSV = Path(__file__).resolve().parent / "cases.csv"


def _load_cases() -> list[dict[str, str]]:
    if not CASES_CSV.exists():
        return []
    with CASES_CSV.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("case", _load_cases(), ids=lambda c: c["id"])
def test_case(case: dict[str, str]) -> None:
    parents_age = int(case["parents_age"]) if case["parents_age"] != "" else None
    result = calculate_tax(
        financial_year=case["financial_year"],
        age=int(case["age"]),
        parents_age=parents_age,
        gross_salary=float(case["gross_salary"]),
        basic_plus_da=float(case["basic_plus_da"]),
        hra_received=float(case["hra_received"]),
        rent_paid=float(case["rent_paid"]),
        city=case["city"],
        section_80c=float(case["section_80c"]),
        section_80ccd_1b=float(case["section_80ccd_1b"]),
        section_80d_self=float(case["section_80d_self"]),
        section_80d_parents=float(case["section_80d_parents"]),
        home_loan_interest=float(case["home_loan_interest"]),
    )
    expected_new = int(case["expected_new"])
    expected_old = int(case["expected_old"])

    assert result.new_tax == expected_new, (
        f"{case['id']} ({case['what_it_tests']}): new tax got {result.new_tax}, expected {expected_new}"
    )
    assert result.old_tax == expected_old, (
        f"{case['id']} ({case['what_it_tests']}): old tax got {result.old_tax}, expected {expected_old}"
    )
