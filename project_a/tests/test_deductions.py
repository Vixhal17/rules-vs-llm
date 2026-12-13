from __future__ import annotations

from project_a.engine.calculator import calculate_tax


def _trace_map(trace) -> dict[str, float]:
    return {step.step: step.amount for step in trace}


def test_deductions_d1() -> None:
    result = calculate_tax(
        financial_year="2024-25",
        age=30,
        parents_age=65,
        city="Delhi",
        gross_salary=1500000,
        basic_plus_da=600000,
        hra_received=240000,
        rent_paid=300000,
        section_80c=200000,
        section_80ccd_1b=50000,
        section_80d_self=30000,
        section_80d_parents=60000,
        home_loan_interest=250000,
    )

    old_trace = _trace_map(result.old_regime.trace)
    assert old_trace["standard_deduction"] == 50000
    assert old_trace["hra_exemption"] == 240000
    assert old_trace["section_80c"] == 150000
    assert old_trace["section_80ccd_1b"] == 50000
    assert old_trace["section_80d_self"] == 25000
    assert old_trace["section_80d_parents"] == 50000
    assert old_trace["home_loan_interest"] == 200000

    assert result.old_regime.total_income == 735000
    assert result.old_tax == 61880
    assert result.new_regime.total_income == 1425000
    assert result.new_tax == 130000
    assert result.recommended_regime == "old"
