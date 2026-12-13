from __future__ import annotations

from pathlib import Path

from project_a.llm.client import MODEL_NAME, call_gemini

ROOT_DIR = Path(__file__).resolve().parent.parent
RULE_TEXT_PATH = ROOT_DIR / "rules" / "rule_text_fy2024_25.txt"
OUTPUT_PATH = Path(__file__).resolve().parent / "generated_v1.py"

INPUT_FIELDS = [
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
]


CODE_SCHEMA = {
    "type": "OBJECT",
    "properties": {"code": {"type": "STRING"}},
    "required": ["code"],
}


def build_compile_prompt(rule_text: str) -> str:
    fields_list = ", ".join(INPUT_FIELDS)
    return (
        "Write a standalone Python module that implements FY 2024-25 (AY 2025-26) "
        "Indian income tax calculation for resident individuals using ONLY the rule text below.\n\n"
        "The module must define:\n"
        "    def calculate(inputs: dict) -> dict:\n\n"
        f"The `inputs` dictionary may contain these field names (optional numeric fields default to 0, "
        f"parents_age may be None or missing, city may be empty string): {fields_list}.\n\n"
        "The function must return a dict with these keys:\n"
        '- "new_tax": int\n'
        '- "old_tax": int\n'
        '- "recommended_regime": "new" or "old"\n'
        '- "trace": list of dicts, each with keys "regime", "step", "amount", "clause"\n\n'
        "Return ONLY the complete Python module source code inside the JSON field `code` (no markdown fences).\n\n"
        "RULE TEXT:\n"
        f"{rule_text}\n"
    )


def main() -> None:
    rule_text = RULE_TEXT_PATH.read_text(encoding="utf-8")
    prompt = build_compile_prompt(rule_text)
    response = call_gemini(prompt=prompt, run_number=1, model=MODEL_NAME, response_schema=CODE_SCHEMA)
    if not isinstance(response, dict) or "code" not in response or not isinstance(response["code"], str):
        raise ValueError("Expected JSON object with string field 'code' from Gemini")
    OUTPUT_PATH.write_text(response["code"], encoding="utf-8")
    print(f"Wrote generated code unchanged to {OUTPUT_PATH} ({len(response['code'])} chars)")


if __name__ == "__main__":
    main()
