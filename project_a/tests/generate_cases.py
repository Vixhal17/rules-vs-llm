"""Independent test case generator for FY 2024-25 (AY 2025-26) Indian income tax.

Does NOT import or read anything from project_a/engine/ or project_a/rules/.
All statutory numbers below are transcribed independently from the Income-tax Act, 1961
and Finance (No. 2) Act, 2024.
"""

from __future__ import annotations

import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

# --- Independent FY 2024-25 statutory constants ---
FINANCIAL_YEAR = "2024-25"

# New regime (Section 115BAC(1A), as amended by Finance (No. 2) Act, 2024)
NEW_STANDARD_DEDUCTION = 75_000
NEW_SLABS = [
    (0, 300_000, 0.00),
    (300_000, 700_000, 0.05),
    (700_000, 1_000_000, 0.10),
    (1_000_000, 1_200_000, 0.15),
    (1_200_000, 1_500_000, 0.20),
    (1_500_000, None, 0.30),
]
NEW_REBATE_LIMIT = 700_000
NEW_REBATE_MAX = 25_000
NEW_SURCHARGE_CAP = 0.25

# Old regime (Finance (No. 2) Act, 2024, First Schedule, Part I, Paragraph A)
OLD_STANDARD_DEDUCTION = 50_000
OLD_REBATE_LIMIT = 500_000
OLD_REBATE_MAX = 12_500
OLD_SURCHARGE_CAP = 0.37

# Surcharge & Health and Education Cess
SURCHARGE_SLABS = [
    (5_000_000, 0.10),
    (10_000_000, 0.15),
    (20_000_000, 0.25),
    (50_000_000, 0.37),
]
CESS_RATE = 0.04

# Old-regime-only deduction/exemption caps
CAP_80C = 150_000
CAP_80CCD_1B = 50_000
SENIOR_AGE = 60
SUPER_SENIOR_AGE = 80
CAP_80D_NON_SENIOR = 25_000
CAP_80D_SENIOR = 50_000
CAP_HOME_LOAN_INTEREST = 200_000
HRA_METRO_CITIES = {"delhi", "mumbai", "kolkata", "chennai"}
HRA_RENT_DEDUCTION_PCT = 0.10
HRA_METRO_PCT = 0.50
HRA_NON_METRO_PCT = 0.40

# Rounding multiples (Sections 288A & 288B)
ROUND_MULTIPLE = 10


def round_to_10(amount: float) -> int:
    d = Decimal(str(amount))
    m = Decimal(str(ROUND_MULTIPLE))
    return int((d / m).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * m)


def old_slabs_for_age(age: int) -> list[tuple[int, int | None, float]]:
    if age >= SUPER_SENIOR_AGE:
        return [
            (0, 500_000, 0.00),
            (500_000, 1_000_000, 0.20),
            (1_000_000, None, 0.30),
        ]
    if age >= SENIOR_AGE:
        return [
            (0, 300_000, 0.00),
            (300_000, 500_000, 0.05),
            (500_000, 1_000_000, 0.20),
            (1_000_000, None, 0.30),
        ]
    return [
        (0, 250_000, 0.00),
        (250_000, 500_000, 0.05),
        (500_000, 1_000_000, 0.20),
        (1_000_000, None, 0.30),
    ]


def compute_slab_tax(income: float, slabs: list[tuple[int, int | None, float]]) -> float:
    total = 0.0
    for low, high, rate in slabs:
        if income <= low:
            break
        span = (income - low) if high is None else (min(income, high) - low)
        if span > 0:
            total += span * rate
    return total


def surcharge_for_income(income: float, cap: float) -> tuple[float, float | None]:
    rate = 0.0
    threshold = None
    for t, r in SURCHARGE_SLABS:
        if income > t:
            rate = min(r, cap)
            threshold = float(t)
    return rate, threshold


