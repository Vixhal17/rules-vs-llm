from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

import yaml

RULES_DIR = Path(__file__).resolve().parent.parent / "rules"


@dataclass
class TaxInput:
    financial_year: str
    age: int
    gross_salary: float
    parents_age: int | None = None
    basic_plus_da: float = 0.0
    hra_received: float = 0.0
    rent_paid: float = 0.0
    city: str = ""
    section_80c: float = 0.0
    section_80ccd_1b: float = 0.0
    section_80d_self: float = 0.0
    section_80d_parents: float = 0.0
    home_loan_interest: float = 0.0


@dataclass
class TraceStep:
    step: str
    amount: float
    source: str


@dataclass
class RegimeResult:
    regime: str
    total_income: int
    tax: int
    trace: list[TraceStep] = field(default_factory=list)


@dataclass
class TaxResult:
    financial_year: str
    new_tax: int
    old_tax: int
    recommended_regime: str
    new_regime: RegimeResult
    old_regime: RegimeResult


def load_rules(financial_year: str) -> dict[str, Any]:
    filename = f"fy{financial_year.replace('-', '_')}.yaml"
    rules_path = RULES_DIR / filename
    if not rules_path.exists():
        raise FileNotFoundError(f"Rules file not found for financial year {financial_year}: {rules_path}")
    with rules_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _validate_inputs(data: TaxInput) -> None:
    if data.age < 0:
        raise ValueError(f"age cannot be negative (got {data.age})")
    if data.parents_age is not None and data.parents_age < 0:
        raise ValueError(f"parents_age cannot be negative (got {data.parents_age})")

    numeric_fields = {
        "gross_salary": data.gross_salary,
        "basic_plus_da": data.basic_plus_da,
        "hra_received": data.hra_received,
        "rent_paid": data.rent_paid,
        "section_80c": data.section_80c,
        "section_80ccd_1b": data.section_80ccd_1b,
        "section_80d_self": data.section_80d_self,
        "section_80d_parents": data.section_80d_parents,
        "home_loan_interest": data.home_loan_interest,
    }
    for name, value in numeric_fields.items():
        if value < 0:
            raise ValueError(f"{name} cannot be negative (got {value})")


