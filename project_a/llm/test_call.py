from __future__ import annotations

import json

from project_a.llm.client import call_gemini


def main() -> None:
    prompt = (
        "Return a JSON object with keys 'status' set to 'ok' and "
        "'financial_year' set to '2024-25'."
    )
    result = call_gemini(prompt=prompt, run_number=1)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