def compute_tax_independent(
    *,
    age: int,
    parents_age: int | None,
    gross_salary: float,
    basic_plus_da: float,
    hra_received: float,
    rent_paid: float,
    city: str,
    section_80c: float,
    section_80ccd_1b: float,
    section_80d_self: float,
    section_80d_parents: float,
    home_loan_interest: float,
) -> tuple[int, int]:
    # --- NEW REGIME ---
    new_income = max(0.0, gross_salary - min(gross_salary, NEW_STANDARD_DEDUCTION))
    new_taxable = round_to_10(new_income)
    new_slab_tax = compute_slab_tax(new_taxable, NEW_SLABS)

    if new_taxable <= NEW_REBATE_LIMIT:
        new_rebate = min(new_slab_tax, NEW_REBATE_MAX)
    else:
        excess = new_taxable - NEW_REBATE_LIMIT
        new_rebate = max(0.0, new_slab_tax - excess) if new_slab_tax > excess else 0.0

    new_after_rebate = max(0.0, new_slab_tax - new_rebate)
    new_s_rate, new_s_threshold = surcharge_for_income(new_taxable, NEW_SURCHARGE_CAP)
    new_surcharge = new_after_rebate * new_s_rate
    if new_s_threshold is not None:
        base_at_t = compute_slab_tax(new_s_threshold, NEW_SLABS)
        prev_r, _ = surcharge_for_income(new_s_threshold, NEW_SURCHARGE_CAP)
        max_total = base_at_t * (1.0 + prev_r) + (new_taxable - new_s_threshold)
        if new_after_rebate + new_surcharge > max_total:
            new_surcharge = max(0.0, max_total - new_after_rebate)

    new_final = round_to_10((new_after_rebate + new_surcharge) * (1.0 + CESS_RATE))

    # --- OLD REGIME ---
    hra_exempt = 0.0
    if hra_received > 0:
        pct = HRA_METRO_PCT if city.strip().lower() in HRA_METRO_CITIES else HRA_NON_METRO_PCT
        hra_exempt = min(
            hra_received,
            max(0.0, rent_paid - HRA_RENT_DEDUCTION_PCT * basic_plus_da),
            pct * basic_plus_da,
        )

    cap_self_80d = CAP_80D_SENIOR if age >= SENIOR_AGE else CAP_80D_NON_SENIOR
    cap_parents_80d = (
        CAP_80D_SENIOR if (parents_age is not None and parents_age >= SENIOR_AGE) else CAP_80D_NON_SENIOR
    )

    old_deductions = (
        min(gross_salary, OLD_STANDARD_DEDUCTION)
        + hra_exempt
        + min(section_80c, CAP_80C)
        + min(section_80ccd_1b, CAP_80CCD_1B)
        + min(section_80d_self, cap_self_80d)
        + min(section_80d_parents, cap_parents_80d)
        + min(home_loan_interest, CAP_HOME_LOAN_INTEREST)
    )
    old_income = max(0.0, gross_salary - old_deductions)
    old_taxable = round_to_10(old_income)
    o_slabs = old_slabs_for_age(age)
    old_slab_tax = compute_slab_tax(old_taxable, o_slabs)

    old_rebate = min(old_slab_tax, OLD_REBATE_MAX) if old_taxable <= OLD_REBATE_LIMIT else 0.0
    old_after_rebate = max(0.0, old_slab_tax - old_rebate)

    old_s_rate, old_s_threshold = surcharge_for_income(old_taxable, OLD_SURCHARGE_CAP)
    old_surcharge = old_after_rebate * old_s_rate
    if old_s_threshold is not None:
        base_at_t = compute_slab_tax(old_s_threshold, o_slabs)
        prev_r, _ = surcharge_for_income(old_s_threshold, OLD_SURCHARGE_CAP)
        max_total = base_at_t * (1.0 + prev_r) + (old_taxable - old_s_threshold)
        if old_after_rebate + old_surcharge > max_total:
            old_surcharge = max(0.0, max_total - old_after_rebate)

    old_final = round_to_10((old_after_rebate + old_surcharge) * (1.0 + CESS_RATE))
    return new_final, old_final


