def round_to_10(val: float) -> int:
    rem = val % 10
    if rem >= 5:
        return int(val + (10 - rem))
    else:
        return int(val - rem)

def calculate_hra_exempt(basic_salary: float, hra_received: float, rent_paid: float, city: str) -> float:
    if rent_paid <= 0 or hra_received <= 0:
        return 0.0
    cond_a = hra_received
    cond_b = max(0.0, rent_paid - 0.10 * basic_salary)
    metro_cities = ["mumbai", "bombay", "kolcutta", "calcutta", "delhi", "madras", "chennai"]
    if city and city.lower() in metro_cities:
        cond_c = 0.50 * basic_salary
    else:
        cond_c = 0.40 * basic_salary
    return min(cond_a, cond_b, cond_c)

def calculate_old_income_tax(taxable_income: float, age: int) -> float:
    if taxable_income <= 0:
        return 0.0
    if age >= 80:
        slabs = [(500000, 0.0), (1000000, 0.20), (float('inf'), 0.30)]
    elif age >= 60:
        slabs = [(300000, 0.0), (500000, 0.05), (1000000, 0.20), (float('inf'), 0.30)]
    else:
        slabs = [(250000, 0.0), (500000, 0.05), (1000000, 0.20), (float('inf'), 0.30)]
    
    tax = 0.0
    prev_limit = 0.0
    for limit, rate in slabs:
        if taxable_income > limit:
            tax += (limit - prev_limit) * rate
            prev_limit = limit
        else:
            tax += (taxable_income - prev_limit) * rate
            break
    return tax

def calculate_new_income_tax(taxable_income: float) -> float:
    if taxable_income <= 0:
        return 0.0
    slabs = [
        (300000, 0.0),
        (700000, 0.05),
        (1000000, 0.10),
        (1200000, 0.15),
        (1500000, 0.20),
        (float('inf'), 0.30)
    ]
    tax = 0.0
    prev_limit = 0.0
    for limit, rate in slabs:
        if taxable_income > limit:
            tax += (limit - prev_limit) * rate
            prev_limit = limit
        else:
            tax += (taxable_income - prev_limit) * rate
            break
    return tax

def get_old_surcharge_rate(income: float) -> float:
    if income > 50000000:
        return 0.37
    elif income > 20000000:
        return 0.25
    elif income > 10000000:
        return 0.15
    elif income > 5000000:
        return 0.10
    return 0.0

def get_new_surcharge_rate(income: float) -> float:
    if income > 20000000:
        return 0.25
    elif income > 10000000:
        return 0.15
    elif income > 5000000:
        return 0.10
    return 0.0

