from __future__ import annotations

import csv
from pathlib import Path

import pytest

from project_a.engine.calculator import calculate_tax

ANCHOR_CSV = Path(__file__).resolve().parent / "anchor_2025_26.csv"


def _load_anchor_cases() -> list[dict[str, str]]:
    with ANCHOR_CSV.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("case", _load_anchor_cases(), ids=lambda c: c["id"])
def test_anchor_2025_26(case: dict[str, str]) -> None:
    result = calculate_tax(
        financial_year=case["financial_year"],
        age=int(case["age"]),
        gross_salary=float(case["gross_salary"]),
    )
    assert result.new_tax == int(case["expected_new"])
    assert result.old_tax == int(case["expected_old"])


def test_unknown_financial_year_raises() -> None:
    with pytest.raises(FileNotFoundError):
        calculate_tax(financial_year="2099-00", age=30, gross_salary=1000000)
