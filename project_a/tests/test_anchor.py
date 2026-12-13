from __future__ import annotations

import csv
from pathlib import Path

import pytest

from project_a.engine.calculator import calculate_tax

ANCHOR_CSV = Path(__file__).resolve().parent / "anchor_cases.csv"


def _load_anchor_cases() -> list[dict[str, str]]:
    with ANCHOR_CSV.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("case", _load_anchor_cases(), ids=lambda c: c["id"])
def test_anchor_case(case: dict[str, str]) -> None:
    result = calculate_tax(
        financial_year=case["financial_year"],
        age=int(case["age"]),
        gross_salary=float(case["gross_salary"]),
    )
    expected_new = int(case["expected_new"])
    expected_old = int(case["expected_old"])

    assert result.new_tax == expected_new, (
        f"{case['id']} ({case['what_it_tests']}): new tax got {result.new_tax}, expected {expected_new}"
    )
    assert result.old_tax == expected_old, (
        f"{case['id']} ({case['what_it_tests']}): old tax got {result.old_tax}, expected {expected_old}"
    )