def calculate(inputs: dict) -> dict:
    age = inputs.get('age', 0)
    parents_age = inputs.get('parents_age')
    gross_salary = inputs.get('gross_salary', 0.0)
    basic_plus_da = inputs.get('basic_plus_da', 0.0)
    hra_received = inputs.get(' hra_received', inputs.get('hra_received', 0.0))
    rent_paid = inputs.get('rent_paid', 0.0)
    city = inputs.get('city', '')
    sec_80c = min(inputs.get('section_80c', 0.0), 150000.0)
    sec_80ccd_1b = min(inputs.get('section_80ccd_1b', 0.0), 50000.0)
    sec_80d_self = inputs.get('section_80d_self', 0.0)
    sec_80d_parents = inputs.get('section_80d_parents', 0.0)
    home_loan_interest = min(inputs.get('home_loan_interest', 0.0), 200000.0)

    # OLD REGIME CALCULATIONS
    std_ded_old = min(50000.0, gross_salary)
    hra_exempt = calculate_hra_exempt(basic_plus_da, hra_received, rent_paid, city)
    hra_taxable = max(0.0, hra_received - hra_exempt)
    
    # 80D limits calculation
    # self: max 25k (or 50k if age >= 60)
    self_limit = 50000.0 if age >= 60 else 25000.0
    actual_80d_self = min(sec_80d_self, self_limit)
    
    # parents: max 25k (or 50k if parents_age >= 60)
    p_age = parents_age if parents_age is not None else 0
    parents_limit = 50000.0 if p_age >= 60 else 25000.0
    actual_80d_parents = min(sec_80d_parents, parents_limit)
    
    total_80d = actual_80d_self + actual_80d_parents
    
    net_salary_old = gross_salary - std_ded_old - hra_taxable
    deductions_old = sec_80c + sec_80ccd_1b + total_80d + home_loan_interest
    
    total_income_old_raw = max(0.0, net_salary_old - deductions_old)
    total_income_old = round_to_10(total_income_old_raw)
    
    tax_before_rebate_old = calculate_old_income_tax(total_income_old, age)
    
    rebate_old = 0.0
    if total_income_old <= 500000:
        rebate_old = min(tax_before_rebate_old, 12500.0)
    
    tax_after_rebate_old = max(0.0, tax_before_rebate_old - rebate_old)
    
    surcharge_rate_old = get_old_surcharge_rate(total_income_old)
    surcharge_old = tax_after_rebate_old * surcharge_rate_old
    
    # Marginal relief old regime
    if total_income_old > 5000000 and total_income_old <= 10000000:
        base_tax = calculate_old_income_tax(5000000, age)
        max_tax_allowed = base_tax + (total_income_old - 5000000)
        if (tax_after_rebate_old + surcharge_old) > max_tax_allowed:
            surcharge_old = max(0.0, max_tax_allowed - tax_after_rebate_old)
    elif total_income_old > 10000000 and total_income_old <= 20000000:
        base_tax = calculate_old_income_tax(10000000, age)
        base_surcharge = base_tax * 0.10
        max_tax_allowed = (base_tax + base_surcharge) + (total_income_old - 10000000)
        if (tax_after_rebate_old + surcharge_old) > max_tax_allowed:
            surcharge_old = max(0.0, max_tax_allowed - tax_after_rebate_old)
    elif total_income_old > 20000000 and total_income_old <= 50000000:
        base_tax = calculate_old_income_tax(20000000, age)
        base_surcharge = base_tax * 0.15
        max_tax_allowed = (base_tax + base_surcharge) + (total_income_old - 20000000)
        if (tax_after_rebate_old + surcharge_old) > max_tax_allowed:
            surcharge_old = max(0.0, max_tax_allowed - tax_after_rebate_old)
    elif total_income_old > 50000000:
        base_tax = calculate_old_income_tax(50000000, age)
        base_surcharge = base_tax * 0.25
        max_tax_allowed = (base_tax + base_surcharge) + (total_income_old - 50000000)
        if (tax_after_rebate_old + surcharge_old) > max_tax_allowed:
            surcharge_old = max(0.0, max_tax_allowed - tax_after_rebate_old)
            
    cess_old = (tax_after_rebate_old + surcharge_old) * 0.04
    total_old_tax = round_to_10(tax_after_rebate_old + surcharge_old + cess_old)

    # NEW REGIME CALCULATIONS
    std_ded_new = min(75000.0, gross_salary)
    net_salary_new = gross_salary - std_ded_new
    
    # Only 80CCD(1B) is allowed in new regime
    deductions_new = sec_80ccd_1b
    
    total_income_new_raw = max(0.0, net_salary_new - deductions_new)
    total_income_new = round_to_10(total_income_new_raw)
    
    tax_before_rebate_new = calculate_new_income_tax(total_income_new)
    
    rebate_new = 0.0
    if total_income_new <= 700000:
        rebate_new = min(tax_before_rebate_new, 25000.0)
    else:
        if total_income_new > 700000 and total_income_new <= 727770:
            excess_income = total_income_new - 700000
            if tax_before_rebate_new > excess_income:
                rebate_new = tax_before_rebate_new - excess_income
                
    tax_after_rebate_new = max(0.0, tax_before_rebate_new - rebate_new)
    
    surcharge_rate_new = get_new_surcharge_rate(total_income_new)
    surcharge_new = tax_after_rebate_new * surcharge_rate_new
    
    # Marginal relief new regime
    if total_income_new > 5000000 and total_income_new <= 10000000:
        base_tax = calculate_new_income_tax(5000000)
        max_tax_allowed = base_tax + (total_income_new - 5000000)
        if (tax_after_rebate_new + surcharge_new) > max_tax_allowed:
            surcharge_new = max(0.0, max_tax_allowed - tax_after_rebate_new)
    elif total_income_new > 10000000 and total_income_new <= 20000000:
        base_tax = calculate_new_income_tax(10000000)
        base_surcharge = base_tax * 0.10
        max_tax_allowed = (base_tax + base_surcharge) + (total_income_new - 10000000)
        if (tax_after_rebate_new + surcharge_new) > max_tax_allowed:
            surcharge_new = max(0.0, max_tax_allowed - tax_after_rebate_new)
    elif total_income_new > 20000000:
        base_tax = calculate_new_income_tax(20000000)
        base_surcharge = base_tax * 0.15
        max_tax_allowed = (base_tax + base_surcharge) + (total_income_new - 20000000)
        if (tax_after_rebate_new + surcharge_new) > max_tax_allowed:
            surcharge_new = max(0.0, max_tax_allowed - tax_after_rebate_new)
            
    cess_new = (tax_after_rebate_new + surcharge_new) * 0.04
    total_new_tax = round_to_10(tax_after_rebate_new + surcharge_new + cess_new)

    recommended = "old" if total_old_tax < total_new_tax else "new"

    trace = [
        {
            "regime": "old",
            "step": "total_income",
            "amount": int(total_income_old),
            "clause": "Section 16(ia), 10(13A), Chapter VI-A"
        },
        {
            "regime": "old",
            "step": "tax_payable",
            "amount": int(total_old_tax),
            "clause": "Section 115BAC / Finance Act"
        },
        {
            "regime": "new",
            "step": "total_income",
            "amount": int(total_income_new),
            "clause": "Section 115BAC(1A)"
        },
        {
            "regime": "new",
            "step": "tax_payable",
            "amount": int(total_new_tax),
            "clause": "Section 115BAC(1A)"
        }
    ]

    return {
        "new_tax": int(total_new_tax),
        "old_tax": int(total_old_tax),
        "recommended_regime": recommended,
        "trace": trace
    }