def _round_to_multiple(amount: float, multiple: int) -> int:
    if multiple <= 0:
        return int(Decimal(str(amount)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    d_amount = Decimal(str(amount))
    d_multiple = Decimal(str(multiple))
    rounded = (d_amount / d_multiple).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * d_multiple
    return int(rounded)


def _get_old_regime_slabs(regime_rules: dict[str, Any], age: int) -> tuple[list[dict[str, Any]], float, str]:
    nil_band_rules = regime_rules["nil_band_by_age"]
    matched_limit = None
    matched_source = ""
    for band in nil_band_rules.values():
        min_age = band["min_age"]["value"]
        max_age = band["max_age"]["value"]
        if age >= min_age and (max_age is None or age <= max_age):
            matched_limit = float(band["limit"]["value"])
            matched_source = band["limit"]["source"]
            break

    if matched_limit is None:
        raise ValueError(f"No age nil-band rule matched age {age}")

    adjusted: list[dict[str, Any]] = []
    for slab in regime_rules["slabs"]:
        lower = float(slab["from"]["value"])
        upper_raw = slab["to"]["value"]
        upper = None if upper_raw is None else float(upper_raw)
        rate = float(slab["rate"]["value"])
        source = slab["rate"]["source"]
        if upper is not None and upper <= matched_limit:
            adjusted.append({"from": lower, "to": upper, "rate": 0.0, "source": matched_source})
        elif lower < matched_limit:
            adjusted.append({"from": lower, "to": matched_limit, "rate": 0.0, "source": matched_source})
            adjusted.append({"from": matched_limit, "to": upper, "rate": rate, "source": source})
        else:
            adjusted.append({"from": lower, "to": upper, "rate": rate, "source": source})

    return adjusted, matched_limit, matched_source


def _get_new_regime_slabs(regime_rules: dict[str, Any]) -> list[dict[str, Any]]:
    slabs: list[dict[str, Any]] = []
    for slab in regime_rules["slabs"]:
        upper_raw = slab["to"]["value"]
        slabs.append(
            {
                "from": float(slab["from"]["value"]),
                "to": None if upper_raw is None else float(upper_raw),
                "rate": float(slab["rate"]["value"]),
                "source": slab["rate"]["source"],
            }
        )
    return slabs


def _compute_slab_tax(income: float, slabs: list[dict[str, Any]]) -> float:
    tax = 0.0
    for slab in slabs:
        lower = slab["from"]
        upper = slab["to"]
        rate = slab["rate"]
        if income <= lower:
            break
        taxable_in_slab = income - lower if upper is None else min(income, upper) - lower
        if taxable_in_slab > 0:
            tax += taxable_in_slab * rate
    return tax


def _get_surcharge_rate(
    income: float, surcharge_slabs: list[dict[str, Any]], cap: float
) -> tuple[float, float | None, str]:
    applicable_rate = 0.0
    matched_threshold: float | None = None
    matched_source = surcharge_slabs[0]["rate"]["source"] if surcharge_slabs else ""

    for slab in surcharge_slabs:
        threshold = float(slab["above"]["value"])
        if income > threshold:
            applicable_rate = min(float(slab["rate"]["value"]), cap)
            matched_threshold = threshold
            matched_source = slab["rate"]["source"]

    return applicable_rate, matched_threshold, matched_source


def _compute_hra_exemption(data: TaxInput, hra_rules: dict[str, Any]) -> float:
    if data.hra_received <= 0:
        return 0.0
    actual_hra = data.hra_received
    rent_pct = float(hra_rules["rent_minus_percent_of_basic_plus_da"]["value"])
    rent_minus_pct = max(0.0, data.rent_paid - rent_pct * data.basic_plus_da)

    metro_cities = {c.strip().lower() for c in hra_rules["metro_cities"]["value"]}
    is_metro = data.city.strip().lower() in metro_cities
    city_pct = (
        float(hra_rules["metro_percent_of_basic_plus_da"]["value"])
        if is_metro
        else float(hra_rules["non_metro_percent_of_basic_plus_da"]["value"])
    )
    city_limit = city_pct * data.basic_plus_da
    return min(actual_hra, rent_minus_pct, city_limit)


def _compute_regime(
    data: TaxInput, rules: dict[str, Any], regime_name: str
) -> RegimeResult:
    regime_rules = rules["regimes"][regime_name]
    surcharge_rules = rules["surcharge"]
    cess_rules = rules["cess"]
    rounding_rules = rules["rounding"]
    trace: list[TraceStep] = []

    # Step 1: Standard deduction
    std_ded_max = float(regime_rules["standard_deduction"]["value"])
    std_ded_source = regime_rules["standard_deduction"]["source"]
    std_ded = min(data.gross_salary, std_ded_max)
    income = data.gross_salary - std_ded
    trace.append(TraceStep(step="standard_deduction", amount=std_ded, source=std_ded_source))

    # Step 2: Exemptions and deductions (old regime only)
    if regime_name == "old":
        ded_rules = rules["old_regime_only_deductions_and_exemptions"]
        senior_age = int(regime_rules["nil_band_by_age"]["senior_60_to_79"]["min_age"]["value"])

        hra_rules = ded_rules["hra_exemption"]
        hra_exemption = _compute_hra_exemption(data, hra_rules)
        income -= hra_exemption
        trace.append(TraceStep(step="hra_exemption", amount=hra_exemption, source=hra_rules["rule"]["source"]))

        sec_80c_limit = float(ded_rules["section_80c"]["limit"]["value"])
        sec_80c = min(data.section_80c, sec_80c_limit)
        income -= sec_80c
        trace.append(TraceStep(step="section_80c", amount=sec_80c, source=ded_rules["section_80c"]["limit"]["source"]))

        sec_80ccd_limit = float(ded_rules["section_80ccd_1b"]["limit"]["value"])
        sec_80ccd = min(data.section_80ccd_1b, sec_80ccd_limit)
        income -= sec_80ccd
        trace.append(
            TraceStep(
                step="section_80ccd_1b",
                amount=sec_80ccd,
                source=ded_rules["section_80ccd_1b"]["limit"]["source"],
            )
        )

        self_80d_rules = ded_rules["section_80d"]["self_and_family"]
        if data.age >= senior_age:
            self_80d_limit = float(self_80d_rules["senior_limit"]["value"])
            self_80d_source = self_80d_rules["senior_limit"]["source"]
        else:
            self_80d_limit = float(self_80d_rules["non_senior_limit"]["value"])
            self_80d_source = self_80d_rules["non_senior_limit"]["source"]
        sec_80d_self = min(data.section_80d_self, self_80d_limit)
        income -= sec_80d_self
        trace.append(TraceStep(step="section_80d_self", amount=sec_80d_self, source=self_80d_source))

        parents_80d_rules = ded_rules["section_80d"]["parents"]
        parents_are_senior = data.parents_age is not None and data.parents_age >= senior_age
        if parents_are_senior:
            parents_80d_limit = float(parents_80d_rules["senior_limit"]["value"])
            parents_80d_source = parents_80d_rules["senior_limit"]["source"]
        else:
            parents_80d_limit = float(parents_80d_rules["non_senior_limit"]["value"])
            parents_80d_source = parents_80d_rules["non_senior_limit"]["source"]
        sec_80d_parents = min(data.section_80d_parents, parents_80d_limit)
        income -= sec_80d_parents
        trace.append(TraceStep(step="section_80d_parents", amount=sec_80d_parents, source=parents_80d_source))

        hl_limit = float(ded_rules["self_occupied_home_loan_interest"]["limit"]["value"])
        hl_source = ded_rules["self_occupied_home_loan_interest"]["limit"]["source"]
        home_loan = min(data.home_loan_interest, hl_limit)
        income -= home_loan
        trace.append(TraceStep(step="home_loan_interest", amount=home_loan, source=hl_source))

    income = max(0.0, income)

    # Step 3: Round total income
    income_round_multiple = int(rounding_rules["total_income_nearest_multiple"]["value"])
    income_round_source = rounding_rules["total_income_nearest_multiple"]["source"]
    total_income = _round_to_multiple(income, income_round_multiple)
    trace.append(TraceStep(step="rounded_total_income", amount=float(total_income), source=income_round_source))

    # Step 4: Slab tax
    if regime_name == "old":
        slabs, _, _ = _get_old_regime_slabs(regime_rules, data.age)
        slab_source = regime_rules["slabs"][0]["rate"]["source"]
    else:
        slabs = _get_new_regime_slabs(regime_rules)
        slab_source = regime_rules["slabs"][0]["rate"]["source"]
    slab_tax = _compute_slab_tax(float(total_income), slabs)
    trace.append(TraceStep(step="slab_tax", amount=slab_tax, source=slab_source))

    # Step 5: 87A rebate with marginal relief where it applies
    rebate_rules = regime_rules["rebate"]
    rebate_max_income = float(rebate_rules["max_income"]["value"])
    rebate_max_amount = float(rebate_rules["max_amount"]["value"])
    rebate_has_mr = bool(rebate_rules["marginal_relief"]["value"])

    rebate = 0.0
    rebate_source = rebate_rules["max_amount"]["source"]
    if total_income <= rebate_max_income:
        rebate = min(slab_tax, rebate_max_amount)
    elif rebate_has_mr:
        excess_income = float(total_income) - rebate_max_income
        if slab_tax > excess_income:
            rebate = slab_tax - excess_income
            rebate_source = rebate_rules["marginal_relief"]["source"]

    tax_after_rebate = max(0.0, slab_tax - rebate)
    trace.append(TraceStep(step="rebate_87a", amount=rebate, source=rebate_source))

    # Step 6: Surcharge with marginal relief
    surcharge_slabs = surcharge_rules["slabs"]
    surcharge_cap = float(regime_rules["surcharge_cap"]["value"])
    surcharge_has_mr = bool(surcharge_rules["marginal_relief"]["value"])
    rate, threshold, surcharge_source = _get_surcharge_rate(float(total_income), surcharge_slabs, surcharge_cap)
    raw_surcharge = tax_after_rebate * rate
    surcharge = raw_surcharge

    if surcharge_has_mr and threshold is not None:
        tax_at_threshold = _compute_slab_tax(threshold, slabs)
        prev_rate, _, _ = _get_surcharge_rate(threshold, surcharge_slabs, surcharge_cap)
        tax_plus_surcharge_at_threshold = tax_at_threshold * (1.0 + prev_rate)
        max_payable = tax_plus_surcharge_at_threshold + (float(total_income) - threshold)
        if tax_after_rebate + raw_surcharge > max_payable:
            surcharge = max(0.0, max_payable - tax_after_rebate)
            surcharge_source = surcharge_rules["marginal_relief"]["source"]

    tax_with_surcharge = tax_after_rebate + surcharge
    trace.append(TraceStep(step="surcharge", amount=surcharge, source=surcharge_source))

    # Step 7: Cess
    cess_rate = float(cess_rules["rate"]["value"])
    cess_source = cess_rules["rate"]["source"]
    cess = tax_with_surcharge * cess_rate
    tax_before_rounding = tax_with_surcharge + cess
    trace.append(TraceStep(step="cess", amount=cess, source=cess_source))

    # Step 8: Final rounding
    tax_round_multiple = int(rounding_rules["final_tax_nearest_multiple"]["value"])
    tax_round_source = rounding_rules["final_tax_nearest_multiple"]["source"]
    final_tax = _round_to_multiple(tax_before_rounding, tax_round_multiple)
    trace.append(TraceStep(step="final_tax", amount=float(final_tax), source=tax_round_source))

    return RegimeResult(regime=regime_name, total_income=total_income, tax=final_tax, trace=trace)


def calculate_tax(
    financial_year: str,
    age: int,
    gross_salary: float,
    parents_age: int | None = None,
    basic_plus_da: float = 0.0,
    hra_received: float = 0.0,
    rent_paid: float = 0.0,
    city: str = "",
    section_80c: float = 0.0,
    section_80ccd_1b: float = 0.0,
    section_80d_self: float = 0.0,
    section_80d_parents: float = 0.0,
    home_loan_interest: float = 0.0,
) -> TaxResult:
    data = TaxInput(
        financial_year=financial_year,
        age=age,
        parents_age=parents_age,
        gross_salary=gross_salary,
        basic_plus_da=basic_plus_da,
        hra_received=hra_received,
        rent_paid=rent_paid,
        city=city,
        section_80c=section_80c,
        section_80ccd_1b=section_80ccd_1b,
        section_80d_self=section_80d_self,
        section_80d_parents=section_80d_parents,
        home_loan_interest=home_loan_interest,
    )
    _validate_inputs(data)
    rules = load_rules(financial_year)

    new_result = _compute_regime(data, rules, "new")
    old_result = _compute_regime(data, rules, "old")
    recommended = "new" if new_result.tax <= old_result.tax else "old"

    return TaxResult(
        financial_year=financial_year,
        new_tax=new_result.tax,
        old_tax=old_result.tax,
        recommended_regime=recommended,
        new_regime=new_result,
        old_regime=old_result,
    )