def build_cases() -> list[dict[str, object]]:
    cases: list[dict[str, object]] = []

    def add(
        what: str,
        *,
        age: int = 30,
        parents_age: int | None = None,
        gross_salary: int,
        basic_plus_da: int = 0,
        hra_received: int = 0,
        rent_paid: int = 0,
        city: str = "",
        section_80c: int = 0,
        section_80ccd_1b: int = 0,
        section_80d_self: int = 0,
        section_80d_parents: int = 0,
        home_loan_interest: int = 0,
    ) -> None:
        exp_new, exp_old = compute_tax_independent(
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
        cases.append(
            {
                "id": f"C{len(cases) + 1:03d}",
                "financial_year": FINANCIAL_YEAR,
                "age": age,
                "parents_age": "" if parents_age is None else parents_age,
                "gross_salary": gross_salary,
                "basic_plus_da": basic_plus_da,
                "hra_received": hra_received,
                "rent_paid": rent_paid,
                "city": city,
                "section_80c": section_80c,
                "section_80ccd_1b": section_80ccd_1b,
                "section_80d_self": section_80d_self,
                "section_80d_parents": section_80d_parents,
                "home_loan_interest": home_loan_interest,
                "expected_new": exp_new,
                "expected_old": exp_old,
                "what_it_tests": what,
            }
        )

    # 1. New regime slab boundaries (taxable income = gross - 75,000)
    for boundary in (300_000, 700_000, 1_000_000, 1_200_000, 1_500_000):
        for offset in (-10, 0, 10):
            target = boundary + offset
            add(f"new slab boundary {boundary} offset {offset:+d}", gross_salary=target + NEW_STANDARD_DEDUCTION)

    # 2. Old regime slab boundaries for ages 30, 60, 80 (taxable income = gross - 50,000)
    for age, boundaries in (
        (30, (250_000, 500_000, 1_000_000)),
        (60, (300_000, 500_000, 1_000_000)),
        (80, (500_000, 1_000_000)),
    ):
        for boundary in boundaries:
            for offset in (-10, 0, 10):
                target = boundary + offset
                add(
                    f"old slab boundary {boundary} age {age} offset {offset:+d}",
                    age=age,
                    gross_salary=target + OLD_STANDARD_DEDUCTION,
                )

    # 3. Old regime rebate 87A limit 500,000 across ages 30, 60, 79, 80
    for age in (30, 60, 79, 80):
        for target in (499_900, 499_990, 500_000, 500_010, 500_100, 501_000):
            add(
                f"old rebate 500000 age {age} taxable {target}",
                age=age,
                gross_salary=target + OLD_STANDARD_DEDUCTION,
            )

    # 4. New regime rebate 87A limit 700,000 and marginal relief zone
    for target in (
        699_900,
        699_990,
        700_000,
        700_010,
        700_100,
        701_000,
        705_000,
        710_000,
        715_000,
        720_000,
        725_000,
        727_770,
        727_780,
        727_790,
        730_000,
    ):
        add(f"new rebate/marginal relief taxable {target}", gross_salary=target + NEW_STANDARD_DEDUCTION)

    # 5. Surcharge boundaries (50L, 1Cr, 2Cr, 5Cr) & marginal relief — new regime taxable basis
    for boundary in (5_000_000, 10_000_000, 20_000_000, 50_000_000):
        for offset in (-10, 0, 10, 1_000, 10_000, 100_000):
            target = boundary + offset
            add(
                f"surcharge new-basis {boundary} offset {offset:+d}",
                gross_salary=target + NEW_STANDARD_DEDUCTION,
            )

    # 6. Surcharge boundaries — old regime taxable basis
    for boundary in (5_000_000, 10_000_000, 20_000_000, 50_000_000):
        for offset in (-10, 0, 10, 1_000, 10_000, 100_000):
            target = boundary + offset
            add(
                f"surcharge old-basis {boundary} offset {offset:+d}",
                gross_salary=target + OLD_STANDARD_DEDUCTION,
            )

    # 7. Surcharge with senior / super-senior ages
    for age in (65, 85):
        for boundary in (5_000_000, 10_000_000, 20_000_000, 50_000_000):
            add(
                f"surcharge {boundary} age {age} +1000",
                age=age,
                gross_salary=boundary + 1_000 + OLD_STANDARD_DEDUCTION,
            )

    # 8. Age transitions 59, 60, 79, 80
    for age in (59, 60, 79, 80):
        for target in (250_000, 300_000, 450_000, 500_000, 700_000, 1_200_000):
            add(
                f"age transition age {age} old-taxable {target}",
                age=age,
                gross_salary=target + OLD_STANDARD_DEDUCTION,
            )

    # 9. Section 80C cap (150,000)
    for salary in (800_000, 1_200_000):
        for val in (0, 149_990, 150_000, 150_010, 200_000):
            add(f"80C={val} gross={salary}", gross_salary=salary, section_80c=val)

    # 10. Section 80CCD(1B) cap (50,000)
    for salary in (800_000, 1_200_000):
        for val in (0, 49_990, 50_000, 50_010, 75_000):
            add(f"80CCD(1B)={val} gross={salary}", gross_salary=salary, section_80ccd_1b=val)

    # 11. Section 80D self (non-senior & senior)
    for age in (30, 59):
        for val in (0, 24_990, 25_000, 25_010, 40_000):
            add(f"80D self non-senior age={age} val={val}", age=age, gross_salary=900_000, section_80d_self=val)
    for age in (60, 80):
        for val in (0, 49_990, 50_000, 50_010, 70_000):
            add(f"80D self senior age={age} val={val}", age=age, gross_salary=900_000, section_80d_self=val)

    # 12. Section 80D parents (non-senior & senior)
    for p_age in (55, 59):
        for val in (0, 24_990, 25_000, 25_010, 40_000):
            add(
                f"80D parents non-senior p_age={p_age} val={val}",
                parents_age=p_age,
                gross_salary=900_000,
                section_80d_parents=val,
            )
    for p_age in (60, 75):
        for val in (0, 49_990, 50_000, 50_010, 70_000):
            add(
                f"80D parents senior p_age={p_age} val={val}",
                parents_age=p_age,
                gross_salary=900_000,
                section_80d_parents=val,
            )

    # 13. Home-loan interest cap (200,000)
    for salary in (900_000, 1_500_000):
        for val in (0, 199_990, 200_000, 200_010, 300_000):
            add(f"home_loan_interest={val} gross={salary}", gross_salary=salary, home_loan_interest=val)

    # 14. HRA exemption: all 3 limits + zero-rent case, metro & non-metro cities
    for city in ("Delhi", "Mumbai", "Kolkata", "Chennai"):
        add(
            f"HRA metro {city} actual lowest",
            gross_salary=1_500_000,
            basic_plus_da=600_000,
            hra_received=150_000,
            rent_paid=300_000,
            city=city,
        )
        add(
            f"HRA metro {city} rent-10pct lowest",
            gross_salary=1_500_000,
            basic_plus_da=600_000,
            hra_received=250_000,
            rent_paid=120_000,
            city=city,
        )
        add(
            f"HRA metro {city} 50pct lowest",
            gross_salary=1_500_000,
            basic_plus_da=400_000,
            hra_received=250_000,
            rent_paid=300_000,
            city=city,
        )
        add(
            f"HRA metro {city} rent below 10pct basic",
            gross_salary=1_500_000,
            basic_plus_da=600_000,
            hra_received=200_000,
            rent_paid=50_000,
            city=city,
        )

    for city in ("Pune", "Bengaluru", "Hyderabad", "Jaipur"):
        add(
            f"HRA non-metro {city} actual lowest",
            gross_salary=1_500_000,
            basic_plus_da=600_000,
            hra_received=150_000,
            rent_paid=300_000,
            city=city,
        )
        add(
            f"HRA non-metro {city} rent-10pct lowest",
            gross_salary=1_500_000,
            basic_plus_da=600_000,
            hra_received=250_000,
            rent_paid=120_000,
            city=city,
        )
        add(
            f"HRA non-metro {city} 40pct lowest",
            gross_salary=1_500_000,
            basic_plus_da=400_000,
            hra_received=250_000,
            rent_paid=300_000,
            city=city,
        )
        add(
            f"HRA non-metro {city} rent below 10pct basic",
            gross_salary=1_500_000,
            basic_plus_da=600_000,
            hra_received=200_000,
            rent_paid=50_000,
            city=city,
        )

    # 15. Rounding edge cases (Sections 288A & 288B)
    for salary in (775_004, 775_005, 775_006, 550_004, 550_005, 1_050_009):
        add(f"rounding gross={salary}", gross_salary=salary)

    # 16. New-regime rebate marginal relief crossover near taxable 722,222
    for salary in (797_220, 797_230, 800_000):
        add(f"new rebate marginal relief crossover gross={salary}", gross_salary=salary)

    return cases


def main() -> None:
    out_path = Path(__file__).resolve().parent / "cases.csv"
    cases = build_cases()
    fieldnames = [
        "id",
        "financial_year",
        "age",
        "parents_age",
        "gross_salary",
        "basic_plus_da",
        "hra_received",
        "rent_paid",
        "city",
        "section_80c",
        "section_80ccd_1b",
        "section_80d_self",
        "section_80d_parents",
        "home_loan_interest",
        "expected_new",
        "expected_old",
        "what_it_tests",
    ]
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cases)
    print(f"Wrote {len(cases)} cases to {out_path}")


if __name__ == "__main__":
    main()
