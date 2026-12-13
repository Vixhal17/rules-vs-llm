from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from project_a.llm.client import MODEL_NAME, call_gemini

RULE_TEXT_PATH = Path(__file__).resolve().parent.parent / "rules" / "rule_text_fy2024_25.txt"


def build_prompt(case_inputs: dict[str, Any], rule_text: str | None = None) -> str:
    text = rule_text if rule_text is not None else RULE_TEXT_PATH.read_text(encoding="utf-8")
    inputs_json = json.dumps(case_inputs, indent=2, ensure_ascii=False)
    return (
        "You are an Indian income tax calculator for FY 2024-25 (AY 2025-26).\n"
        "Use ONLY the rule text provided below to compute tax for BOTH the new regime and the old regime.\n"
        "Return ONLY a valid JSON object with these exact keys:\n"
        '{\n'
        '  "new_tax": <integer>,\n'
        '  "old_tax": <integer>,\n'
        '  "recommended_regime": "<new or old>",\n'
        '  "steps": [\n'
        '    {"regime": "<new or old>", "step": "<name>", "amount": <number>, "clause": "<source clause>"}\n'
        "  ]\n"
        "}\n\n"
        "RULE TEXT:\n"
        f"{text}\n\n"
        "TAXPAYER INPUTS:\n"
        f"{inputs_json}\n"
    )


def query_tax_with_llm(
    case_inputs: dict[str, Any],
    run_number: int = 1,
    model: str = MODEL_NAME,
) -> dict[str, Any]:
    """Send rule_text_fy2024_25.txt and one case's inputs to Gemini via client.py and return parsed JSON."""
    prompt = build_prompt(case_inputs)
    result = call_gemini(prompt=prompt, run_number=run_number, model=model)
    if not isinstance(result, dict):
        raise ValueError(f"Expected JSON object from Gemini, got {type(result).__name__}")
    required_keys = {"new_tax", "old_tax", "recommended_regime", "steps"}
    missing = required_keys - result.keys()
    if missing:
        raise ValueError(f"Gemini JSON response missing required keys: {sorted(missing)}")
    return result
