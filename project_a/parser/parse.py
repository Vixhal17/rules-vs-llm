from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from project_a.engine.calculator import calculate_tax
from project_a.llm.client import MODEL_NAME, call_gemini

SUPPORTED_YEARS = {"2024-25", "2025-26"}

PARSER_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "financial_year": {"type": "STRING", "nullable": True},
        "age": {"type": "INTEGER", "nullable": True},
        "parents_age": {"type": "INTEGER", "nullable": True},
        "gross_salary": {"type": "NUMBER", "nullable": True},
        "basic_plus_da": {"type": "NUMBER", "nullable": True},
        "hra_received": {"type": "NUMBER", "nullable": True},
        "rent_paid": {"type": "NUMBER", "nullable": True},
        "city": {"type": "STRING", "nullable": True},
        "section_80c": {"type": "NUMBER", "nullable": True},
        "section_80ccd_1b": {"type": "NUMBER", "nullable": True},
        "section_80d_self": {"type": "NUMBER", "nullable": True},
        "section_80d_parents": {"type": "NUMBER", "nullable": True},
        "home_loan_interest": {"type": "NUMBER", "nullable": True},
        "salary_source_count": {"type": "INTEGER", "nullable": True},
        "salary_period": {"type": "STRING", "enum": ["annual", "monthly", "unstated"]},
        "ambiguities": {"type": "ARRAY", "items": {"type": "STRING"}},
        "contradictions": {"type": "ARRAY", "items": {"type": "STRING"}},
    },
    "required": [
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
        "salary_source_count",
        "salary_period",
        "ambiguities",
        "contradictions",
    ],
}


def build_parse_prompt(user_text: str) -> str:
    return (
        "Extract Indian income tax calculator input fields from the English or Hinglish message below.\n"
        "Rules:\n"
        "- Do NOT calculate tax.\n"
        "- Any field NOT explicitly stated in the message MUST be null (never guess defaults like 0 or current year).\n"
        "- Convert Indian units to exact annual INR numbers ONLY when unambiguous (e.g., '15 lakh' -> 1500000, '1.2 cr' -> 12000000).\n"
        "- Only normalize financial_year to 'YYYY-YY' (e.g., 'FY 2024-25' -> '2024-25', 'AY 2025-26' -> '2024-25'). If ambiguous or not stated, use null.\n"
        "- Set `salary_source_count` to the number of distinct salary sources/employers mentioned (e.g., 1 for a single salary, 2 for two jobs/employers, or null if no salary is stated).\n"
        "- Set `salary_period` to 'annual', 'monthly', or 'unstated' based ONLY on the explicit words in the message (e.g., 'per year'/'p.a.'/'annually'/'saal'/'saalana'/'L/yr' -> 'annual'; 'per month'/'every month'/'monthly'/'mahina' -> 'monthly'; otherwise 'unstated'). Do NOT infer period from the size of the number.\n"
        "- If a value could be monthly or annual without being stated, or if a number/range/unit is unclear, keep it null or add a clear description to `ambiguities`.\n"
        "- If two values conflict (e.g., two different salaries, two ages, two financial years, rent vs no rent), add a clear description to `contradictions`.\n"
        "- List any missing dependency affecting tax (e.g., rent mentioned without city or basic+DA, parents 80D without parents' age) in `ambiguities`.\n\n"
        f"MESSAGE:\n{user_text}\n"
    )


def _check_for_clarifications(extracted: dict[str, Any]) -> list[str]:
    reasons: list[str] = []

    for item in extracted.get("ambiguities") or []:
        reasons.append(str(item))
    for item in extracted.get("contradictions") or []:
        reasons.append(f"Contradiction: {item}")

    fy = extracted.get("financial_year")
    if not fy:
        reasons.append("Which financial year should I calculate for (e.g., 2024-25 or 2025-26)?")
    elif fy not in SUPPORTED_YEARS:
        reasons.append(f"Financial year '{fy}' is not supported. Please specify 2024-25 or 2025-26.")

    if extracted.get("age") is None:
        reasons.append("What is your age?")
    elif extracted["age"] < 0:
        reasons.append("Age cannot be negative. Please provide a valid age.")

    if extracted.get("gross_salary") is None:
        reasons.append("What is your annual gross salary?")
    elif extracted["gross_salary"] < 0:
        reasons.append("Gross salary cannot be negative. Please provide a valid amount.")

    salary_period = extracted.get("salary_period")
    if extracted.get("gross_salary") is not None and salary_period == "unstated":
        reasons.append("Is the stated salary annual or monthly?")

    salary_sources = extracted.get("salary_source_count")
    if salary_sources is not None and salary_sources > 1:
        reasons.append(
            f"You mentioned {salary_sources} salary sources. Please clarify the combined annual gross salary "
            "and whether the jobs were sequential or concurrent."
        )

    rent = extracted.get("rent_paid")
    hra = extracted.get("hra_received")
    basic = extracted.get("basic_plus_da")
    city = (extracted.get("city") or "").strip()

    if (rent is not None and rent > 0) or (hra is not None and hra > 0):
        if not city:
            reasons.append("Which city do you live in (needed for HRA metro vs non-metro exemption)?")
        if basic is None or basic <= 0:
            reasons.append("What is your annual basic + DA salary (needed for HRA exemption)?")

    sec_80d_parents = extracted.get("section_80d_parents")
    if sec_80d_parents is not None and sec_80d_parents > 0 and extracted.get("parents_age") is None:
        reasons.append("What is your parents' age (needed for the Section 80D senior citizen limit)?")

    return reasons


def parse_and_calculate(
    user_text: str,
    run_number: int = 1,
    model: str = MODEL_NAME,
) -> dict[str, Any]:
    """Extract tax inputs with Gemini, ask clarifying questions if incomplete/ambiguous, else call engine/."""
    prompt = build_parse_prompt(user_text)
    extracted = call_gemini(
        prompt=prompt,
        run_number=run_number,
        model=model,
        response_schema=PARSER_SCHEMA,
    )

    reasons = _check_for_clarifications(extracted)
    if reasons:
        question = "I need a bit more information before calculating: " + " ".join(reasons)
        return {
            "status": "ask",
            "question": question,
            "reasons": reasons,
            "extracted": extracted,
            "result": None,
        }

    result = calculate_tax(
        financial_year=extracted["financial_year"],
        age=int(extracted["age"]),
        parents_age=int(extracted["parents_age"]) if extracted.get("parents_age") is not None else None,
        gross_salary=float(extracted["gross_salary"]),
        basic_plus_da=float(extracted.get("basic_plus_da") or 0.0),
        hra_received=float(extracted.get("hra_received") or 0.0),
        rent_paid=float(extracted.get("rent_paid") or 0.0),
        city=extracted.get("city") or "",
        section_80c=float(extracted.get("section_80c") or 0.0),
        section_80ccd_1b=float(extracted.get("section_80ccd_1b") or 0.0),
        section_80d_self=float(extracted.get("section_80d_self") or 0.0),
        section_80d_parents=float(extracted.get("section_80d_parents") or 0.0),
        home_loan_interest=float(extracted.get("home_loan_interest") or 0.0),
    )

    return {
        "status": "ok",
        "question": None,
        "reasons": [],
        "extracted": extracted,
        "result": asdict(result),
    }


if __name__ == "__main__":
    sample = input("Enter tax query: ").strip()
    print(json.dumps(parse_and_calculate(sample), indent=2, ensure_ascii=False))
