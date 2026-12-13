import math

def round_to_nearest_10(n: int) -> int:
    remainder = n % 10
    if remainder >= 5:
        return n + (10 - remainder)
    else:
        return n - remainder

def calculate(inputs: dict) -> dict:
    age = inputs.get("age", 0)
    parents_age = inputs.get("parents_age")
    gross_salary = inputs.get("gross_salary", 0)
    basic_plus_da = inputs.get("basic_plus_da", 0)
    hra_received = inputs.get("hra_received", 0)
    rent_paid = inputs.get("rent_paid", 0)
    city = inputs.get("city", "")
    sec_80c = inputs.get("section_80c", 0)
    sec_80ccd_1b = inputs.get("section_80ccd_1b", 0)
    sec_80d_self = inputs.get("section_80d_self", 0)
    sec_80d_parents = inputs.get("section_80d_parents", 0)
    home_loan_interest = inputs.get("home_loan_interest", 0)

    # HRA exemption calculation
    hra_exemption = 0
    if rent_paid > 0 and hra_received > 0:
        actual_hra = hra_received
        rent_minus_10_percent = max(0, rent_paid - 0.10 * basic_plus_da)
        city_lower = city.lower()
        if city_lower in ["bombay", "mumbai", "calcutta", "kolcutta", "kolkata", "delhi", "madras", "chennai"]:
            city_fraction = 0.5 * basic_plus_da
        else:
            city_fraction = 0.4 * basic_plus_da
        hra_exemption = min(actual_hra, rent_minus_10_percent, city_fraction)
        hra_exemption = max(0, hra_exemption)

    # Deductions 80C, 80CCD(1B), 80D, 24(b)
    ded_80c = min(sec_80c, 150000)
    ded_80ccd_1b = min(sec_80ccd_1b, 50000)
    self_80d_cap = 50000 if age >= 60 else 25000
    parents_80d_cap = 50000 if (parents_age is not None and parents_age >= 60) else 25000
    ded_80d = min(sec_80d_self, self_80d_cap) + min(sec_80d_parents, parents_80d_cap)
    ded_24b = min(home_loan_interest, 200000)

    # OLD REGIME
    std_ded_old = min(50000, gross_salary)
    net_salary_old = gross_salary - std_ded_old
    salary_income_old = max(0, net_salary_old - hra_exemption)
    # Under old regime, home loan interest can be deducted up to 200,000 against house property / salary
    house_property_old = -min(ded_24b, 200000)
    gross_total_income_old = salary_income_old + house_property_old
    gross_total_income_old = max(0, gross_total_income_old)

    total_deductions_chap_via = min(ded_80c + ded_80ccd_1b + ded_80d, gross_total_income_old)
    net_income_old = max(0, gross_total_income_old - total_deductions_chap_via)
    net_income_old_rounded = round_to_nearest_10(net_income_old)

    # Old regime tax slabs
    if age >= 80:
        # Super senior citizen
        basic_exemption_old = 500000
        if net_income_old_rounded <= 500000:
            tax_old = 0
        elif net_income_old_rounded <= 1000000:
            tax_old = 0.20 * (net_income_old_rounded - 500000)
        else:
            tax_old = 100000 + 0.30 * (net_income_old_rounded - 1000000)
    elif age >= 60:
        # Senior citizen
        basic_exemption_old = 300000
        if net_income_old_rounded <= 300000:
            tax_old = 0
        elif net_income_old_rounded <= 500000:
            tax_old = 0.05 * (net_income_old_rounded - 300000)
        elif net_income_old_rounded <= 1000000:
            tax_old = 10000 + 0.20 * (net_income_old_rounded - 500000)
        else:
            tax_old = 110000 + 0.30 * (net_income_old_rounded - 1000000)
    else:
        # Below 60
        basic_exemption_old = 250000
        if net_income_old_rounded <= 250000:
            tax_old = 0
        elif net_income_old_rounded <= 500000:
            tax_old = 0.05 * (net_income_old_rounded - 250000)
        elif net_income_old_rounded <= 1000000:
            tax_old = 12500 + 0.20 * (net_income_old_rounded - 500000)
        else:
            tax_old = 112500 + 0.30 * (net_income_old_rounded - 1000000)

    # Rebate 87A old regime
    if net_income_old_rounded <= 500000:
        rebate_old = min(tax_old, 12500)
        tax_old = max(0, tax_old - rebate_old)

    # Surcharge old regime
    surcharge_old = 0
    if net_income_old_rounded > 5000000 and net_income_old_rounded <= 10000000:
        surcharge_old = 0.10 * tax_old
    elif net_income_old_rounded > 10000000 and net_income_old_rounded <= 20000000:
        surcharge_old = 0.15 * tax_old
    elif net_income_old_rounded > 20000000 and net_income_old_rounded <= 50000000:
        surcharge_old = 0.25 * tax_old
    elif net_income_old_rounded > 50000000:
        surcharge_old = 0.37 * tax_old

    # Marginal relief old regime
    old_base_10l = 100000 if age >= 80 else (110000 if age >= 60 else 112500)
    if 5000000 < net_income_old_rounded <= 10000000:
        # Tax on 50L
        t_50l = old_base_10l + 0.30 * (5000000 - 1000000)
        max_tax_surcharge = t_50l + (net_income_old_rounded - 5000000)
        actual_tax_surcharge = tax_old + surcharge_old
        if actual_tax_surcharge > max_tax_surcharge:
            surcharge_old = max(0, max_tax_surcharge - tax_old)
    elif 10000000 < net_income_old_rounded <= 20000000:
        t_1c = old_base_10l + 0.30 * (10000000 - 1000000)
        s_1c_base = 0.10 * t_1c
        max_tax_surcharge = (t_1c + s_1c_base) + (net_income_old_rounded - 10000000)
        actual_tax_surcharge = tax_old + surcharge_old
        if actual_tax_surcharge > max_tax_surcharge:
            surcharge_old = max(0, max_tax_surcharge - tax_old)
    elif 20000000 < net_income_old_rounded <= 50000000:
        t_2c = old_base_10l + 0.30 * (20000000 - 1000000)
        s_2c_base = 0.15 * t_2c
        max_tax_surcharge = (t_2c + s_2c_base) + (net_income_old_rounded - 20000000)
        actual_tax_surcharge = tax_old + surcharge_old
        if actual_tax_surcharge > max_tax_surcharge:
            surcharge_old = max(0, max_tax_surcharge - tax_old)
    elif net_income_old_rounded > 50000000:
        t_5c = old_base_10l + 0.30 * (50000000 - 1000000)
        s_5c_base = 0.25 * t_5c
        max_tax_surcharge = (t_5c + s_5c_base) + (net_income_old_rounded - 50000000)
        actual_tax_surcharge = tax_old + surcharge_old
        if actual_tax_surcharge > max_tax_surcharge:
            surcharge_old = max(0, max_tax_surcharge - tax_old)

    tax_plus_surcharge_old = tax_old + surcharge_old
    cess_old = 0.04 * tax_plus_surcharge_old
    total_old_tax = round_to_nearest_10(math.ceil(tax_plus_surcharge_old + cess_old))

    # NEW REGIME
    std_ded_new = min(75000, gross_salary)
    net_income_new = max(0, gross_salary - std_ded_new)
    net_income_new_rounded = round_to_nearest_10(net_income_new)

    # New regime slabs AY 2026-27
    if net_income_new_rounded <= 400000:
        tax_new = 0
    elif net_income_new_rounded <= 800000:
        tax_new = 0.05 * (net_income_new_rounded - 400000)
    elif net_income_new_rounded <= 1200000:
        tax_new = 20000 + 0.10 * (net_income_new_rounded - 800000)
    elif net_income_new_rounded <= 1600000:
        tax_new = 60000 + 0.15 * (net_income_new_rounded - 1200000)
    elif net_income_new_rounded <= 2000000:
        tax_new = 120000 + 0.20 * (net_income_new_rounded - 1600000)
    elif net_income_new_rounded <= 2400000:
        tax_new = 200000 + 0.25 * (net_income_new_rounded - 2000000)
    else:
        tax_new = 300000 + 0.30 * (net_income_new_rounded - 2400000)

    # Rebate 87A new regime
    if net_income_new_rounded <= 1200000:
        rebate_new = min(tax_new, 60000)
        tax_new = max(0, tax_new - rebate_new)
    else:
        # Marginal relief for total income exceeding 12,00,000 under new regime
        excess_income = net_income_new_rounded - 1200000
        if tax_new > excess_income:
            tax_new = excess_income

    # Surcharge new regime
    surcharge_new = 0
    if net_income_new_rounded > 5000000 and net_income_new_rounded <= 10000000:
        surcharge_new = 0.10 * tax_new
    elif net_income_new_rounded > 10000000 and net_income_new_rounded <= 20000000:
        surcharge_new = 0.15 * tax_new
    elif net_income_new_rounded > 20000000:
        surcharge_new = 0.25 * tax_new

    # Marginal relief new regime surcharge
    if 5000000 < net_income_new_rounded <= 10000000:
        # Tax on 50L under new regime
        t_50l_new = 300000 + 0.30 * (5000000 - 2400000)
        max_tax_surcharge = t_50l_new + (net_income_new_rounded - 5000000)
        actual_tax_surcharge = tax_new + surcharge_new
        if actual_tax_surcharge > max_tax_surcharge:
            surcharge_new = max(0, max_tax_surcharge - tax_new)
    elif 10000000 < net_income_new_rounded <= 20000000:
        t_1c_new = 300000 + 0.30 * (10000000 - 2400000)
        s_1c_base_new = 0.10 * t_1c_new
        max_tax_surcharge = (t_1c_new + s_1c_base_new) + (net_income_new_rounded - 10000000)
        actual_tax_surcharge = tax_new + surcharge_new
        if actual_tax_surcharge > max_tax_surcharge:
            surcharge_new = max(0, max_tax_surcharge - tax_new)
    elif net_income_new_rounded > 20000000:
        t_2c_new = 300000 + 0.30 * (20000000 - 2400000)
        s_2c_base_new = 0.15 * t_2c_new
        max_tax_surcharge = (t_2c_new + s_2c_base_new) + (net_income_new_rounded - 20000000)
        actual_tax_surcharge = tax_new + surcharge_new
        if actual_tax_surcharge > max_tax_surcharge:
            surcharge_new = max(0, max_tax_surcharge - tax_new)

    tax_plus_surcharge_new = tax_new + surcharge_new
    cess_new = 0.04 * tax_plus_surcharge_new
    total_new_tax = round_to_nearest_10(math.ceil(tax_plus_surcharge_new + cess_new))

    recommended = "old" if total_old_tax < total_new_tax else "new"

    trace = [
        {"regime": "old", "step": "Gross Salary", "amount": gross_salary, "clause": "Salary"},
        {"regime": "old", "step": "Standard Deduction", "amount": std_ded_old, "clause": "Section 16(ia)"},
        {"regime": "old", "step": "HRA Exemption", "amount": hra_exemption, "clause": "Section 10(13A)"},
        {"regime": "old", "step": "Net Income", "amount": net_income_old_rounded, "clause": "Section 288A"},
        {"regime": "old", "step": "Total Tax Liability", "amount": total_old_tax, "clause": "Section 288B"},
        {"regime": "new", "step": "Gross Salary", "amount": gross_salary, "clause": "Salary"},
        {"regime": "new", "step": "Standard Deduction", "amount": std_ded_new, "clause": "Section 16(ia)"},
        {"regime": "new", "step": "Net Income", "amount": net_income_new_rounded, "clause": "Section 288A"},
        {"regime": "new", "step": "Total Tax Liability", "amount": total_new_tax, "clause": "Section 288B"}
    ]

    return {
        "new_tax": int(total_new_tax),
        "old_tax": int(total_old_tax),
        "recommended_regime": recommended,
        "trace": trace
    }
